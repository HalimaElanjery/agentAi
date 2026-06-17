import json
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DEFAULT_GUIDELINES_PATH = (
    Path(__file__).resolve().parents[3] / "mcp_server" / "data" / "guidelines.json"
)


def _get_guidelines_path() -> Path:
    env_path = os.getenv("MCP_GUIDELINES_PATH")
    if env_path:
        path = Path(env_path)
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[2] / env_path
        return path
    return DEFAULT_GUIDELINES_PATH


def _load_guidelines() -> list[dict]:
    path = _get_guidelines_path()
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def search_medical_guidelines(query: str, max_results: int = 3) -> list[dict]:
    """
    Recherche des recommandations médicales génériques.
    Utilise la même logique que le serveur MCP.
    """
    guidelines = _load_guidelines()
    query_lower = query.lower()
    query_terms = query_lower.split()

    scored: list[tuple[int, dict]] = []
    for guideline in guidelines:
        searchable = " ".join(
            [
                guideline.get("title", ""),
                guideline.get("category", ""),
                guideline.get("keywords", ""),
                guideline.get("content", ""),
            ]
        ).lower()
        score = sum(1 for term in query_terms if term in searchable)
        if score > 0:
            scored.append((score, guideline))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item[1] for item in scored[:max_results]]


def format_guidelines_for_prompt(query: str) -> str:
    results = search_medical_guidelines(query)
    if not results:
        return "Aucune recommandation générique trouvée."
    lines = ["Recommandations génériques pertinentes :"]
    for idx, g in enumerate(results, 1):
        lines.append(f"{idx}. [{g.get('category', 'Général')}] {g.get('title', '')}")
        lines.append(f"   {g.get('content', '')}")
    return "\n".join(lines)
