"""Joint angle (radians) <-> PWM pulse width (microseconds) mapping with direction support."""

import math

from app.actuators.actuator_errors import ActuatorConfigError, ActuatorLimitError
from app.actuators.calibration.calibration_types import CalibrationStatus, ServoProfile


def angle_to_pulse_us(angle_rad: float, profile: ServoProfile) -> int:
    """Map a validated radian angle to calibrated servo pulse width in microseconds.

    Supports direction (+1 normal, -1 inverted). Never silently clamps out-of-range inputs.
    """
    if (
        profile.status != CalibrationStatus.CALIBRATED
        or profile.min_pulse_us is None
        or profile.max_pulse_us is None
    ):
        raise ActuatorConfigError(f"Servo {profile.motor_id} ({profile.joint_name}) is not calibrated.")
    if not math.isfinite(angle_rad):
        raise ActuatorLimitError(f"Angle for {profile.motor_id} must be finite, got {angle_rad}.")
    if angle_rad < profile.min_rad or angle_rad > profile.max_rad:
        raise ActuatorLimitError(
            f"Angle {angle_rad:.4f} rad for {profile.motor_id} outside "
            f"[{profile.min_rad:.4f}, {profile.max_rad:.4f}] rad."
        )
    ratio = (angle_rad - profile.min_rad) / (profile.max_rad - profile.min_rad)
    if profile.direction == -1:
        ratio = 1.0 - ratio
    pulse = profile.min_pulse_us + ratio * (profile.max_pulse_us - profile.min_pulse_us)
    pulse_int = int(round(pulse))
    if pulse_int < profile.min_pulse_us or pulse_int > profile.max_pulse_us:
        raise ActuatorLimitError(
            f"Computed pulse {pulse_int} us outside [{profile.min_pulse_us}, {profile.max_pulse_us}] us."
        )
    return pulse_int


def pulse_us_to_angle(pulse_us: int, profile: ServoProfile) -> float:
    """Inverse mapping from calibrated pulse width (us) back to radians."""
    if (
        profile.status != CalibrationStatus.CALIBRATED
        or profile.min_pulse_us is None
        or profile.max_pulse_us is None
    ):
        raise ActuatorConfigError(f"Servo {profile.motor_id} ({profile.joint_name}) is not calibrated.")
    if pulse_us < profile.min_pulse_us or pulse_us > profile.max_pulse_us:
        raise ActuatorLimitError(
            f"Pulse {pulse_us} us outside [{profile.min_pulse_us}, {profile.max_pulse_us}] us."
        )
    ratio = (pulse_us - profile.min_pulse_us) / (profile.max_pulse_us - profile.min_pulse_us)
    if profile.direction == -1:
        ratio = 1.0 - ratio
    return profile.min_rad + ratio * (profile.max_rad - profile.min_rad)
