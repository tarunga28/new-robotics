"""Joint-level transformation, mimic resolution, and joint-state validation."""

from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np

from app.kinematics.kinematics_errors import (
    InvalidJointNameError,
    InvalidJointPositionError,
    JointLimitViolationError,
    MimicCycleError,
    MissingJointPositionError,
    UnsupportedJointTypeError,
)
from app.kinematics.transformations import (
    homogeneous_transform,
    identity_transform,
    multiply_transforms,
    normalize_axis,
    rotation_axis_angle,
    rpy_to_rotation_matrix,
    translation_matrix,
)
from app.robot.joint_model import JointModel
from app.robot.robot_model import RobotModel

SUPPORTED_JOINT_TYPES: frozenset[str] = frozenset(
    {"revolute", "continuous", "prismatic", "fixed"}
)


def _validate_numeric_position(joint_name: str, raw_value: object) -> float:
    if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
        raise InvalidJointPositionError(
            f"Joint '{joint_name}' position must be a finite number, got {type(raw_value).__name__}."
        )
    value = float(raw_value)
    if not math.isfinite(value):
        raise InvalidJointPositionError(
            f"Joint '{joint_name}' position must be finite (not NaN or Inf), got {raw_value!r}."
        )
    return value


def validate_joint_limits(joint: JointModel, position: float, *, tol: float = 1e-9) -> None:
    """Validate that a joint position lies within its URDF limits (if defined)."""
    if joint.joint_type in ("fixed", "continuous") or joint.limits is None:
        return
    if joint.limits.lower is not None and position < joint.limits.lower - tol:
        raise JointLimitViolationError(
            f"Joint '{joint.name}' position {position} is below lower limit {joint.limits.lower}."
        )
    if joint.limits.upper is not None and position > joint.limits.upper + tol:
        raise JointLimitViolationError(
            f"Joint '{joint.name}' position {position} exceeds upper limit {joint.limits.upper}."
        )


def resolve_joint_positions(
    model: RobotModel,
    joint_positions: Mapping[str, float],
    *,
    default_missing_to_zero: bool = False,
    check_limits: bool = True,
) -> dict[str, float]:
    """Validate and resolve joint positions for all joints in the robot model.

    - Validates every supplied joint name exists in the URDF.
    - Rejects NaN, Inf, and non-numeric values.
    - Requires all independently actuated joints unless `default_missing_to_zero=True`.
    - Resolves mimic joints and detects mimic cycles.
    - Enforces joint limits when `check_limits=True`.
    """
    # 1. Validate supplied joint names and numeric values
    supplied: dict[str, float] = {}
    for joint_name, raw_val in joint_positions.items():
        if joint_name not in model.joints:
            raise InvalidJointNameError(
                f"Unknown joint '{joint_name}'. Available joints: {', '.join(model.joint_names)}."
            )
        supplied[joint_name] = _validate_numeric_position(joint_name, raw_val)

    # 2. Check for missing independently actuated joints
    missing_actuated = [
        joint.name for joint in model.actuated_joints if joint.name not in supplied
    ]
    if missing_actuated and not default_missing_to_zero:
        raise MissingJointPositionError(
            "Missing required joint position(s): "
            f"{', '.join(missing_actuated)}. "
            "Provide all actuated joints or set default_missing_to_zero=True."
        )

    resolved: dict[str, float] = {}
    for joint in model.joints.values():
        if joint.joint_type == "fixed":
            resolved[joint.name] = 0.0
        elif joint.is_actuated:
            resolved[joint.name] = supplied.get(joint.name, 0.0)

    # 3. Resolve mimic joints with cycle detection
    def _resolve_mimic(joint_name: str, stack: set[str]) -> float:
        if joint_name in resolved:
            return resolved[joint_name]
        if joint_name in stack:
            raise MimicCycleError(
                f"Mimic joint cycle detected involving joint '{joint_name}'."
            )
        joint = model.joints.get(joint_name)
        if joint is None:
            raise InvalidJointNameError(f"Mimic target joint '{joint_name}' does not exist.")
        if not joint.is_mimic or joint.mimic is None:
            return resolved.get(joint_name, 0.0)

        stack.add(joint_name)
        target_value = _resolve_mimic(joint.mimic.joint, stack)
        stack.remove(joint_name)

        computed = joint.mimic.multiplier * target_value + joint.mimic.offset
        resolved[joint_name] = computed
        return computed

    for joint in model.mimic_joints:
        _resolve_mimic(joint.name, set())

    # 4. Validate joint limits across all resolved joints
    if check_limits:
        for joint_name, value in resolved.items():
            validate_joint_limits(model.joints[joint_name], value)

    return resolved


def compute_joint_origin_transform(joint: JointModel) -> np.ndarray:
    """Compute the static URDF joint origin transform T_origin."""
    R_origin = rpy_to_rotation_matrix(
        joint.origin.rpy[0], joint.origin.rpy[1], joint.origin.rpy[2]
    )
    return homogeneous_transform(R_origin, joint.origin.xyz)


def compute_joint_motion_transform(joint: JointModel, position: float) -> np.ndarray:
    """Compute the motion transform T_motion for a single joint at `position`."""
    if joint.joint_type not in SUPPORTED_JOINT_TYPES:
        raise UnsupportedJointTypeError(
            f"Joint '{joint.name}' has unsupported type '{joint.joint_type}'. "
            f"Supported types: {', '.join(sorted(SUPPORTED_JOINT_TYPES))}."
        )

    pos = _validate_numeric_position(joint.name, position)

    if joint.joint_type == "fixed":
        return identity_transform()

    if joint.axis is None:
        raise UnsupportedJointTypeError(
            f"Movable joint '{joint.name}' ({joint.joint_type}) is missing an axis definition."
        )

    if joint.joint_type in ("revolute", "continuous"):
        R_motion = rotation_axis_angle(joint.axis, pos)
        return homogeneous_transform(R_motion, (0.0, 0.0, 0.0))

    # prismatic
    unit_axis = normalize_axis(joint.axis)
    displacement = unit_axis * pos
    return translation_matrix(
        float(displacement[0]), float(displacement[1]), float(displacement[2])
    )


def compute_joint_transform(joint: JointModel, position: float) -> np.ndarray:
    """Compute T_parent_child = T_origin @ T_motion for a single joint."""
    T_origin = compute_joint_origin_transform(joint)
    T_motion = compute_joint_motion_transform(joint, position)
    return multiply_transforms(T_origin, T_motion)
