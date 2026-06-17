"""Tests du graphe LangGraph multi-agents médical."""

import uuid
from unittest.mock import patch

import pytest
from langgraph.types import Command

from app.graph import graph


def _config():
    return {"configurable": {"thread_id": str(uuid.uuid4())}}


def _initial_state(patient_case: str) -> dict:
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
        "consultation_id": "test-1",
        "status": "started",
    }


MOCK_QUESTIONS = [
    "Depuis combien de temps avez-vous de la toux ?",
    "Avez-vous de la fièvre ? Si oui, quelle température ?",
    "Ressentez-vous des difficultés respiratoires ?",
    "Avez-vous des douleurs thoraciques ?",
    "Prenez-vous des médicaments actuellement ?",
]

MOCK_ANSWERS_RESP = [
    "3 jours",
    "Légère fièvre autour de 37.8°C",
    "Non, pas de difficultés respiratoires",
    "Non, pas de douleur thoracique",
    "Non, aucun médicament",
]

MOCK_ANSWERS_BENIGN = [
    "1 jour",
    "Non",
    "Non",
    "Non",
    "Paracétamol occasionnel",
]

MOCK_ANSWERS_REDFLAGS = [
    "5 jours",
    "Fièvre à 39.5°C",
    "Oui, essoufflement au moindre effort",
    "Oui, douleur thoracique légère",
    "Aucun",
]


def _mock_invoke(system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
    if "question" in system_prompt.lower() or "Génère la question" in user_prompt:
        for i in range(1, 6):
            if f"question {i}" in user_prompt.lower():
                return MOCK_QUESTIONS[i - 1]
        return MOCK_QUESTIONS[0]
    if "SYNTHÈSE" in system_prompt or "synthèse" in system_prompt.lower():
        if "essoufflement" in user_prompt or "39.5" in user_prompt:
            return (
                "Orientation possible vers un syndrome respiratoire avec signes d'alerte. "
                "Éléments suggérant une surveillance rapprochée nécessaire."
            )
        if "toux" in user_prompt.lower():
            return (
                "Orientation possible vers un syndrome respiratoire aigu bénin. "
                "Éléments suggérant une évolution favorable en l'absence de signes de gravité."
            )
        return "Orientation possible vers un épisode symptomatique bénin nécessitant surveillance."
    if "rapport" in system_prompt.lower() or "Rapport" in system_prompt:
        return "Rapport final académique complété avec prudence clinique."
    return "Recommandation intermédiaire personnalisée : repos, hydratation, surveillance."


def _run_full_consultation(patient_case: str, answers: list[str], physician_treatment: str):
    config = _config()
    state = _initial_state(patient_case)

    with patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke), \
         patch("app.nodes.report_agent.invoke_llm", side_effect=_mock_invoke):
        graph.invoke(state, config)

        for answer in answers:
            graph.invoke(Command(resume={"patient_answer": answer}), config)

        snapshot = graph.get_state(config)
        for task in snapshot.tasks:
            for intr in task.interrupts:
                if intr.value.get("type") == "physician_review":
                    graph.invoke(
                        Command(
                            resume={
                                "physician_treatment": physician_treatment,
                                "physician_conduct": physician_treatment,
                            }
                        ),
                        config,
                    )
                    break

        while graph.get_state(config).next:
            graph.invoke(Command(resume={"physician_treatment": physician_treatment}), config)

        return graph.get_state(config).values


class TestGraphRespiratory:
    @patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke)
    @patch("app.nodes.report_agent.invoke_llm", side_effect=_mock_invoke)
    def test_respiratory_syndrome_workflow(self, *_mocks):
        values = _run_full_consultation(
            "Toux sèche et fatigue depuis 3 jours",
            MOCK_ANSWERS_RESP,
            "Repos, hydratation, paracétamol si fièvre. Consultation si aggravation.",
        )
        assert values["question_count"] == 5
        assert len(values["patient_answers"]) == 5
        assert values["diagnostic_summary"]
        assert values["interim_care"]
        assert values["physician_treatment"]
        assert values["final_report"]
        assert "Ce système ne remplace pas une consultation médicale." in values["final_report"]


class TestGraphBenign:
    @patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke)
    @patch("app.nodes.report_agent.invoke_llm", side_effect=_mock_invoke)
    def test_benign_case_workflow(self, *_mocks):
        values = _run_full_consultation(
            "Légère fatigue sans fièvre",
            MOCK_ANSWERS_BENIGN,
            "Surveillance, repos et hydratation.",
        )
        assert values["question_count"] == 5
        assert values["diagnostic_summary"]
        assert "Ce système ne remplace pas une consultation médicale." in values["final_report"]


class TestGraphRedFlags:
    @patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke)
    @patch("app.nodes.report_agent.invoke_llm", side_effect=_mock_invoke)
    def test_red_flags_case_workflow(self, *_mocks):
        values = _run_full_consultation(
            "Toux persistante avec fièvre élevée et essoufflement",
            MOCK_ANSWERS_REDFLAGS,
            "Consultation médicale rapide recommandée. Surveillance étroite.",
        )
        assert values["question_count"] == 5
        assert "alerte" in values["diagnostic_summary"].lower() or "surveillance" in values["diagnostic_summary"].lower()
        assert values["final_report"]
        assert "Ce système ne remplace pas une consultation médicale." in values["final_report"]


class TestGraphQuestions:
    @patch("app.nodes.diagnostic_agent.invoke_llm", side_effect=_mock_invoke)
    def test_exactly_five_questions(self, _mock):
        config = _config()
        graph.invoke(_initial_state("Toux et rhume"), config)

        for i in range(5):
            graph.invoke(Command(resume={"patient_answer": f"Réponse {i+1}"}), config)

        values = graph.get_state(config).values
        assert values["question_count"] == 5
        assert len(values["patient_answers"]) == 5
