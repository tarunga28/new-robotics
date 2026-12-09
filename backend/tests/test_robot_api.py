"""Automated tests for the VISION-X FastAPI robot model endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_robot_info_endpoint() -> None:
    response = client.get("/api/v1/robot/info")
    assert response.status_code == 200
    payload = response.json()
    assert payload["name"] == "VISION-X"
    assert payload["link_count"] == 7
    assert payload["joint_count"] == 6
    assert payload["actuator_count"] == 4
    assert payload["root_link"] == "base_link"
    assert payload["status"] == "valid"


def test_robot_joints_endpoint() -> None:
    response = client.get("/api/v1/robot/joints")
    assert response.status_code == 200
    payload = response.json()
    assert payload["robot"] == "VISION-X"
    assert payload["joint_count"] == 6
    assert payload["actuator_count"] == 4

    joints_by_name = {j["name"]: j for j in payload["joints"]}
    assert set(joints_by_name.keys()) == {
        "base_joint",
        "shoulder_joint",
        "elbow_joint",
        "gripper_mount_joint",
        "gripper_joint",
        "gripper_mimic_joint",
    }

    assert joints_by_name["base_joint"]["is_actuated"] is True
    assert joints_by_name["base_joint"]["axis"] == [0.0, 0.0, 1.0]
    assert joints_by_name["gripper_mount_joint"]["is_actuated"] is False
    assert joints_by_name["gripper_mimic_joint"]["is_actuated"] is False
    assert joints_by_name["gripper_mimic_joint"]["mimic"]["joint"] == "gripper_joint"


def test_robot_validate_endpoint() -> None:
    response = client.get("/api/v1/robot/validate")
    assert response.status_code == 200
    payload = response.json()
    assert payload["valid"] is True
    assert payload["errors"] == []
    assert payload["warnings"] == []
    assert "VISION-X" in payload["summary"]


def test_hardware_interfaces_are_configurable_and_physically_unknown() -> None:
    response = client.get("/api/v1/robot/hardware-interfaces")
    assert response.status_code == 200
    payload = response.json()
    assert payload["physical_measurements_confirmed"] is False
    assert payload["servo_standard"]["physical_measurement_status"] == "UNKNOWN"
    assert payload["servo_gripper"]["physical_measurement_status"] == "UNKNOWN"
    assert payload["bearing_main"]["physical_measurement_status"] == "UNKNOWN"
    assert payload["shaft_main"]["physical_measurement_status"] == "UNKNOWN"
    assert payload["camera_module"]["physical_measurement_status"] == "UNKNOWN"
    assert payload["camera_support"]["physical_measurement_status"] == "UNKNOWN"


def test_collision_baseline_api_keeps_unresolved_pairs_visible() -> None:
    response = client.get("/api/v1/robot/collision-baseline")
    assert response.status_code == 200
    payload = response.json()
    assert payload["fabrication_ready"] is False
    assert payload["penetration_events"] == 1875
    assert payload["evaluated_poses"] == 375
    assert len(payload["pairs"]) == 6
    assert all(pair["status"] == "UNRESOLVED_PENETRATION" for pair in payload["pairs"])
