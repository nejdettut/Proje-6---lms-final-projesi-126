"""Tests for root and versioned health-check endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_root_health_returns_ok_and_connected_db(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert "version" in payload
    assert "environment" in payload


def test_api_v1_health_returns_ok_and_connected_db(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert "version" in payload
    assert "environment" in payload
    assert "ai_provider" in payload
