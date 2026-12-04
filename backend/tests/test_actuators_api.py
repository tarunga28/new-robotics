"""FastAPI endpoint tests for Part 11 four-actuator control."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_actuators_api_lifecycle() -> None:
    client.post("/api/v1/communication/disconnect")
    client.post("/api/v1/actuators/reset-fault", json={"estop_released": True})

    r_info = client.get("/api/v1/actuators/info")
    assert r_info.status_code == 200
    assert r_info.json()["actuator_count"] == 4
    assert r_info.json()["calibrated"] is False

    # Connect via simulator
    r_conn = client.post("/api/v1/actuators/connect", json={"use_simulator": True})
    assert r_conn.status_code == 200
    assert r_conn.json()["hardware_connected"] is False

    # Enable without allow_uncalibrated_in_sim rejected (403)
    assert client.post("/api/v1/actuators/enable", json={"allow_uncalibrated_in_sim": False}).status_code == 403

    # Enable explicitly in simulator mode
    r_en = client.post("/api/v1/actuators/enable", json={"allow_uncalibrated_in_sim": True})
    assert r_en.status_code == 200
    assert r_en.json()["safety_state"] == "enabled"

    # Valid 4-joint command
    r_cmd = client.post("/api/v1/actuators/command", json={"targets_rad": [0.0, 0.2, -0.2, 0.1]})
    assert r_cmd.status_code == 200
    assert r_cmd.json()["delivery_state"] == "accepted"

    # Out-of-range command rejected (422)
    assert client.post("/api/v1/actuators/command", json={"targets_rad": [5.0, 0.0, 0.0, 0.1]}).status_code == 422

    # Stop (E-stop) latches and blocks commands (409)
    r_stop = client.post("/api/v1/actuators/stop")
    assert r_stop.status_code == 200
    assert r_stop.json()["safety_state"] == "estopped"
    assert client.post("/api/v1/actuators/command", json={"targets_rad": [0.0, 0.0, 0.0, 0.1]}).status_code == 409

    # Reset fault & disable & diagnostics
    assert client.post("/api/v1/actuators/reset-fault", json={"estop_released": True}).status_code == 200
    assert client.post("/api/v1/actuators/disable").status_code == 200
    r_diag = client.get("/api/v1/actuators/diagnostics")
    assert r_diag.status_code == 200
    assert r_diag.json()["diagnostics"]["accepted_commands"] >= 1

    client.post("/api/v1/communication/disconnect")
