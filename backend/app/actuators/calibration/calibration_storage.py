"""Versioned JSON persistence with backup/restore and NaN/Inf rejection."""

import json
from pathlib import Path
import shutil

from app.actuators.actuator_errors import ActuatorConfigError
from app.actuators.calibration.calibration_types import (
    CalibrationStatus,
    SERVO_CALIBRATION_VERSION,
    ServoCalibrationBundle,
    ServoProfile,
)
from app.actuators.calibration.calibration_validator import validate_calibration_bundle


def save_servo_calibration(bundle: ServoCalibrationBundle, path: Path) -> Path:
    """Validate and save a calibration bundle, backing up any existing file."""
    check = validate_calibration_bundle(bundle)
    if not check["valid"]:
        raise ActuatorConfigError(f"Cannot save invalid calibration: {check['errors']}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        backup = path.with_suffix(path.suffix + ".bak")
        shutil.copy2(path, backup)
    path.write_text(json.dumps(bundle.to_dict(), indent=2, allow_nan=False), encoding="utf-8")
    return path


def load_servo_calibration(path: Path) -> ServoCalibrationBundle:
    """Load and validate a calibration bundle from JSON, rejecting corrupted/NaN files."""
    if not path.exists():
        raise ActuatorConfigError(f"Calibration file not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ActuatorConfigError(f"Corrupted calibration file: {exc}") from exc

    if raw.get("version") != SERVO_CALIBRATION_VERSION:
        raise ActuatorConfigError(f"Incompatible calibration version: {raw.get('version')}")

    raw_profiles = raw.get("profiles")
    if not isinstance(raw_profiles, list) or len(raw_profiles) != 4:
        raise ActuatorConfigError("Calibration file must contain exactly 4 servo profiles.")

    profiles = []
    for item in raw_profiles:
        try:
            profiles.append(
                ServoProfile(
                    motor_id=str(item["motor_id"]),
                    joint_name=str(item["joint_name"]),
                    servo_model=str(item.get("servo_model", "unconfigured")),
                    min_rad=float(item["min_rad"]),
                    max_rad=float(item["max_rad"]),
                    neutral_rad=float(item.get("neutral_rad", 0.0)),
                    direction=int(item.get("direction", 1)),
                    min_pulse_us=item.get("min_pulse_us"),
                    max_pulse_us=item.get("max_pulse_us"),
                    neutral_pulse_us=item.get("neutral_pulse_us"),
                    max_velocity_rad_s=float(item["max_velocity_rad_s"]),
                    max_acceleration_rad_s2=float(item["max_acceleration_rad_s2"]),
                    status=CalibrationStatus(item.get("status", "uncalibrated")),
                    version=str(item.get("version", SERVO_CALIBRATION_VERSION)),
                )
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ActuatorConfigError(f"Malformed servo profile entry: {exc}") from exc

    bundle = ServoCalibrationBundle(
        profiles=(profiles[0], profiles[1], profiles[2], profiles[3]),
        version=str(raw["version"]),
        timestamp=str(raw.get("timestamp", "")),
        verification_notes=str(raw.get("verification_notes", "")),
    )
    check = validate_calibration_bundle(bundle)
    if not check["valid"]:
        raise ActuatorConfigError(f"Loaded calibration failed validation: {check['errors']}")
    return bundle


def restore_servo_calibration_backup(path: Path) -> ServoCalibrationBundle:
    """Restore the most recent .bak backup for a calibration file."""
    backup = path.with_suffix(path.suffix + ".bak")
    if not backup.exists():
        raise ActuatorConfigError(f"No calibration backup found at {backup}")
    bundle = load_servo_calibration(backup)
    shutil.copy2(backup, path)
    return bundle
