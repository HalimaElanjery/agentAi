"""Serveur MCP local — Recommandations médicales génériques."""

import json
from pathlib import Path

from fastmcp import FastMCP

GUIDELINES_PATH = Path(__file__).parent / "data" / "guidelines.json"

mcp = FastMCP("Medical Guidelines Server")


def _load_guidelines() -> list[dict]:
    with open(GUIDELINES_PATH, encoding="utf-8") as f:
        return json.load(f)


@mcp.tool()
def search_medical_guidelines(query: str, max_results: int = 3) -> str:
    """
    Recherche des recommandations médicales génériques stockées localement.

    Args:
        query: Termes de recherche (symptômes, catégorie, mots-clés).
        max_results: Nombre maximum de résultats à retourner.

    Returns:
        Recommandations génériques formatées en texte.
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
    results = [item[1] for item in scored[:max_results]]

    if not results:
        return "Aucune recommandation générique trouvée pour cette recherche."

    lines = [f"Résultats pour '{query}' ({len(results)} trouvé(s)):"]
    for idx, g in enumerate(results, 1):
        lines.append(f"\n{idx}. [{g.get('category')}] {g.get('title')}")
        lines.append(f"   Mots-clés : {g.get('keywords')}")
        lines.append(f"   {g.get('content')}")

    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
