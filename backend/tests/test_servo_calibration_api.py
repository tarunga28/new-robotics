"""FastAPI endpoint tests for Part 12 servo calibration, movement validation, and safety."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_servo_calibration_and_safety_api_endpoints() -> None:
    assert client.get("/api/v1/actuators/calibration/info").status_code == 200
    r_st = client.get("/api/v1/actuators/calibration/status")
    assert r_st.status_code == 200
    assert r_st.json()["all_calibrated"] is False

    r_prof = client.get("/api/v1/actuators/calibration/profiles")
    assert r_prof.status_code == 200
    assert len(r_prof.json()["profiles"]) == 4

    # Validate supplied test-only profiles
    payload = {
        "version": "1.0",
        "verification_notes": "test-only API fixture",
        "profiles": [
            {"motor_id": "M1", "joint_name": "base_joint", "min_rad": -1.5, "max_rad": 1.5, "min_pulse_us": 1000, "max_pulse_us": 2000, "status": "calibrated"},
            {"motor_id": "M2", "joint_name": "shoulder_joint", "min_rad": -1.5, "max_rad": 1.5, "min_pulse_us": 1000, "max_pulse_us": 2000, "status": "calibrated"},
            {"motor_id": "M3", "joint_name": "elbow_joint", "min_rad": -1.5, "max_rad": 1.5, "min_pulse_us": 1000, "max_pulse_us": 2000, "status": "calibrated"},
            {"motor_id": "M4", "joint_name": "gripper_joint", "min_rad": 0.0, "max_rad": 0.8, "neutral_rad": 0.4, "min_pulse_us": 1100, "max_pulse_us": 1900, "status": "calibrated"},
        ],
    }
    r_val = client.post("/api/v1/actuators/calibration/validate", json=payload)
    assert r_val.status_code == 200
    assert r_val.json()["valid"] is True

    # Movement validation (uncalibrated allowed=False rejected on default uncalibrated bundle)
    r_mv = client.post(
        "/api/v1/actuators/movement/validate",
        json={"current_positions": {"base_joint": 0.0}, "target_positions": {"base_joint": 0.2}, "duration_s": 1.0, "require_calibrated": True},
    )
    assert r_mv.status_code == 200
    assert r_mv.json()["approved"] is False

    # Safety endpoints: emergency-stop -> status -> reset -> diagnostics
    r_es = client.post("/api/v1/actuators/safety/emergency-stop")
    assert r_es.status_code == 200
    assert r_es.json()["safety_state"] == "estopped"

    r_sst = client.get("/api/v1/actuators/safety/status")
    assert r_sst.status_code == 200
    assert r_sst.json()["estop_latched"] is True
    assert r_sst.json()["physical_estop_verified"] is False

    assert client.post("/api/v1/actuators/safety/reset", json={"estop_released": False}).status_code == 409
    assert client.post("/api/v1/actuators/safety/reset", json={"estop_released": True}).status_code == 200

    r_diag = client.get("/api/v1/actuators/safety/diagnostics")
    assert r_diag.status_code == 200
    assert len(r_diag.json()["recent_events"]) >= 2
