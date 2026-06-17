"""Tests de l'API FastAPI."""

import uuid
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.api import app


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


MOCK_QUESTIONS = [
    "Depuis combien de temps ?",
    "Avez-vous de la fièvre ?",
    "Difficultés respiratoires ?",
    "Douleurs ?",
    "Médicaments ?",
]


def _mock_invoke(system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
    if "question" in system_prompt.lower() or "Génère la question" in user_prompt:
        for i in range(1, 6):
            if f"question {i}" in user_prompt.lower():
                return MOCK_QUESTIONS[i - 1]
        return MOCK_QUESTIONS[0]
    if "SYNTHÈSE" in system_prompt:
        return "Synthèse clinique préliminaire : orientation respiratoire bénigne."
    if "rapport" in system_prompt.lower():
        return "Contenu du rapport final académique."
    return "Recommandation intermédiaire : repos, hydratation, surveillance."


@patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke)
@patch("app.nodes.report_agent.invoke_llm", side_effect=_mock_invoke)
def test_health(mock_report, mock_diag, client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "llama3.1:8b" in data["ollama_model"]


@patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke)
@patch("app.nodes.report_agent.invoke_llm", side_effect=_mock_invoke)
def test_session_start(mock_report, mock_diag, client):
    response = client.post("/sessions/start")
    assert response.status_code == 200
    assert "Session" in response.json()["message"]


@patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke)
@patch("app.nodes.report_agent.invoke_llm", side_effect=_mock_invoke)
def test_full_consultation_flow(mock_report, mock_diag, client):
    start = client.post(
        "/consultation/start",
        json={"patient_case": "Toux sèche depuis 3 jours avec légère fièvre"},
    )
    assert start.status_code == 200
    thread_id = start.json()["thread_id"]
    assert start.json()["current_question"]

    answers = ["3 jours", "37.8°C", "Non", "Non", "Aucun"]
    status = None
    for answer in answers:
        status = client.post(
            "/consultation/resume",
            json={"thread_id": thread_id, "patient_answer": answer},
        )
        assert status.status_code == 200

    assert status.json()["diagnostic_summary"]
    assert status.json()["interim_care"]
    assert status.json()["awaiting"] == "physician_review"

    resume = client.post(
        "/consultation/resume",
        json={
            "thread_id": thread_id,
            "physician_treatment": "Repos, hydratation, paracétamol si besoin.",
        },
    )
    assert resume.status_code == 200

    get_status = client.get(f"/consultation/{thread_id}")
    assert get_status.status_code == 200
    assert get_status.json()["final_report"]
    assert "Ce système ne remplace pas une consultation médicale." in get_status.json()["final_report"]

    report = client.get(f"/consultation/{thread_id}/report")
    assert report.status_code == 200
    assert len(report.json()["patient_answers"]) == 5
    assert report.json()["legal_notice"] == "Ce système ne remplace pas une consultation médicale."


@patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke)
@patch("app.nodes.report_agent.invoke_llm", side_effect=_mock_invoke)
def test_consultation_not_found(mock_report, mock_diag, client):
    response = client.get(f"/consultation/{uuid.uuid4()}")
    assert response.status_code == 404
