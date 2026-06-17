"""Tests des outils MCP et care."""

import pytest

from app.tools.care_tools import recommend_interim_care
from app.tools.mcp_client import search_medical_guidelines


def test_recommend_interim_care():
    result = recommend_interim_care("toux légère")
    assert "Repos" in result
    assert "Hydratation" in result
    assert "Surveillance" in result
    assert "Ce système ne remplace pas une consultation médicale." in result


def test_search_medical_guidelines_respiratory():
    results = search_medical_guidelines("toux fièvre respiratoire")
    assert len(results) > 0
    assert any("respiratoire" in r.get("category", "").lower() or "respiratoire" in r.get("title", "").lower() for r in results)


def test_search_medical_guidelines_red_flags():
    results = search_medical_guidelines("urgence red flag dyspnée")
    assert len(results) > 0


def test_search_medical_guidelines_no_match():
    results = search_medical_guidelines("xyzabc123notfound")
    assert results == []
