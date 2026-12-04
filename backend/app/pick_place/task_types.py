"""Typed state, plan, destination, and task record models (Part 13)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class PickPlaceState(str, Enum):
    IDLE = "IDLE"
    INITIALIZING = "INITIALIZING"
    CAPTURING_IMAGE = "CAPTURING_IMAGE"
    DETECTING_OBJECTS = "DETECTING_OBJECTS"
    SELECTING_OBJECT = "SELECTING_OBJECT"
    CALCULATING_POSITION = "CALCULATING_POSITION"
    VALIDATING_TARGET = "VALIDATING_TARGET"
    PLANNING_GRASP = "PLANNING_GRASP"
    CALCULATING_IK = "CALCULATING_IK"
    GENERATING_TRAJECTORY = "GENERATING_TRAJECTORY"
    VALIDATING_TRAJECTORY = "VALIDATING_TRAJECTORY"
    MOVING_TO_APPROACH = "MOVING_TO_APPROACH"
    DESCENDING_TO_OBJECT = "DESCENDING_TO_OBJECT"
    GRIPPER_CLOSING = "GRIPPER_CLOSING"
    OBJECT_LIFTING = "OBJECT_LIFTING"
    MOVING_TO_DESTINATION = "MOVING_TO_DESTINATION"
    DESCENDING_TO_DESTINATION = "DESCENDING_TO_DESTINATION"
    GRIPPER_OPENING = "GRIPPER_OPENING"
    RETURNING_HOME = "RETURNING_HOME"
    VERIFYING_RESULT = "VERIFYING_RESULT"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    EMERGENCY_STOPPED = "EMERGENCY_STOPPED"


@dataclass(frozen=True)
class DestinationSpec:
    destination_id: str
    position_m: tuple[float, float, float]
    workspace_frame: str = "robot_base"
    colour_filter: str | None = None
    shape_filter: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "destination_id": self.destination_id,
            "position_m": list(self.position_m),
            "workspace_frame": self.workspace_frame,
            "colour_filter": self.colour_filter,
            "shape_filter": self.shape_filter,
        }


@dataclass(frozen=True)
class GraspWaypoints:
    approach_m: tuple[float, float, float]
    grasp_m: tuple[float, float, float]
    lift_m: tuple[float, float, float]
    dest_approach_m: tuple[float, float, float]
    place_m: tuple[float, float, float]
    retreat_m: tuple[float, float, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "approach_m": list(self.approach_m),
            "grasp_m": list(self.grasp_m),
            "lift_m": list(self.lift_m),
            "dest_approach_m": list(self.dest_approach_m),
            "place_m": list(self.place_m),
            "retreat_m": list(self.retreat_m),
        }


@dataclass
class TaskRecord:
    task_id: str
    state: PickPlaceState
    execution_mode: str  # "simulation" only by default
    object_id: str | None = None
    destination_id: str | None = None
    waypoints: GraspWaypoints | None = None
    segment_count: int = 0
    simulated_grasp_verified: bool = False
    physical_grasp_verified: bool = False
    error: str | None = None
    metrics_ms: dict[str, float] = field(default_factory=dict)
    transitions: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "state": self.state.value,
            "execution_mode": self.execution_mode,
            "object_id": self.object_id,
            "destination_id": self.destination_id,
            "waypoints": self.waypoints.to_dict() if self.waypoints else None,
            "segment_count": self.segment_count,
            "simulated_grasp_verified": self.simulated_grasp_verified,
            "physical_grasp_verified": self.physical_grasp_verified,
            "error": self.error,
            "metrics_ms": self.metrics_ms,
            "transition_count": len(self.transitions),
            "created_at": self.created_at,
        }
