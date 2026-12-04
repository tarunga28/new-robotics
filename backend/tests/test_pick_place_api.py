"""FastAPI endpoint tests for Part 13 automatic pick-and-place."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_pick_place_api_lifecycle() -> None:
    client.post("/api/v1/actuators/safety/reset", json={"estop_released": True})

    r_info = client.get("/api/v1/pick-place/info")
    assert r_info.status_code == 200
    assert r_info.json()["execution_mode_default"] == "simulation"
    assert r_info.json()["physical_execution_enabled"] is False

    assert client.get("/api/v1/pick-place/status").status_code == 200

    req = {
        "world_objects": [
            {
                "object_id": "obj_red_1",
                "label": "red",
                "shape": "square",
                "robot_base_position": {"x": 0.18, "y": 0.0, "z": 0.20},
            }
        ],
        "destination_position_m": [0.16, 0.08, 0.20],
    }

    r_val = client.post("/api/v1/pick-place/validate", json=req)
    assert r_val.status_code == 200
    assert r_val.json()["valid"] is True

    r_plan = client.post("/api/v1/pick-place/plan", json=req)
    assert r_plan.status_code == 200
    assert r_plan.json()["state"] == "COMPLETED"

    r_exec = client.post("/api/v1/pick-place/execute", json=req)
    assert r_exec.status_code == 200
    exec_body = r_exec.json()
    assert exec_body["state"] == "COMPLETED"
    assert exec_body["simulated_grasp_verified"] is True
    assert exec_body["physical_grasp_verified"] is False
    task_id = exec_body["task_id"]

    assert client.get("/api/v1/pick-place/tasks").status_code == 200
    r_one = client.get(f"/api/v1/pick-place/tasks/{task_id}")
    assert r_one.status_code == 200
    assert r_one.json()["task_id"] == task_id

    assert client.post("/api/v1/pick-place/cancel").status_code == 200
    assert client.get("/api/v1/pick-place/diagnostics").status_code == 200
