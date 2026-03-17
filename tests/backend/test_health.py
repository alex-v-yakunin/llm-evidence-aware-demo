"""
Tests for the /health endpoint.

Run with: cd backend && uv run pytest ../tests/backend -v
"""

import sys
import os

# Ensure the backend package is importable from the tests directory.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../backend"))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200


def test_health_response_schema():
    response = client.get("/health")
    data = response.json()
    assert data["status"] == "ok"
    assert "phase" in data
    assert "service" in data


def test_health_phase_is_string():
    response = client.get("/health")
    data = response.json()
    assert isinstance(data["phase"], str)


def test_health_service_name():
    response = client.get("/health")
    data = response.json()
    assert data["service"] == "llm-evidence-aware-demo-backend"
