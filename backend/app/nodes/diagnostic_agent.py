from langchain_core.messages import AIMessage, HumanMessage

from app.services.ollama_service import invoke_llm
from app.state import MedicalState
from app.tools.care_tools import recommend_interim_care
from app.tools.mcp_client import format_guidelines_for_prompt
from app.tools.patient_tools import ask_patient

MAX_QUESTIONS = 5

QUESTION_SYSTEM_PROMPT = """Tu es un assistant médical académique.
Tu dois poser UNE question clinique pertinente au patient pour affiner l'évaluation.
Ne pose jamais de diagnostic. Pose des questions ouvertes et précises.
Réponds UNIQUEMENT avec la question, sans préambule."""

SUMMARY_SYSTEM_PROMPT = """Tu es un assistant médical académique.
À partir du cas patient et des réponses collectées, produis une SYNTHÈSE CLINIQUE PRÉLIMINAIRE.
Règles strictes :
- Ne jamais poser de diagnostic définitif
- Utiliser des formulations prudentes : "orientation possible", "éléments suggérant", "à considérer"
- Mentionner les signes d'alerte éventuels
- Structurer en 3-5 phrases claires"""


def diagnostic_agent_node(state: MedicalState) -> dict:
    patient_case = state.get("patient_case", "")
    question_count = state.get("question_count", 0)
    patient_answers = list(state.get("patient_answers", []))
    current_question = state.get("current_question", "")

    if question_count >= MAX_QUESTIONS:
        answers_text = "\n".join(
            f"Q: {a['question']}\nR: {a['answer']}" for a in patient_answers
        )
        guidelines = format_guidelines_for_prompt(patient_case)
        summary = invoke_llm(
            SUMMARY_SYSTEM_PROMPT,
            f"Cas patient initial :\n{patient_case}\n\nRéponses collectées :\n{answers_text}\n\n{guidelines}",
        )
        interim = recommend_interim_care(patient_case)
        llm_interim = invoke_llm(
            "Complète la recommandation intermédiaire de manière prudente et personnalisée.",
            f"Cas : {patient_case}\nSynthèse : {summary}\nBase : {interim}",
            temperature=0.2,
        )
        return {
            "diagnostic_summary": summary,
            "interim_care": llm_interim,
            "status": "awaiting_physician",
            "current_question": "",
            "messages": [
                AIMessage(content="[DiagnosticAgent] Synthèse clinique préliminaire générée."),
                AIMessage(content=summary),
            ],
        }

    previous_qa = "\n".join(
        f"Q{i+1}: {a['question']}\nR{i+1}: {a['answer']}"
        for i, a in enumerate(patient_answers)
    )
    user_prompt = f"Cas patient : {patient_case}\n"
    if previous_qa:
        user_prompt += f"Questions/réponses précédentes :\n{previous_qa}\n"
    user_prompt += f"Génère la question {question_count + 1} sur {MAX_QUESTIONS}."

    question = invoke_llm(QUESTION_SYSTEM_PROMPT, user_prompt, temperature=0.4)
    answer = ask_patient(question)

    patient_answers.append({"question": question, "answer": answer})

    return {
        "current_question": question,
        "question_count": question_count + 1,
        "patient_answers": patient_answers,
        "status": "awaiting_patient" if question_count + 1 < MAX_QUESTIONS else "processing",
        "messages": [
            AIMessage(content=f"[DiagnosticAgent] Question {question_count + 1}/{MAX_QUESTIONS}"),
            AIMessage(content=question),
            HumanMessage(content=answer),
        ],
    }
