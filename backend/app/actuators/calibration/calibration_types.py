"""Typed servo calibration models for M1..M4 (Part 12)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

SERVO_CALIBRATION_VERSION = "1.0"


class CalibrationStatus(str, Enum):
    UNCALIBRATED = "uncalibrated"
    CALIBRATION_READY = "calibration_ready"
    CALIBRATED = "calibrated"


@dataclass(frozen=True)
class ServoProfile:
    """Calibration profile for one independent servo motor."""

    motor_id: str
    joint_name: str
    servo_model: str = "unconfigured"
    min_rad: float = -1.5708
    max_rad: float = 1.5708
    neutral_rad: float = 0.0
    direction: int = 1  # +1 normal, -1 inverted
    min_pulse_us: int | None = None
    max_pulse_us: int | None = None
    neutral_pulse_us: int | None = None
    max_velocity_rad_s: float = 1.0
    max_acceleration_rad_s2: float = 2.0
    status: CalibrationStatus = CalibrationStatus.UNCALIBRATED
    version: str = SERVO_CALIBRATION_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "motor_id": self.motor_id,
            "joint_name": self.joint_name,
            "servo_model": self.servo_model,
            "min_rad": self.min_rad,
            "max_rad": self.max_rad,
            "neutral_rad": self.neutral_rad,
            "direction": self.direction,
            "min_pulse_us": self.min_pulse_us,
            "max_pulse_us": self.max_pulse_us,
            "neutral_pulse_us": self.neutral_pulse_us,
            "max_velocity_rad_s": self.max_velocity_rad_s,
            "max_acceleration_rad_s2": self.max_acceleration_rad_s2,
            "status": self.status.value,
            "version": self.version,
        }


@dataclass(frozen=True)
class ServoCalibrationBundle:
    """Complete 4-servo calibration bundle (M1 Base, M2 Shoulder, M3 Elbow, M4 Gripper)."""

    profiles: tuple[ServoProfile, ServoProfile, ServoProfile, ServoProfile]
    version: str = SERVO_CALIBRATION_VERSION
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    verification_notes: str = "Software-default uncalibrated profile; physical calibration pending."

    @property
    def all_calibrated(self) -> bool:
        return all(p.status == CalibrationStatus.CALIBRATED for p in self.profiles)

    def by_motor_id(self, motor_id: str) -> ServoProfile | None:
        for p in self.profiles:
            if p.motor_id == motor_id:
                return p
        return None

    def by_joint_name(self, joint_name: str) -> ServoProfile | None:
        for p in self.profiles:
            if p.joint_name == joint_name:
                return p
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "timestamp": self.timestamp,
            "all_calibrated": self.all_calibrated,
            "verification_notes": self.verification_notes,
            "profiles": [p.to_dict() for p in self.profiles],
        }
