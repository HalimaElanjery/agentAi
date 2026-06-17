from langchain_core.messages import AIMessage

from app.services.ollama_service import invoke_llm
from app.state import MedicalState

LEGAL_NOTICE = "Ce système ne remplace pas une consultation médicale."

REPORT_SYSTEM_PROMPT = """Tu es un assistant médical académique.
Génère un rapport final structuré, professionnel et prudent.
Ne jamais poser de diagnostic définitif.
Le rapport doit être clair, structuré et destiné à un contexte académique."""


def _format_answers(patient_answers: list[dict]) -> str:
    if not patient_answers:
        return "Aucune réponse enregistrée."
    lines = []
    for i, qa in enumerate(patient_answers, 1):
        lines.append(f"{i}. {qa.get('question', '')}")
        lines.append(f"   Réponse : {qa.get('answer', '')}")
    return "\n".join(lines)


def report_agent_node(state: MedicalState) -> dict:
    patient_case = state.get("patient_case", "")
    patient_answers = state.get("patient_answers", [])
    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    physician_treatment = state.get("physician_treatment", "")
    physician_conduct = state.get("physician_conduct", physician_treatment)

    answers_block = _format_answers(patient_answers)

    structured_report = f"""
INFORMATIONS PATIENT
{patient_case}

RÉPONSES PATIENT
{answers_block}

SYNTHÈSE CLINIQUE PRÉLIMINAIRE
{diagnostic_summary}

RECOMMANDATION INTERMÉDIAIRE
{interim_care}

REVUE DU MÉDECIN
Traitement proposé : {physician_treatment}
Conduite à tenir : {physician_conduct}
""".strip()

    llm_report = invoke_llm(
        REPORT_SYSTEM_PROMPT,
        f"Complète et enrichis ce rapport final de manière prudente :\n\n{structured_report}",
        temperature=0.2,
    )

    final_report = f"""
{structured_report}

RAPPORT FINAL
{llm_report}

MENTION LÉGALE
{LEGAL_NOTICE}
""".strip()

    return {
        "final_report": final_report,
        "status": "completed",
        "messages": [
            AIMessage(content="[ReportAgent] Rapport final généré."),
            AIMessage(content=final_report),
        ],
    }
