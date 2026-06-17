from langchain_core.messages import AIMessage

from app.state import MedicalState
from langgraph.types import interrupt


def physician_review_node(state: MedicalState) -> dict:
    """Human-In-The-Loop : le médecin valide et complète le traitement."""
    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    patient_answers = state.get("patient_answers", [])

    physician_input = interrupt(
        {
            "type": "physician_review",
            "patient_answers": patient_answers,
            "diagnostic_summary": diagnostic_summary,
            "interim_care": interim_care,
            "message": "Revue médecin requise : saisir traitement proposé et conduite à tenir.",
        }
    )

    if isinstance(physician_input, dict):
        treatment = physician_input.get("physician_treatment", "")
        conduct = physician_input.get("physician_conduct", treatment)
    else:
        treatment = str(physician_input) if physician_input else ""
        conduct = treatment

    return {
        "physician_treatment": treatment,
        "physician_conduct": conduct,
        "status": "physician_validated",
        "messages": [
            AIMessage(content="[PhysicianReview] Revue médecin validée."),
            AIMessage(content=f"Traitement proposé : {treatment}"),
        ],
    }
