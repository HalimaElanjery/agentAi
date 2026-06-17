from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class MedicalState(TypedDict):
    messages: Annotated[list, add_messages]
    next: str
    patient_case: str
    question_count: int
    patient_answers: list[dict]
    current_question: str
    interim_care: str
    diagnostic_summary: str
    physician_treatment: str
    physician_conduct: str
    final_report: str
    consultation_id: str
    status: str
