"""Comprehensive unit & integration tests for VISION-X Part 5 trajectory planning."""

import math

import numpy as np
import pytest

from app.kinematics import ForwardKinematicsEngine
from app.kinematics.inverse_kinematics import InverseKinematicsSolver
from app.motion import (
    ConstraintViolationError,
    CubicPolynomial,
    InvalidBlendError,
    InvalidDurationError,
    InvalidSampleTimeError,
    InvalidSpeedScaleError,
    InvalidTrajectoryError,
    QuinticPolynomial,
    SCurveProfile,
    TrajectoryPlanner,
    TrapezoidalProfile,
)
from app.robot import RobotConfig, load_urdf


@pytest.fixture()
def vision_x_model():
    return load_urdf(RobotConfig.from_env().urdf_path)


@pytest.fixture()
def planner(vision_x_model):
    return TrajectoryPlanner(vision_x_model)


# --- Polynomial Tests ---


def test_cubic_polynomial_coefficients_and_boundaries() -> None:
    poly = CubicPolynomial.from_boundary_conditions(q0=0.0, qf=1.0, duration=2.0, v0=0.0, vf=0.0)
    # Analytical rest-to-rest cubic: a0=0, a1=0, a2=3/4=0.75, a3=-2/8=-0.25
    assert math.isclose(poly.a0, 0.0, abs_tol=1e-12)
    assert math.isclose(poly.a1, 0.0, abs_tol=1e-12)
    assert math.isclose(poly.a2, 0.75, abs_tol=1e-12)
    assert math.isclose(poly.a3, -0.25, abs_tol=1e-12)

    p0, v0, _, _ = poly.evaluate(0.0)
    pf, vf, _, _ = poly.evaluate(2.0)
    pm, vm, _, _ = poly.evaluate(1.0)
    assert math.isclose(p0, 0.0, abs_tol=1e-12)
    assert math.isclose(v0, 0.0, abs_tol=1e-12)
    assert math.isclose(pf, 1.0, abs_tol=1e-12)
    assert math.isclose(vf, 0.0, abs_tol=1e-12)
    assert math.isclose(pm, 0.5, abs_tol=1e-12)
    assert math.isclose(vm, 0.75, abs_tol=1e-12)


def test_quintic_polynomial_coefficients_and_c2_boundaries() -> None:
    poly = QuinticPolynomial.from_boundary_conditions(
        q0=-0.5, qf=0.5, duration=2.0, v0=0.0, vf=0.0, acc0=0.0, accf=0.0
    )
    p0, v0, a0, _ = poly.evaluate(0.0)
    pf, vf, af, _ = poly.evaluate(2.0)
    assert math.isclose(p0, -0.5, abs_tol=1e-12)
    assert math.isclose(v0, 0.0, abs_tol=1e-12)
    assert math.isclose(a0, 0.0, abs_tol=1e-12)
    assert math.isclose(pf, 0.5, abs_tol=1e-12)
    assert math.isclose(vf, 0.0, abs_tol=1e-12)
    assert math.isclose(af, 0.0, abs_tol=1e-12)


def test_polynomial_invalid_inputs() -> None:
    with pytest.raises(InvalidDurationError):
        CubicPolynomial.from_boundary_conditions(0.0, 1.0, duration=0.0)
    with pytest.raises(InvalidDurationError):
        QuinticPolynomial.from_boundary_conditions(0.0, 1.0, duration=-1.0)
    with pytest.raises(InvalidTrajectoryError):
        CubicPolynomial.from_boundary_conditions(float("nan"), 1.0, duration=1.0)


# --- Velocity Profile Tests ---


def test_trapezoidal_and_triangular_profiles() -> None:
    # Long distance -> trapezoidal (has cruise phase)
    trap = TrapezoidalProfile.plan(0.0, 4.0, max_vel=1.0, max_acc=2.0)
    assert trap.is_triangular is False
    assert trap.cruise_time > 0.0
    p0, v0, a0, _ = trap.evaluate(0.0)
    pm, vm, am, _ = trap.evaluate(trap.duration / 2.0)
    pf, vf, af, _ = trap.evaluate(trap.duration)
    assert math.isclose(p0, 0.0, abs_tol=1e-9)
    assert math.isclose(v0, 0.0, abs_tol=1e-9)
    assert math.isclose(a0, 2.0, abs_tol=1e-9)
    assert math.isclose(vm, 1.0, abs_tol=1e-9)
    assert math.isclose(am, 0.0, abs_tol=1e-9)
    assert math.isclose(pf, 4.0, abs_tol=1e-9)
    assert math.isclose(vf, 0.0, abs_tol=1e-9)
    assert math.isclose(af, -2.0, abs_tol=1e-9)

    # Short distance -> triangular (no cruise phase)
    tri = TrapezoidalProfile.plan(0.0, 0.2, max_vel=2.0, max_acc=2.0)
    assert tri.is_triangular is True
    _, v_mid, _, _ = tri.evaluate(tri.duration / 2.0)
    assert abs(v_mid) < 2.0


def test_scurve_jerk_limited_profile() -> None:
    max_v, max_a, max_j = 1.0, 2.0, 5.0
    scurve = SCurveProfile.plan(0.0, 1.0, max_vel=max_v, max_acc=max_a, max_jerk=max_j)
    ts = np.linspace(0.0, scurve.duration, 200)
    for t in ts:
        _, v, a, j = scurve.evaluate(float(t))
        assert abs(v) <= max_v + 1e-6
        assert abs(a) <= max_a + 1e-6
        assert abs(j) <= max_j + 1e-6


# --- Trajectory Generation, Synchronization & Sampling ---


def test_single_and_four_joint_synchronized_planning(planner) -> None:
    # Single joint
    t1 = planner.plan({"base_joint": 0.0}, {"base_joint": 0.8}, profile="cubic")
    assert t1.status == "validated"
    assert math.isclose(t1.points[0].positions["base_joint"], 0.0, abs_tol=1e-9)
    assert math.isclose(t1.points[-1].positions["base_joint"], 0.8, abs_tol=1e-9)

    # 4-joint synchronized with mimic propagation
    start = {
        "base_joint": 0.0,
        "shoulder_joint": -0.2,
        "elbow_joint": 0.1,
        "gripper_joint": 0.0,
    }
    target = {
        "base_joint": 0.9,
        "shoulder_joint": 0.4,
        "elbow_joint": -0.5,
        "gripper_joint": 0.4,
    }
    traj = planner.plan(start, target, profile="quintic", speed_scale=0.5)
    assert traj.status == "validated"
    assert "gripper_mimic_joint" in traj.joint_names
    assert math.isclose(traj.points[-1].positions["gripper_mimic_joint"], -0.4, abs_tol=1e-9)

    # Sampling at midpoint
    mid = planner.sample(traj, traj.duration / 2.0)
    assert math.isclose(mid.time, traj.duration / 2.0, abs_tol=1e-9)
    assert 0.0 < mid.positions["base_joint"] < 0.9

    with pytest.raises(InvalidSampleTimeError):
        planner.sample(traj, traj.duration + 1.0)


def test_trajectory_invalid_inputs_and_limits(planner) -> None:
    with pytest.raises(ConstraintViolationError):
        planner.plan({"base_joint": 0.0}, {"base_joint": 5.0})  # exceeds URDF limit
    with pytest.raises(InvalidTrajectoryError):
        planner.plan({"base_joint": float("nan")}, {"base_joint": 0.2})
    with pytest.raises(InvalidTrajectoryError):
        planner.plan({"base_joint": 0.0}, {"shoulder_joint": 0.2})  # mismatched joints
    with pytest.raises(InvalidSpeedScaleError):
        planner.plan({"base_joint": 0.0}, {"base_joint": 0.5}, speed_scale=1.5)


# --- Blending & Retiming ---


def test_multi_waypoint_blending_and_invalid_radius(planner) -> None:
    wps = [
        {"base_joint": 0.0, "shoulder_joint": 0.0},
        {"base_joint": 0.4, "shoulder_joint": 0.2},
        {"base_joint": 0.8, "shoulder_joint": 0.5},
    ]
    blended = planner.blend(wps, blend_radius=0.25, speed_scale=0.8)
    assert blended.status == "validated"
    assert math.isclose(blended.points[0].positions["base_joint"], 0.0, abs_tol=1e-9)
    assert math.isclose(blended.points[-1].positions["base_joint"], 0.8, abs_tol=1e-9)

    with pytest.raises(InvalidBlendError):
        planner.blend(wps, blend_radius=0.9)


def test_retiming_preserves_path_and_scales_derivatives(planner) -> None:
    traj = planner.plan(
        {"base_joint": 0.0, "shoulder_joint": 0.0},
        {"base_joint": 0.6, "shoulder_joint": 0.3},
        profile="quintic",
        duration=2.0,
    )
    retimed = planner.retime(traj, new_duration=4.0)  # alpha = 2.0
    assert math.isclose(retimed.duration, 4.0, abs_tol=1e-9)

    mid_idx = len(traj.points) // 2
    p_orig = traj.points[mid_idx]
    p_new = retimed.points[mid_idx]

    # Geometric path preserved
    assert math.isclose(p_new.positions["base_joint"], p_orig.positions["base_joint"], abs_tol=1e-9)
    # Derivatives scaled by 1/alpha, 1/alpha^2, 1/alpha^3
    assert math.isclose(p_new.velocities["base_joint"], p_orig.velocities["base_joint"] / 2.0, abs_tol=1e-9)
    assert math.isclose(
        p_new.accelerations["base_joint"], p_orig.accelerations["base_joint"] / 4.0, abs_tol=1e-9
    )
    assert p_orig.jerks is not None and p_new.jerks is not None
    assert math.isclose(p_new.jerks["base_joint"], p_orig.jerks["base_joint"] / 8.0, abs_tol=1e-9)

    with pytest.raises(InvalidDurationError):
        planner.retime(traj, new_duration=-1.0)


# --- Full Pipeline Integration: Target XYZ -> IK -> Trajectory -> FK ---


def test_ik_to_trajectory_to_fk_pipeline(vision_x_model, planner) -> None:
    fk = ForwardKinematicsEngine(vision_x_model)
    ik = InverseKinematicsSolver(fk)

    # Pick a known reachable Cartesian target by evaluating FK at a valid arm config
    ground_truth_joints = {
        "base_joint": 0.4,
        "shoulder_joint": 0.35,
        "elbow_joint": -0.3,
        "gripper_joint": 0.25,
    }
    target_pose = fk.calculate_link_transform("gripper_base_link", ground_truth_joints)
    target_xyz = (target_pose.x, target_pose.y, target_pose.z)

    start_joints = {
        "base_joint": 0.0,
        "shoulder_joint": 0.0,
        "elbow_joint": 0.0,
        "gripper_joint": 0.25,  # gripper state should be preserved
    }
    ik_res = ik.solve_position(target_xyz, initial_positions=start_joints)
    assert ik_res.converged is True
    assert ik_res.position_error < 1e-3
    assert math.isclose(ik_res.joint_positions["gripper_joint"], 0.25, abs_tol=1e-9)

    traj = planner.plan(start_joints, ik_res.joint_positions, profile="scurve", speed_scale=0.8)
    assert traj.status == "validated"

    # Evaluate final trajectory state with FK and verify end-effector reaches target_xyz
    final_actuated = {j.name: traj.points[-1].positions[j.name] for j in vision_x_model.actuated_joints}
    final_pose = fk.calculate_link_transform("gripper_base_link", final_actuated)
    dist = math.sqrt(
        (final_pose.x - target_xyz[0]) ** 2
        + (final_pose.y - target_xyz[1]) ** 2
        + (final_pose.z - target_xyz[2]) ** 2
    )
    assert dist < 1e-3
