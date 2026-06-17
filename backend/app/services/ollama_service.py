import os

from dotenv import load_dotenv
try:
    from langchain_community.chat_models import ChatOllama
except ImportError:
    from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

MEDICAL_DISCLAIMER = (
    "IMPORTANT: Ce système n'est pas un dispositif médical. "
    "Ne jamais fournir de diagnostic médical définitif. "
    "Fournir uniquement des orientations cliniques préliminaires prudentes."
)


def get_llm(temperature: float = 0.3) -> ChatOllama:
    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=temperature,
    )


def invoke_llm(system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
    llm = get_llm(temperature=temperature)
    response = llm.invoke(
        [
            SystemMessage(content=f"{MEDICAL_DISCLAIMER}\n\n{system_prompt}"),
            HumanMessage(content=user_prompt),
        ]
    )
    return response.content.strip()
