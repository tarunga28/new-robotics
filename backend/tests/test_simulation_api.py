"""FastAPI integration tests for Part 6 MuJoCo simulation endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_simulation_api_full_workflow() -> None:
    # 1. Initialize
    init_resp = client.post("/api/v1/simulation/initialize")
    assert init_resp.status_code == 200
    init_data = init_resp.json()
    assert init_data["independent_actuator_count"] == 4
    assert init_data["simulation_status"] == "ready"

    # 2. Info
    info_resp = client.get("/api/v1/simulation/info")
    assert info_resp.status_code == 200
    assert info_resp.json()["loaded_model"] == "vision_x"

    # 3. Reset
    reset_resp = client.post("/api/v1/simulation/reset")
    assert reset_resp.status_code == 200
    assert reset_resp.json()["simulation_time"] == 0.0

    # 4. Control + Step + State
    ctrl_resp = client.post(
        "/api/v1/simulation/control",
        json={"joint_targets": {"base_joint": 0.3, "gripper_joint": 0.2}},
    )
    assert ctrl_resp.status_code == 200

    step_resp = client.post("/api/v1/simulation/step", json={"steps": 25})
    assert step_resp.status_code == 200
    assert step_resp.json()["simulation_time"] > 0.0

    state_resp = client.get("/api/v1/simulation/state")
    assert state_resp.status_code == 200
    assert "joint_states" in state_resp.json()
    assert "end_effector" in state_resp.json()

    # 5. Collisions
    coll_resp = client.get("/api/v1/simulation/collisions")
    assert coll_resp.status_code == 200
    assert "collision_count" in coll_resp.json()

    # 6. Plan a Part 5 trajectory and execute it inside MuJoCo
    client.post("/api/v1/simulation/reset")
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
                "base_joint": 0.3,
                "shoulder_joint": 0.2,
                "elbow_joint": -0.2,
                "gripper_joint": 0.2,
            },
            "profile": "quintic",
            "speed_scale": 0.8,
        },
    )
    assert plan_resp.status_code == 200
    exec_resp = client.post("/api/v1/simulation/trajectory/execute", json=plan_resp.json())
    assert exec_resp.status_code == 200
    exec_data = exec_resp.json()
    assert exec_data["completed"] is True
    assert exec_data["fk_position_error"] < 1e-3

    # 7. Stop
    stop_resp = client.post("/api/v1/simulation/stop")
    assert stop_resp.status_code == 200
    assert stop_resp.json()["simulation_status"] == "stopped"

    # 8. Invalid control request rejected
    bad_ctrl = client.post(
        "/api/v1/simulation/control",
        json={"joint_targets": {"nonexistent_joint": 0.5}},
    )
    assert bad_ctrl.status_code == 422
