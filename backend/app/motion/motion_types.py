"""Typed data structures for VISION-X joint-space trajectories."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TrajectoryPoint:
    """Single timestamped joint-space state."""

    time: float
    positions: dict[str, float]
    velocities: dict[str, float]
    accelerations: dict[str, float]
    jerks: dict[str, float] | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "time": self.time,
            "positions": dict(self.positions),
            "velocities": dict(self.velocities),
            "accelerations": dict(self.accelerations),
        }
        if self.jerks is not None:
            data["jerks"] = dict(self.jerks)
        return data


@dataclass(frozen=True)
class TrajectoryValidationResult:
    """Validation report for a generated or supplied trajectory."""

    valid: bool
    errors: tuple[str, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)
    summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "summary": self.summary,
        }


@dataclass(frozen=True)
class Trajectory:
    """Complete synchronized joint-space trajectory."""

    trajectory_id: str
    duration: float
    joint_names: tuple[str, ...]
    start_positions: dict[str, float]
    target_positions: dict[str, float]
    points: tuple[TrajectoryPoint, ...]
    profile: str
    speed_scale: float
    status: str = "validated"

    def to_dict(self) -> dict[str, Any]:
        return {
            "trajectory_id": self.trajectory_id,
            "duration": self.duration,
            "joint_names": list(self.joint_names),
            "start_positions": dict(self.start_positions),
            "target_positions": dict(self.target_positions),
            "profile": self.profile,
            "speed_scale": self.speed_scale,
            "status": self.status,
            "points": [pt.to_dict() for pt in self.points],
        }
