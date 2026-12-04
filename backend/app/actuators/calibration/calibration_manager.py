"""Thread-safe manager for VISION-X four-servo calibration profiles (Part 12)."""

from pathlib import Path
import threading
from typing import Any

from app.actuators.actuator_config import ActuatorSystemConfig
from app.actuators.actuator_errors import ActuatorConfigError
from app.actuators.calibration.calibration_storage import (
    load_servo_calibration,
    restore_servo_calibration_backup,
    save_servo_calibration,
)
from app.actuators.calibration.calibration_types import (
    CalibrationStatus,
    ServoCalibrationBundle,
    ServoProfile,
)
from app.actuators.calibration.calibration_validator import validate_calibration_bundle


def _default_uncalibrated_bundle() -> ServoCalibrationBundle:
    cfg = ActuatorSystemConfig.default_from_urdf(calibrated=False)
    profiles = tuple(
        ServoProfile(
            motor_id=a.motor_id,
            joint_name=a.joint_name,
            min_rad=a.min_rad,
            max_rad=a.max_rad,
            neutral_rad=0.0 if a.min_rad <= 0.0 <= a.max_rad else (a.min_rad + a.max_rad) / 2.0,
            max_velocity_rad_s=a.max_velocity_rad_s,
            max_acceleration_rad_s2=a.max_acceleration_rad_s2,
            status=CalibrationStatus.UNCALIBRATED,
        )
        for a in cfg.actuators
    )
    return ServoCalibrationBundle(profiles=profiles)  # type: ignore[arg-type]


class ServoCalibrationManager:
    """Manages M1..M4 servo calibration profiles, validation, and storage."""

    def __init__(self, storage_path: Path | None = None) -> None:
        self._lock = threading.RLock()
        self._bundle = _default_uncalibrated_bundle()
        self._storage_path = storage_path or Path("data/servo_calibration.json")

    @property
    def bundle(self) -> ServoCalibrationBundle:
        with self._lock:
            return self._bundle

    def validate(self, bundle: ServoCalibrationBundle | None = None) -> dict[str, Any]:
        with self._lock:
            return validate_calibration_bundle(bundle or self._bundle)

    def apply_and_save(self, bundle: ServoCalibrationBundle, path: Path | None = None) -> dict[str, Any]:
        with self._lock:
            check = validate_calibration_bundle(bundle)
            if not check["valid"]:
                raise ActuatorConfigError(f"Invalid calibration bundle: {check['errors']}")
            target = path or self._storage_path
            save_servo_calibration(bundle, target)
            self._bundle = bundle
            return self._bundle.to_dict()

    def restore(self, path: Path | None = None) -> dict[str, Any]:
        with self._lock:
            target = path or self._storage_path
            if target.with_suffix(target.suffix + ".bak").exists():
                self._bundle = restore_servo_calibration_backup(target)
            else:
                self._bundle = load_servo_calibration(target)
            return self._bundle.to_dict()


shared_servo_calibration_manager = ServoCalibrationManager()
