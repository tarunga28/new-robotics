"""End-to-end integration tests for VISION-X Forward Kinematics FastAPI endpoints."""

import math

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_kinematics_info_endpoint() -> None:
    response = client.get("/api/v1/kinematics/info")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["robot_model"] == "VISION-X"
    assert payload["root_link"] == "base_link"
    assert payload["independent_actuator_count"] == 4
    assert payload["quaternion_convention"] == "xyzw"
    assert set(payload["supported_joint_types"]) == {
        "continuous",
        "fixed",
        "prismatic",
        "revolute",
    }


def test_kinematics_forward_endpoint_actual_urdf() -> None:
    response = client.post(
        "/api/v1/kinematics/forward",
        json={
            "joint_positions": {
                "base_joint": 0.0,
                "shoulder_joint": 0.0,
                "elbow_joint": 0.0,
                "gripper_joint": 0.2,
            },
            "target_link": "gripper_base_link",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["robot_model"] == "VISION-X"
    assert payload["target_link"] == "gripper_base_link"
    # Verify mimic joint was computed automatically (-1.0 * 0.2 = -0.2)
    assert math.isclose(
        payload["resolved_joint_positions"]["gripper_mimic_joint"], -0.2, abs_tol=1e-12
    )
    pose = payload["pose"]
    assert math.isclose(pose["x"], 0.0, abs_tol=1e-12)
    assert math.isclose(pose["y"], 0.0, abs_tol=1e-12)
    assert math.isclose(pose["z"], 0.39, abs_tol=1e-12)
    assert pose["quaternion_convention"] == "xyzw"
    assert len(pose["transformation_matrix"]) == 4


def test_kinematics_all_links_endpoint() -> None:
    response = client.post(
        "/api/v1/kinematics/forward/all-links",
        json={
            "joint_positions": {
                "base_joint": 0.5,
                "shoulder_joint": 0.3,
                "elbow_joint": -0.4,
                "gripper_joint": 0.1,
            }
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["robot_model"] == "VISION-X"
    assert len(payload["links"]) == 7
    assert "base_link" in payload["links"]
    assert "gripper_left_finger_link" in payload["links"]
    assert "gripper_right_finger_link" in payload["links"]


def test_kinematics_forward_rejects_invalid_inputs() -> None:
    # Missing required actuated joints
    resp_missing = client.post(
        "/api/v1/kinematics/forward",
        json={"joint_positions": {"base_joint": 0.0}},
    )
    assert resp_missing.status_code == 422

    # Out of limits
    resp_limit = client.post(
        "/api/v1/kinematics/forward",
        json={
            "joint_positions": {
                "base_joint": 5.0,
                "shoulder_joint": 0.0,
                "elbow_joint": 0.0,
                "gripper_joint": 0.0,
            }
        },
    )
    assert resp_limit.status_code == 422

    # Unknown target link
    resp_link = client.post(
        "/api/v1/kinematics/forward",
        json={
            "joint_positions": {
                "base_joint": 0.0,
                "shoulder_joint": 0.0,
                "elbow_joint": 0.0,
                "gripper_joint": 0.0,
            },
            "target_link": "nonexistent_link",
        },
    )
    assert resp_link.status_code == 422
