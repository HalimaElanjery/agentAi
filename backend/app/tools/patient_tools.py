from langgraph.types import interrupt


def ask_patient(question: str) -> str:
    """Demande une réponse au patient via interruption Human-In-The-Loop."""
    answer = interrupt({"type": "patient_question", "question": question})
    if isinstance(answer, dict):
        return answer.get("patient_answer", "")
    return str(answer) if answer else ""
