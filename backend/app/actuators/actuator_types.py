"""Typed actuator configuration, state, and diagnostics models (Part 11)."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ActuatorSafetyState(str, Enum):
    DISABLED = "disabled"
    ENABLED = "enabled"
    ESTOPPED = "estopped"
    FAULTED = "faulted"


@dataclass(frozen=True)
class SingleActuatorSpec:
    """Configuration for one independent servo actuator (M1..M4)."""

    motor_id: str
    joint_name: str
    function: str
    min_rad: float
    max_rad: float
    max_velocity_rad_s: float
    max_acceleration_rad_s2: float
    calibrated: bool = False
    min_pulse_us: int | None = None
    max_pulse_us: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "motor_id": self.motor_id,
            "joint_name": self.joint_name,
            "function": self.function,
            "min_rad": self.min_rad,
            "max_rad": self.max_rad,
            "max_velocity_rad_s": self.max_velocity_rad_s,
            "max_acceleration_rad_s2": self.max_acceleration_rad_s2,
            "calibrated": self.calibrated,
            "min_pulse_us": self.min_pulse_us,
            "max_pulse_us": self.max_pulse_us,
        }


@dataclass
class ActuatorDiagnostics:
    """Event-driven actuator control diagnostics."""

    command_count: int = 0
    accepted_commands: int = 0
    rejected_commands: int = 0
    communication_timeouts: int = 0
    safety_faults: int = 0
    last_acknowledged_targets_rad: list[float] | None = None
    last_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "command_count": self.command_count,
            "accepted_commands": self.accepted_commands,
            "rejected_commands": self.rejected_commands,
            "communication_timeouts": self.communication_timeouts,
            "safety_faults": self.safety_faults,
            "last_acknowledged_targets_rad": self.last_acknowledged_targets_rad,
            "last_error": self.last_error,
        }


@dataclass(frozen=True)
class TrajectoryExecutionSummary:
    """Result of executing a Part 5 trajectory through Part 10 protocol."""

    total_waypoints: int
    sent_waypoints: int
    accepted_waypoints: int
    aborted: bool
    reason: str
    results: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_waypoints": self.total_waypoints,
            "sent_waypoints": self.sent_waypoints,
            "accepted_waypoints": self.accepted_waypoints,
            "aborted": self.aborted,
            "reason": self.reason,
        }
