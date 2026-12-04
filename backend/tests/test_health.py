"""Tests for the VISION-X backend health and root endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_http_200() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200


def test_health_returns_valid_json() -> None:
    response = client.get("/api/v1/health")
    payload = response.json()
    assert isinstance(payload, dict)


def test_health_status_is_ok() -> None:
    response = client.get("/api/v1/health")
    payload = response.json()
    assert payload["status"] == "ok"


def test_health_service_identifies_vision_x() -> None:
    response = client.get("/api/v1/health")
    payload = response.json()
    assert payload["service"] == "VISION-X"
    assert payload["message"] == "Backend is running"


def test_api_root_responds_successfully() -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "VISION-X"
    assert payload["docs"] == "/docs"
    assert payload["health"] == "/api/v1/health"


def test_health_does_not_claim_hardware_connected() -> None:
    response = client.get("/api/v1/health")
    payload = response.json()
    serialized = str(payload).lower()
    assert "hardware_connected" not in payload
    assert "robot_connected" not in payload
    assert "not verified" in serialized or "does not verify" in serialized


def test_docs_endpoint_is_available() -> None:
    response = client.get("/docs")
    assert response.status_code == 200
