"""FastAPI integration tests for VISION-X Part 5 motion planning endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_motion_info_endpoint() -> None:
    resp = client.get("/api/v1/motion/info")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ready"
    assert set(data["supported_interpolation_methods"]) == {"cubic", "quintic"}
    assert set(data["supported_velocity_profiles"]) == {"trapezoidal", "scurve"}
    assert len(data["actuated_joints"]) == 4


def test_motion_plan_validate_sample_retime_endpoints() -> None:
    plan_resp = client.post(
        "/api/v1/motion/trajectory/plan",
        json={
            "start_positions": {
                "base_joint": 0.0,
                "shoulder_joint": 0.0,
                "elbow_joint": 0.0,
                "gripper_joint": 0.0,
            },
            "target_positions": {
                "base_joint": 0.5,
                "shoulder_joint": 0.3,
                "elbow_joint": -0.3,
                "gripper_joint": 0.2,
            },
            "profile": "quintic",
            "speed_scale": 0.6,
        },
    )
    assert plan_resp.status_code == 200
    traj = plan_resp.json()
    assert traj["status"] == "validated"
    assert len(traj["points"]) >= 2

    # Validate
    val_resp = client.post("/api/v1/motion/trajectory/validate", json=traj)
    assert val_resp.status_code == 200
    assert val_resp.json()["valid"] is True

    # Sample
    sample_resp = client.post(
        "/api/v1/motion/trajectory/sample",
        json={"trajectory": traj, "time": traj["duration"] / 2.0},
    )
    assert sample_resp.status_code == 200
    assert "positions" in sample_resp.json()

    # Retime
    retime_resp = client.post(
        "/api/v1/motion/trajectory/retime",
        json={"trajectory": traj, "new_duration": traj["duration"] * 1.5},
    )
    assert retime_resp.status_code == 200
    assert retime_resp.json()["duration"] > traj["duration"]


def test_motion_blend_endpoint() -> None:
    resp = client.post(
        "/api/v1/motion/trajectory/blend",
        json={
            "waypoints": [
                {"base_joint": 0.0, "shoulder_joint": 0.0},
                {"base_joint": 0.3, "shoulder_joint": 0.2},
                {"base_joint": 0.6, "shoulder_joint": 0.4},
            ],
            "blend_radius": 0.2,
            "speed_scale": 0.7,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "validated"
    assert data["profile"] == "blended_quintic"
