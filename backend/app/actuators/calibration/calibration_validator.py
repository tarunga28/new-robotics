"""Strict validation for individual servo profiles and 4-actuator bundles."""

import math

from app.actuators.calibration.calibration_types import (
    CalibrationStatus,
    SERVO_CALIBRATION_VERSION,
    ServoCalibrationBundle,
    ServoProfile,
)

EXPECTED_MOTOR_IDS = ("M1", "M2", "M3", "M4")


def validate_servo_profile(profile: ServoProfile) -> list[str]:
    """Return a list of validation errors (empty if valid)."""
    errors: list[str] = []
    if profile.version != SERVO_CALIBRATION_VERSION:
        errors.append(f"{profile.motor_id}: unsupported version '{profile.version}'.")
    if profile.direction not in (-1, 1):
        errors.append(f"{profile.motor_id}: direction must be +1 or -1, got {profile.direction}.")
    for label, val in (
        ("min_rad", profile.min_rad),
        ("max_rad", profile.max_rad),
        ("neutral_rad", profile.neutral_rad),
        ("max_velocity_rad_s", profile.max_velocity_rad_s),
        ("max_acceleration_rad_s2", profile.max_acceleration_rad_s2),
    ):
        if not math.isfinite(val):
            errors.append(f"{profile.motor_id}: {label} must be finite.")
    if profile.min_rad >= profile.max_rad:
        errors.append(f"{profile.motor_id}: min_rad must be < max_rad.")
    if not (profile.min_rad <= profile.neutral_rad <= profile.max_rad):
        errors.append(f"{profile.motor_id}: neutral_rad must be within [min_rad, max_rad].")
    if profile.max_velocity_rad_s <= 0.0:
        errors.append(f"{profile.motor_id}: max_velocity_rad_s must be > 0.")
    if profile.max_acceleration_rad_s2 <= 0.0:
        errors.append(f"{profile.motor_id}: max_acceleration_rad_s2 must be > 0.")

    if profile.status == CalibrationStatus.CALIBRATED:
        if profile.min_pulse_us is None or profile.max_pulse_us is None:
            errors.append(f"{profile.motor_id}: calibrated profile requires min_pulse_us and max_pulse_us.")
        else:
            if profile.min_pulse_us < 400 or profile.max_pulse_us > 2600:
                errors.append(f"{profile.motor_id}: pulse widths outside safe [400, 2600] us envelope.")
            if profile.min_pulse_us >= profile.max_pulse_us:
                errors.append(f"{profile.motor_id}: min_pulse_us must be < max_pulse_us.")
            if profile.neutral_pulse_us is not None and not (
                profile.min_pulse_us <= profile.neutral_pulse_us <= profile.max_pulse_us
            ):
                errors.append(f"{profile.motor_id}: neutral_pulse_us outside [min_pulse_us, max_pulse_us].")
    return errors


def validate_calibration_bundle(bundle: ServoCalibrationBundle) -> dict[str, object]:
    """Validate a 4-servo calibration bundle."""
    errors: list[str] = []
    if bundle.version != SERVO_CALIBRATION_VERSION:
        errors.append(f"Unsupported bundle version '{bundle.version}'.")
    if len(bundle.profiles) != 4:
        errors.append(f"Expected exactly 4 servo profiles (M1..M4), got {len(bundle.profiles)}.")
    else:
        ids = tuple(p.motor_id for p in bundle.profiles)
        if ids != EXPECTED_MOTOR_IDS:
            errors.append(f"Motor IDs must be {EXPECTED_MOTOR_IDS}, got {ids}.")
        for p in bundle.profiles:
            errors.extend(validate_servo_profile(p))
    return {"valid": len(errors) == 0, "all_calibrated": bundle.all_calibrated, "errors": errors}
