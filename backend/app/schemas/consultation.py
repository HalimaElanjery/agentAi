from pydantic import BaseModel, Field


class SessionStartResponse(BaseModel):
    message: str = Field(..., description="Message de confirmation de session")


class ConsultationStartRequest(BaseModel):
    patient_case: str = Field(..., description="Description du problème du patient", min_length=3)


class ConsultationStartResponse(BaseModel):
    thread_id: str = Field(..., description="Identifiant unique du thread LangGraph")
    consultation_id: str = Field(..., description="Identifiant de la consultation")
    status: str = Field(..., description="Statut actuel du workflow")
    current_question: str | None = Field(None, description="Question en cours pour le patient")
    question_count: int = Field(0, description="Nombre de questions déjà posées")


class ConsultationResumeRequest(BaseModel):
    thread_id: str = Field(..., description="Identifiant du thread LangGraph")
    patient_answer: str | None = Field(None, description="Réponse du patient à la question en cours")
    physician_treatment: str | None = Field(None, description="Traitement proposé par le médecin")
    physician_conduct: str | None = Field(None, description="Conduite à tenir proposée par le médecin")


class PatientAnswerItem(BaseModel):
    question: str
    answer: str


class ConsultationStatusResponse(BaseModel):
    thread_id: str
    consultation_id: str
    status: str
    patient_case: str
    question_count: int
    current_question: str | None = None
    patient_answers: list[PatientAnswerItem] = []
    diagnostic_summary: str | None = None
    interim_care: str | None = None
    physician_treatment: str | None = None
    physician_conduct: str | None = None
    final_report: str | None = None
    awaiting: str | None = Field(None, description="patient_answer | physician_review | completed")


class ReportResponse(BaseModel):
    thread_id: str
    consultation_id: str
    patient_case: str
    patient_answers: list[PatientAnswerItem]
    diagnostic_summary: str
    interim_care: str
    physician_treatment: str
    physician_conduct: str
    final_report: str
    legal_notice: str = "Ce système ne remplace pas une consultation médicale."


class HealthResponse(BaseModel):
    status: str
    ollama_model: str
    ollama_base_url: str
