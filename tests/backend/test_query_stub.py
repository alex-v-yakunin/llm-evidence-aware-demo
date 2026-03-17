"""
Tests for the /query stub endpoint.

Run with: cd backend && uv run pytest ../tests/backend -v
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../backend"))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_query_stub_returns_200():
    response = client.post("/query", json={"query": "test query", "mode": "hybrid"})
    assert response.status_code == 200


def test_query_stub_response_has_required_fields():
    response = client.post(
        "/query",
        json={"query": "What decisions affect the payment service?", "mode": "hybrid"},
    )
    data = response.json()
    required = [
        "query", "mode", "trace_id", "retrieved_candidates",
        "selected_context", "answer_text", "claims",
        "evidence_links", "provenance_links", "lineage_links",
        "excluded_relevant_items",
    ]
    for field in required:
        assert field in data, f"Missing field: {field}"


def test_query_stub_semantic_interpretation_present_for_semantic_mode():
    response = client.post(
        "/query",
        json={"query": "test", "mode": "hybrid_with_semantic_model"},
    )
    data = response.json()
    assert data["semantic_interpretation"] is not None
    assert "raw_query" in data["semantic_interpretation"]
    assert "canonical_concepts" in data["semantic_interpretation"]


def test_query_stub_no_semantic_interpretation_for_vector_mode():
    response = client.post(
        "/query",
        json={"query": "test", "mode": "vector"},
    )
    data = response.json()
    assert data["semantic_interpretation"] is None


def test_query_stub_trace_id_is_string():
    response = client.post("/query", json={"query": "test", "mode": "graph"})
    data = response.json()
    assert isinstance(data["trace_id"], str)
    assert len(data["trace_id"]) > 0


def test_query_stub_invalid_mode_returns_422():
    response = client.post("/query", json={"query": "test", "mode": "invalid_mode"})
    assert response.status_code == 422


def test_query_stub_default_mode_is_hybrid_with_semantic():
    response = client.post("/query", json={"query": "test"})
    data = response.json()
    assert data["mode"] == "hybrid_with_semantic_model"
