"""Movement and full-trajectory validation engine (Part 12)."""

import math
from typing import Any

from app.actuators.actuator_errors import ActuatorConfigError, ActuatorLimitError
from app.actuators.actuator_types import ActuatorSafetyState
from app.actuators.calibration import ServoCalibrationBundle, angle_to_pulse_us
from app.motion import Trajectory


def validate_movement_request(
    current_positions: dict[str, float],
    target_positions: dict[str, float],
    duration_s: float,
    bundle: ServoCalibrationBundle,
    safety_state: ActuatorSafetyState,
    *,
    require_calibrated: bool = True,
) -> dict[str, Any]:
    """Validate a single or synchronized 4-joint movement against all safety & limit layers."""
    errors: list[str] = []
    pulses: dict[str, int] = {}

    if safety_state in (ActuatorSafetyState.ESTOPPED, ActuatorSafetyState.FAULTED):
        errors.append(f"Movement blocked by safety state: {safety_state.value}.")
    if not math.isfinite(duration_s) or duration_s <= 0.0:
        errors.append(f"Movement duration must be finite and > 0, got {duration_s}.")

    for joint_name, target in target_positions.items():
        profile = bundle.by_joint_name(joint_name)
        if profile is None:
            errors.append(f"Unknown joint name: '{joint_name}'.")
            continue
        if not math.isfinite(target):
            errors.append(f"{joint_name}: target must be finite, got {target}.")
            continue
        if target < profile.min_rad or target > profile.max_rad:
            errors.append(
                f"{joint_name}: target {target:.4f} rad outside [{profile.min_rad:.4f}, {profile.max_rad:.4f}] rad."
            )
            continue

        cur = current_positions.get(joint_name, target)
        if not math.isfinite(cur):
            errors.append(f"{joint_name}: current position must be finite.")
            continue
        if duration_s > 0.0 and math.isfinite(duration_s):
            avg_vel = abs(target - cur) / duration_s
            if avg_vel > profile.max_velocity_rad_s + 1e-6:
                errors.append(
                    f"{joint_name}: required velocity {avg_vel:.3f} rad/s exceeds limit {profile.max_velocity_rad_s:.3f} rad/s."
                )

        if require_calibrated:
            try:
                pulses[joint_name] = angle_to_pulse_us(target, profile)
            except (ActuatorConfigError, ActuatorLimitError) as exc:
                errors.append(str(exc))

    return {
        "approved": len(errors) == 0,
        "errors": errors,
        "computed_pulses_us": pulses,
    }


def validate_trajectory_against_limits(
    trajectory: Trajectory,
    bundle: ServoCalibrationBundle,
    safety_state: ActuatorSafetyState,
    *,
    require_calibrated: bool = True,
) -> dict[str, Any]:
    """Validate EVERY sampled point of a Part 5 Trajectory against actuator & pulse limits."""
    errors: list[str] = []
    if safety_state in (ActuatorSafetyState.ESTOPPED, ActuatorSafetyState.FAULTED):
        errors.append(f"Trajectory blocked by safety state: {safety_state.value}.")

    for idx, pt in enumerate(trajectory.points):
        for profile in bundle.profiles:
            if profile.joint_name not in pt.positions:
                continue
            pos = pt.positions[profile.joint_name]
            vel = abs(pt.velocities.get(profile.joint_name, 0.0))
            acc = abs(pt.accelerations.get(profile.joint_name, 0.0))
            if pos < profile.min_rad - 1e-6 or pos > profile.max_rad + 1e-6:
                errors.append(f"Point {idx} ({profile.joint_name}): position {pos:.4f} out of limits.")
            if vel > profile.max_velocity_rad_s + 1e-3:
                errors.append(f"Point {idx} ({profile.joint_name}): velocity {vel:.3f} exceeds limit.")
            if acc > profile.max_acceleration_rad_s2 + 1e-2:
                errors.append(f"Point {idx} ({profile.joint_name}): acceleration {acc:.3f} exceeds limit.")
            if require_calibrated:
                try:
                    angle_to_pulse_us(pos, profile)
                except (ActuatorConfigError, ActuatorLimitError) as exc:
                    errors.append(f"Point {idx}: {exc}")
        if len(errors) >= 10:
            break

    return {
        "approved": len(errors) == 0,
        "checked_points": len(trajectory.points),
        "errors": errors,
    }
