from langchain_core.messages import AIMessage

from app.state import MedicalState


def supervisor_node(state: MedicalState) -> dict:
    """Supervise le workflow et détermine le prochain nœud."""
    status = state.get("status", "started")
    question_count = state.get("question_count", 0)
    diagnostic_summary = state.get("diagnostic_summary", "")
    physician_treatment = state.get("physician_treatment", "")
    final_report = state.get("final_report", "")

    if final_report:
        next_node = "report_agent"
        new_status = "completed"
    elif physician_treatment and diagnostic_summary:
        next_node = "report_agent"
        new_status = "generating_report"
    elif diagnostic_summary and question_count >= 5:
        next_node = "physician_review"
        new_status = "awaiting_physician"
    elif question_count < 5 or status in ("started", "collecting_answers", "awaiting_patient"):
        next_node = "diagnostic_agent"
        new_status = "collecting_answers" if question_count < 5 else status
    else:
        next_node = "diagnostic_agent"
        new_status = status

    return {
        "next": next_node,
        "status": new_status,
        "messages": [AIMessage(content=f"[Supervisor] Routage vers {next_node}")],
    }


def route_supervisor(state: MedicalState) -> str:
    return state.get("next", "diagnostic_agent")
