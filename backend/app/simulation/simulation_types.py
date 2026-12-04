"""Typed data structures for MuJoCo simulation state and trajectory execution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class JointState:
    """Simulated state of a single robot joint (radians, rad/s, rad/s^2)."""

    position: float
    velocity: float
    acceleration: float

    def to_dict(self) -> dict[str, float]:
        return {
            "position": self.position,
            "velocity": self.velocity,
            "acceleration": self.acceleration,
        }


@dataclass(frozen=True)
class EndEffectorState:
    """Simulated 6-DOF pose of the end-effector site.

    Position is in metres; orientation quaternion uses [x, y, z, w] (scalar-last) convention.
    """

    x: float
    y: float
    z: float
    qx: float
    qy: float
    qz: float
    qw: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "position": {"x": self.x, "y": self.y, "z": self.z},
            "orientation": {"x": self.qx, "y": self.qy, "z": self.qz, "w": self.qw},
            "quaternion_convention": "xyzw",
        }


@dataclass(frozen=True)
class CollisionEvent:
    """Active contact detected by MuJoCo."""

    geom1: str
    geom2: str
    distance: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "geom1": self.geom1,
            "geom2": self.geom2,
            "distance": self.distance,
        }


@dataclass(frozen=True)
class SimulationSnapshot:
    """Structured snapshot of the current MuJoCo simulation state."""

    simulation_status: str
    simulation_time: float
    joint_states: dict[str, JointState]
    actuator_controls: dict[str, float]
    end_effector: EndEffectorState
    collision_count: int
    collisions: tuple[CollisionEvent, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "simulation_status": self.simulation_status,
            "simulation_time": self.simulation_time,
            "joint_states": {k: v.to_dict() for k, v in self.joint_states.items()},
            "actuator_controls": dict(self.actuator_controls),
            "end_effector": self.end_effector.to_dict(),
            "collision_count": self.collision_count,
            "collisions": [c.to_dict() for c in self.collisions],
        }


@dataclass(frozen=True)
class TrajectoryExecutionResult:
    """Summary of executing a Part 5 trajectory inside MuJoCo."""

    completed: bool
    trajectory_id: str
    planned_duration: float
    simulated_duration: float
    steps_executed: int
    max_joint_tracking_error: float
    final_joint_positions: dict[str, float]
    final_end_effector: EndEffectorState
    fk_position_error: float | None = None
    collision_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "completed": self.completed,
            "trajectory_id": self.trajectory_id,
            "planned_duration": self.planned_duration,
            "simulated_duration": self.simulated_duration,
            "steps_executed": self.steps_executed,
            "max_joint_tracking_error": self.max_joint_tracking_error,
            "final_joint_positions": dict(self.final_joint_positions),
            "final_end_effector": self.final_end_effector.to_dict(),
            "fk_position_error": self.fk_position_error,
            "collision_count": self.collision_count,
        }
