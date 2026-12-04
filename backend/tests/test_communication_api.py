"""FastAPI endpoint tests for Part 10 communication protocol."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_communication_api_simulator_lifecycle() -> None:
    # Ensure disconnected
    client.post("/api/v1/communication/disconnect")

    r_info = client.get("/api/v1/communication/info")
    assert r_info.status_code == 200
    assert r_info.json()["actuator_count"] == 4
    assert r_info.json()["motor_control_enabled"] is False

    # Ping while disconnected returns 409
    assert client.post("/api/v1/communication/ping").status_code == 409

    # Connect using simulator (must NOT claim hardware_connected=True)
    r_conn = client.post("/api/v1/communication/connect", json={"use_simulator": True})
    assert r_conn.status_code == 200
    body = r_conn.json()
    assert body["connection_state"] == "connected"
    assert body["is_simulated"] is True
    assert body["hardware_connected"] is False

    # Status
    r_st = client.get("/api/v1/communication/status")
    assert r_st.status_code == 200
    assert r_st.json()["hardware_connected"] is False

    # Ping
    r_ping = client.post("/api/v1/communication/ping")
    assert r_ping.status_code == 200
    assert r_ping.json()["delivery_state"] == "acknowledged"

    # Test-message: status and valid 4-joint targets
    r_msg = client.post("/api/v1/communication/test-message", json={"action": "status"})
    assert r_msg.status_code == 200
    assert r_msg.json()["actuator_count"] == 4

    r_jt = client.post(
        "/api/v1/communication/test-message",
        json={"action": "joint_targets", "joint_targets_rad": [0.0, 0.2, -0.2, 0.1]},
    )
    assert r_jt.status_code == 200
    assert r_jt.json()["delivery_state"] == "accepted"

    # Diagnostics
    r_diag = client.get("/api/v1/communication/diagnostics")
    assert r_diag.status_code == 200
    assert r_diag.json()["diagnostics"]["valid_packets_rx"] >= 4

    # Disconnect
    r_disc = client.post("/api/v1/communication/disconnect")
    assert r_disc.status_code == 200
    assert r_disc.json()["connection_state"] == "disconnected"
