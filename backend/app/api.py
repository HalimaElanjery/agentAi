import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langgraph.types import Command
from sqlalchemy.orm import Session

from app.database import get_db, init_db
from app.graph import graph
from app.schemas.consultation import (
    ConsultationResumeRequest,
    ConsultationStartRequest,
    ConsultationStartResponse,
    ConsultationStatusResponse,
    HealthResponse,
    PatientAnswerItem,
    ReportResponse,
    SessionStartResponse,
)
from app.services.consultation_service import (
    create_consultation,
    get_consultation_by_thread,
    save_message,
    sync_state_to_db,
)
from app.services.ollama_service import OLLAMA_BASE_URL, OLLAMA_MODEL


def _initial_state(patient_case: str, consultation_id: str) -> dict:
    return {
        "messages": [],
        "next": "",
        "patient_case": patient_case,
        "question_count": 0,
        "patient_answers": [],
        "current_question": "",
        "interim_care": "",
        "diagnostic_summary": "",
        "physician_treatment": "",
        "physician_conduct": "",
        "final_report": "",
        "consultation_id": consultation_id,
        "status": "started",
    }


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def _get_graph_values(config: dict) -> dict:
    snapshot = graph.get_state(config)
    return dict(snapshot.values) if snapshot.values else {}


def _get_interrupt_payload(config: dict) -> dict | None:
    snapshot = graph.get_state(config)
    for task in snapshot.tasks:
        for intr in task.interrupts:
            return intr.value
    return None


def _is_interrupted(config: dict) -> bool:
    snapshot = graph.get_state(config)
    return bool(snapshot.next)


def _determine_awaiting(interrupt_payload: dict | None, values: dict) -> str | None:
    if values.get("status") == "completed" and values.get("final_report"):
        return "completed"
    if interrupt_payload:
        interrupt_type = interrupt_payload.get("type")
        if interrupt_type == "patient_question":
            return "patient_answer"
        if interrupt_type == "physician_review":
            return "physician_review"
    if values.get("diagnostic_summary") and not values.get("physician_treatment"):
        return "physician_review"
    return None


def _build_status_response(thread_id: str, values: dict, interrupt_payload: dict | None) -> ConsultationStatusResponse:
    patient_answers = [
        PatientAnswerItem(question=a["question"], answer=a["answer"])
        for a in values.get("patient_answers", [])
    ]
    current_question = values.get("current_question") or None
    if interrupt_payload and interrupt_payload.get("type") == "patient_question":
        current_question = interrupt_payload.get("question", current_question)

    return ConsultationStatusResponse(
        thread_id=thread_id,
        consultation_id=values.get("consultation_id", ""),
        status=values.get("status", "unknown"),
        patient_case=values.get("patient_case", ""),
        question_count=values.get("question_count", 0),
        current_question=current_question,
        patient_answers=patient_answers,
        diagnostic_summary=values.get("diagnostic_summary") or None,
        interim_care=values.get("interim_care") or None,
        physician_treatment=values.get("physician_treatment") or None,
        physician_conduct=values.get("physician_conduct") or None,
        final_report=values.get("final_report") or None,
        awaiting=_determine_awaiting(interrupt_payload, values),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Système Multi-Agents Médical",
    description=(
        "Système académique multi-agents avec LangGraph et Ollama. "
        "⚠️ Ce système n'est pas un dispositif médical et ne remplace pas une consultation médicale."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post(
    "/sessions/start",
    response_model=SessionStartResponse,
    tags=["Sessions"],
    summary="Démarrer une session",
    description="Initialise une session API. Endpoint de vérification de disponibilité.",
)
def start_session() -> SessionStartResponse:
    return SessionStartResponse(message="Session API prête. Utilisez /consultation/start pour débuter.")


@app.post(
    "/consultation/start",
    response_model=ConsultationStartResponse,
    tags=["Consultation"],
    summary="Démarrer une consultation",
    description="Crée une nouvelle consultation et pose la première question au patient.",
)
def start_consultation(
    request: ConsultationStartRequest,
    db: Session = Depends(get_db),
) -> ConsultationStartResponse:
    thread_id = str(uuid.uuid4())
    config = _config(thread_id)

    consultation = create_consultation(db, thread_id, request.patient_case)
    save_message(db, consultation.id, "system", f"Cas patient : {request.patient_case}")

    initial = _initial_state(request.patient_case, str(consultation.id))
    graph.invoke(initial, config)

    values = _get_graph_values(config)
    interrupt_payload = _get_interrupt_payload(config)
    sync_state_to_db(db, thread_id, values)

    current_question = None
    if interrupt_payload and interrupt_payload.get("type") == "patient_question":
        current_question = interrupt_payload.get("question")

    return ConsultationStartResponse(
        thread_id=thread_id,
        consultation_id=str(consultation.id),
        status=values.get("status", "awaiting_patient"),
        current_question=current_question,
        question_count=values.get("question_count", 0),
    )


@app.post(
    "/consultation/resume",
    response_model=ConsultationStatusResponse,
    tags=["Consultation"],
    summary="Reprendre une consultation",
    description="Fournit une réponse patient ou la validation médecin pour reprendre le workflow interrompu.",
)
def resume_consultation(
    request: ConsultationResumeRequest,
    db: Session = Depends(get_db),
) -> ConsultationStatusResponse:
    config = _config(request.thread_id)
    consultation = get_consultation_by_thread(db, request.thread_id)
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation introuvable")

    if not _is_interrupted(config):
        values = _get_graph_values(config)
        if values.get("status") == "completed":
            return _build_status_response(request.thread_id, values, None)
        raise HTTPException(status_code=400, detail="Aucune interruption en attente pour ce thread")

    interrupt_payload = _get_interrupt_payload(config)
    if not interrupt_payload:
        raise HTTPException(status_code=400, detail="Impossible de déterminer le type d'interruption")

    interrupt_type = interrupt_payload.get("type")

    if interrupt_type == "patient_question":
        if not request.patient_answer:
            raise HTTPException(status_code=400, detail="patient_answer requis")
        resume_value = {"patient_answer": request.patient_answer}
        save_message(db, consultation.id, "patient", request.patient_answer)
    elif interrupt_type == "physician_review":
        if not request.physician_treatment:
            raise HTTPException(status_code=400, detail="physician_treatment requis")
        resume_value = {
            "physician_treatment": request.physician_treatment,
            "physician_conduct": request.physician_conduct or request.physician_treatment,
        }
        save_message(db, consultation.id, "physician", request.physician_treatment)
    else:
        raise HTTPException(status_code=400, detail=f"Type d'interruption inconnu : {interrupt_type}")

    graph.invoke(Command(resume=resume_value), config)

    values = _get_graph_values(config)
    interrupt_payload = _get_interrupt_payload(config)
    sync_state_to_db(db, request.thread_id, values)

    return _build_status_response(request.thread_id, values, interrupt_payload)


@app.get(
    "/consultation/{thread_id}",
    response_model=ConsultationStatusResponse,
    tags=["Consultation"],
    summary="Obtenir le statut d'une consultation",
    description="Retourne l'état actuel du workflow LangGraph pour un thread donné.",
)
def get_consultation(thread_id: str, db: Session = Depends(get_db)) -> ConsultationStatusResponse:
    consultation = get_consultation_by_thread(db, thread_id)
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation introuvable")

    config = _config(thread_id)
    values = _get_graph_values(config)
    if not values:
        raise HTTPException(status_code=404, detail="État LangGraph introuvable pour ce thread")

    interrupt_payload = _get_interrupt_payload(config)
    return _build_status_response(thread_id, values, interrupt_payload)


@app.get(
    "/consultation/{thread_id}/report",
    response_model=ReportResponse,
    tags=["Consultation"],
    summary="Obtenir le rapport final",
    description="Retourne le rapport final structuré d'une consultation terminée.",
)
def get_report(thread_id: str, db: Session = Depends(get_db)) -> ReportResponse:
    consultation = get_consultation_by_thread(db, thread_id)
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation introuvable")

    config = _config(thread_id)
    values = _get_graph_values(config)

    if not values.get("final_report"):
        raise HTTPException(status_code=400, detail="Le rapport final n'est pas encore disponible")

    patient_answers = [
        PatientAnswerItem(question=a["question"], answer=a["answer"])
        for a in values.get("patient_answers", [])
    ]

    return ReportResponse(
        thread_id=thread_id,
        consultation_id=values.get("consultation_id", str(consultation.id)),
        patient_case=values.get("patient_case", consultation.patient_case),
        patient_answers=patient_answers,
        diagnostic_summary=values.get("diagnostic_summary", ""),
        interim_care=values.get("interim_care", ""),
        physician_treatment=values.get("physician_treatment", ""),
        physician_conduct=values.get("physician_conduct", ""),
        final_report=values.get("final_report", ""),
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Vérifier la santé de l'API",
    description="Retourne le statut de l'API et la configuration Ollama.",
)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        ollama_model=OLLAMA_MODEL,
        ollama_base_url=OLLAMA_BASE_URL,
    )
