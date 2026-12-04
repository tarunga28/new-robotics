"""Comprehensive mathematical and unit tests for VISION-X forward kinematics."""

import math

import numpy as np
import pytest

from app.kinematics import (
    DisconnectedChainError,
    ForwardKinematicsEngine,
    InvalidJointNameError,
    InvalidJointPositionError,
    InvalidTransformError,
    JointLimitViolationError,
    MimicCycleError,
    MissingJointPositionError,
    homogeneous_transform,
    identity_transform,
    multiply_transforms,
    rotation_axis_angle,
    rotation_matrix_to_quaternion,
    rotation_matrix_to_rpy,
    rotation_x,
    rotation_y,
    rotation_z,
    rpy_to_rotation_matrix,
    translation_matrix,
    validate_rotation_matrix,
    validate_transform_matrix,
)
from app.robot import RobotConfig, load_urdf, load_urdf_from_string


def test_identity_transformation() -> None:
    I = identity_transform()
    assert I.shape == (4, 4)
    assert np.allclose(I, np.eye(4))
    assert validate_transform_matrix(I)


def test_translation_transformation() -> None:
    T = translation_matrix(1.25, -0.5, 2.0)
    assert np.allclose(T[:3, 3], [1.25, -0.5, 2.0])
    assert np.allclose(T[:3, :3], np.eye(3))
    assert validate_transform_matrix(T)


def test_rotation_around_x_y_z() -> None:
    half_pi = math.pi / 2.0
    Rx = rotation_x(half_pi)
    Ry = rotation_y(half_pi)
    Rz = rotation_z(half_pi)

    assert np.allclose(Rx @ np.array([0.0, 1.0, 0.0]), [0.0, 0.0, 1.0], atol=1e-12)
    assert np.allclose(Ry @ np.array([0.0, 0.0, 1.0]), [1.0, 0.0, 0.0], atol=1e-12)
    assert np.allclose(Rz @ np.array([1.0, 0.0, 0.0]), [0.0, 1.0, 0.0], atol=1e-12)

    for R in (Rx, Ry, Rz):
        assert validate_rotation_matrix(R)
        assert np.allclose(R.T @ R, np.eye(3), atol=1e-12)
        assert math.isclose(float(np.linalg.det(R)), 1.0, abs_tol=1e-12)


def test_arbitrary_axis_rotation() -> None:
    # 120 deg about (1, 1, 1) cyclically permutes x -> y -> z -> x
    R = rotation_axis_angle((1.0, 1.0, 1.0), 2.0 * math.pi / 3.0)
    assert np.allclose(R @ np.array([1.0, 0.0, 0.0]), [0.0, 1.0, 0.0], atol=1e-12)
    assert np.allclose(R @ np.array([0.0, 1.0, 0.0]), [0.0, 0.0, 1.0], atol=1e-12)
    assert validate_rotation_matrix(R)


def test_invalid_joint_axis_rejected() -> None:
    with pytest.raises(InvalidTransformError):
        rotation_axis_angle((0.0, 0.0, 0.0), 0.5)


def test_rpy_transformation_and_quaternion_normalization() -> None:
    roll, pitch, yaw = 0.3, -0.4, 0.7
    R = rpy_to_rotation_matrix(roll, pitch, yaw)
    expected = rotation_z(yaw) @ rotation_y(pitch) @ rotation_x(roll)
    assert np.allclose(R, expected, atol=1e-12)

    r_out, p_out, y_out = rotation_matrix_to_rpy(R)
    assert math.isclose(r_out, roll, abs_tol=1e-12)
    assert math.isclose(p_out, pitch, abs_tol=1e-12)
    assert math.isclose(y_out, yaw, abs_tol=1e-12)

    q = rotation_matrix_to_quaternion(R)
    norm = math.sqrt(sum(c * c for c in q))
    assert math.isclose(norm, 1.0, abs_tol=1e-12)


def test_transformation_multiplication_order() -> None:
    T_rot = homogeneous_transform(rotation_z(math.pi / 2.0), (0.0, 0.0, 0.0))
    T_trans = translation_matrix(1.0, 0.0, 0.0)
    # Rotate first then translate in rotated frame -> (0, 1, 0)
    T_rt = multiply_transforms(T_rot, T_trans)
    assert np.allclose(T_rt[:3, 3], [0.0, 1.0, 0.0], atol=1e-12)
    # Translate first then rotate -> (1, 0, 0)
    T_tr = multiply_transforms(T_trans, T_rot)
    assert np.allclose(T_tr[:3, 3], [1.0, 0.0, 0.0], atol=1e-12)


def test_revolute_continuous_prismatic_fixed_and_mimic_chain() -> None:
    # Minimal analytical 4-joint test robot covering revolute, continuous, prismatic, fixed, mimic
    urdf = """
    <robot name="ANALYTICAL">
      <link name="base"/>
      <link name="l1"/>
      <link name="l2"/>
      <link name="l3"/>
      <link name="tip"/>
      <link name="mimic_tip"/>

      <joint name="j_rev" type="revolute">
        <parent link="base"/>
        <child link="l1"/>
        <origin xyz="0 0 1.0" rpy="0 0 0"/>
        <axis xyz="0 0 1"/>
        <limit lower="-3.14159" upper="3.14159" effort="1" velocity="1"/>
      </joint>

      <joint name="j_cont" type="continuous">
        <parent link="l1"/>
        <child link="l2"/>
        <origin xyz="1.0 0 0" rpy="0 0 0"/>
        <axis xyz="0 1 0"/>
      </joint>

      <joint name="j_pris" type="prismatic">
        <parent link="l2"/>
        <child link="l3"/>
        <origin xyz="0 0 0" rpy="0 0 0"/>
        <axis xyz="1 0 0"/>
        <limit lower="0.0" upper="2.0" effort="1" velocity="1"/>
      </joint>

      <joint name="j_fix" type="fixed">
        <parent link="l3"/>
        <child link="tip"/>
        <origin xyz="0 0 0.5" rpy="0 0 0"/>
      </joint>

      <joint name="j_mimic" type="prismatic">
        <parent link="l2"/>
        <child link="mimic_tip"/>
        <origin xyz="0 0 0" rpy="0 0 0"/>
        <axis xyz="0 1 0"/>
        <limit lower="-4.0" upper="4.0" effort="1" velocity="1"/>
        <mimic joint="j_pris" multiplier="-2.0" offset="0.1"/>
      </joint>
    </robot>
    """
    model = load_urdf_from_string(urdf)
    engine = ForwardKinematicsEngine(model)

    # Analytical case: j_rev = pi/2 (rotates +X to +Y), j_cont = 0, j_pris = 0.5 along local +X (world +Y)
    # l1 at (0, 0, 1.0), l2 at (0, 1.0, 1.0), l3 at (0, 1.5, 1.0), tip at (0, 1.5, 1.5)
    # mimic_tip: j_mimic = -2.0 * 0.5 + 0.1 = -0.9 along local +Y (which is world -X), so (+0.9, 1.0, 1.0)
    poses = engine.calculate_all_link_transforms(
        {"j_rev": math.pi / 2.0, "j_cont": 0.0, "j_pris": 0.5}
    )
    assert np.allclose([poses["tip"].x, poses["tip"].y, poses["tip"].z], [0.0, 1.5, 1.5], atol=1e-12)
    assert np.allclose(
        [poses["mimic_tip"].x, poses["mimic_tip"].y, poses["mimic_tip"].z],
        [0.9, 1.0, 1.0],
        atol=1e-12,
    )


def test_joint_validation_errors() -> None:
    model = load_urdf(RobotConfig.from_env().urdf_path)
    engine = ForwardKinematicsEngine(model)

    # Missing joint values (must not silently default to zero)
    with pytest.raises(MissingJointPositionError):
        engine.calculate_all_link_transforms({"base_joint": 0.0})

    # Invalid joint name
    with pytest.raises(InvalidJointNameError):
        engine.calculate_all_link_transforms({"nonexistent": 0.0}, default_missing_to_zero=True)

    # NaN and Inf
    with pytest.raises(InvalidJointPositionError):
        engine.calculate_all_link_transforms(
            {"base_joint": float("nan")}, default_missing_to_zero=True
        )
    with pytest.raises(InvalidJointPositionError):
        engine.calculate_all_link_transforms(
            {"base_joint": float("inf")}, default_missing_to_zero=True
        )

    # Joint limit violation
    with pytest.raises(JointLimitViolationError):
        engine.calculate_all_link_transforms(
            {"base_joint": 10.0}, default_missing_to_zero=True
        )


def test_mimic_cycle_detection() -> None:
    urdf = """
    <robot name="CYCLE">
      <link name="base"/>
      <link name="a"/>
      <link name="b"/>
      <joint name="j1" type="revolute">
        <parent link="base"/>
        <child link="a"/>
        <axis xyz="0 0 1"/>
        <limit lower="-1" upper="1" effort="1" velocity="1"/>
        <mimic joint="j2" multiplier="1"/>
      </joint>
      <joint name="j2" type="revolute">
        <parent link="base"/>
        <child link="b"/>
        <axis xyz="0 0 1"/>
        <limit lower="-1" upper="1" effort="1" velocity="1"/>
        <mimic joint="j1" multiplier="1"/>
      </joint>
    </robot>
    """
    engine = ForwardKinematicsEngine(load_urdf_from_string(urdf))
    with pytest.raises(MimicCycleError):
        engine.calculate_all_link_transforms({})


def test_disconnected_chain_detection() -> None:
    urdf = """
    <robot name="DISCONNECTED">
      <link name="base"/>
      <link name="child"/>
      <link name="island_a"/>
      <link name="island_b"/>
      <joint name="j1" type="fixed">
        <parent link="base"/>
        <child link="child"/>
      </joint>
      <joint name="j_cycle_1" type="fixed">
        <parent link="island_a"/>
        <child link="island_b"/>
      </joint>
      <joint name="j_cycle_2" type="fixed">
        <parent link="island_b"/>
        <child link="island_a"/>
      </joint>
    </robot>
    """
    engine = ForwardKinematicsEngine(load_urdf_from_string(urdf))
    with pytest.raises(DisconnectedChainError):
        engine.calculate_all_link_transforms({})


def test_vision_x_zero_configuration_analytical_heights() -> None:
    """Verify actual VISION-X URDF zero-pose link heights against analytical sum of z-offsets."""
    model = load_urdf(RobotConfig.from_env().urdf_path)
    engine = ForwardKinematicsEngine(model)
    zero_joints = {
        "base_joint": 0.0,
        "shoulder_joint": 0.0,
        "elbow_joint": 0.0,
        "gripper_joint": 0.0,
    }
    poses = engine.calculate_all_link_transforms(zero_joints)

    # Analytical z-offsets from vision_x.urdf:
    # base_joint: 0.05, shoulder_joint: +0.06 = 0.11, elbow_joint: +0.15 = 0.26,
    # gripper_mount_joint: +0.13 = 0.39, gripper_joint: +0.03 = 0.42 (y=+0.018)
    assert math.isclose(poses["turret_link"].z, 0.05, abs_tol=1e-12)
    assert math.isclose(poses["upper_arm_link"].z, 0.11, abs_tol=1e-12)
    assert math.isclose(poses["forearm_link"].z, 0.26, abs_tol=1e-12)
    assert math.isclose(poses["gripper_base_link"].z, 0.39, abs_tol=1e-12)
    assert math.isclose(poses["gripper_left_finger_link"].z, 0.42, abs_tol=1e-12)
    assert math.isclose(poses["gripper_left_finger_link"].y, 0.018, abs_tol=1e-12)
    assert math.isclose(poses["gripper_right_finger_link"].y, -0.018, abs_tol=1e-12)
