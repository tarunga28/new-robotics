"""Unit and API regression tests for Part 4 Inverse Kinematics."""

import math

import pytest
from fastapi.testclient import TestClient

from app.kinematics import (
    ForwardKinematicsEngine,
    InvalidJointPositionError,
    InvalidLinkNameError,
    InverseKinematicsSolver,
)
from app.main import app
from app.robot import RobotConfig, load_urdf

client = TestClient(app)


def test_ik_reachable_roundtrip_and_limits() -> None:
    model = load_urdf(RobotConfig.from_env().urdf_path)
    fk = ForwardKinematicsEngine(model)
    ik = InverseKinematicsSolver(fk)

    ref_joints = {
        "base_joint": -0.5,
        "shoulder_joint": 0.4,
        "elbow_joint": -0.35,
        "gripper_joint": 0.3,
    }
    target = fk.calculate_link_transform("gripper_base_link", ref_joints)
    res = ik.solve_position(
        (target.x, target.y, target.z),
        initial_positions={"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": 0.3},
    )
    assert res.converged is True
    assert res.position_error < 1e-4
    assert math.isclose(res.joint_positions["gripper_joint"], 0.3, abs_tol=1e-9)

    # Verify all solved joints respect URDF limits
    for j in model.actuated_joints:
        val = res.joint_positions[j.name]
        assert j.limits is not None
        assert j.limits.lower <= val <= j.limits.upper

    # FK round-trip check
    achieved = fk.calculate_link_transform("gripper_base_link", res.joint_positions)
    err = math.sqrt(
        (achieved.x - target.x) ** 2
        + (achieved.y - target.y) ** 2
        + (achieved.z - target.z) ** 2
    )
    assert err < 1e-4


def test_ik_unreachable_target_and_input_validation() -> None:
    model = load_urdf(RobotConfig.from_env().urdf_path)
    ik = InverseKinematicsSolver(ForwardKinematicsEngine(model))

    # 5 metres away is far outside arm reach
    res = ik.solve_position((5.0, 5.0, 5.0), max_iterations=50)
    assert res.converged is False
    assert res.position_error > 1.0

    # Non-finite coordinates and unknown link must raise clean errors
    with pytest.raises(InvalidJointPositionError):
        ik.solve_position((float("nan"), 0.0, 0.2))
    with pytest.raises(InvalidLinkNameError):
        ik.solve_position((0.0, 0.0, 0.2), target_link="missing_link")


def test_ik_api_endpoints() -> None:
    info = client.get("/api/v1/kinematics/inverse/info")
    assert info.status_code == 200
    assert info.json()["solver"] == "damped_least_squares"

    # Compute a reachable target via FK endpoint first
    fk_resp = client.post(
        "/api/v1/kinematics/forward",
        json={
            "joint_positions": {
                "base_joint": 0.3,
                "shoulder_joint": 0.25,
                "elbow_joint": -0.2,
                "gripper_joint": 0.1,
            },
            "target_link": "gripper_base_link",
        },
    )
    pose = fk_resp.json()["pose"]
    target_xyz = [pose["x"], pose["y"], pose["z"]]

    solve_resp = client.post(
        "/api/v1/kinematics/inverse",
        json={"target_xyz": target_xyz},
    )
    assert solve_resp.status_code == 200
    assert solve_resp.json()["converged"] is True

    check_resp = client.post(
        "/api/v1/kinematics/inverse/check",
        json={"target_xyz": target_xyz},
    )
    assert check_resp.status_code == 200
    assert check_resp.json()["reachable"] is True

    multi_resp = client.post(
        "/api/v1/kinematics/inverse/solve-multiple",
        json={"targets": [target_xyz, [0.0, 0.0, 0.39]]},
    )
    assert multi_resp.status_code == 200
    assert multi_resp.json()["count"] == 2
    assert multi_resp.json()["all_converged"] is True
