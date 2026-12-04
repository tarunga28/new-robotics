"""Strict validation for four-actuator joint targets (no silent clamping)."""

import math

from app.actuators.actuator_config import ActuatorSystemConfig
from app.actuators.actuator_errors import ActuatorConfigError, ActuatorLimitError


def validate_joint_targets(
    targets_rad: list[float] | tuple[float, ...],
    config: ActuatorSystemConfig,
    *,
    require_calibrated: bool = True,
) -> tuple[float, float, float, float]:
    """Validate 4 finite joint targets against URDF/actuator limits."""
    if require_calibrated and not config.is_calibrated:
        raise ActuatorConfigError(
            "Actuator profiles are UNCONFIGURED/uncalibrated; hardware calibration is required."
        )
    if len(targets_rad) != 4:
        raise ActuatorLimitError(f"Expected exactly 4 joint targets (M1..M4), got {len(targets_rad)}.")

    validated: list[float] = []
    for spec, val in zip(config.actuators, targets_rad):
        if not isinstance(val, (int, float)) or not math.isfinite(val):
            raise ActuatorLimitError(f"{spec.motor_id} ({spec.joint_name}) target must be finite, got {val}.")
        fval = float(val)
        if fval < spec.min_rad or fval > spec.max_rad:
            raise ActuatorLimitError(
                f"{spec.motor_id} ({spec.joint_name}) target {fval:.4f} rad outside "
                f"[{spec.min_rad:.4f}, {spec.max_rad:.4f}] rad."
            )
        validated.append(fval)
    return (validated[0], validated[1], validated[2], validated[3])
