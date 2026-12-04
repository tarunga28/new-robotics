"""Deterministic pick-and-place state machine with validated transitions."""

from app.pick_place.task_errors import InvalidStateTransitionError
from app.pick_place.task_types import PickPlaceState

TERMINAL_STATES = {
    PickPlaceState.COMPLETED,
    PickPlaceState.FAILED,
    PickPlaceState.CANCELLED,
    PickPlaceState.EMERGENCY_STOPPED,
}

ALLOWED_TRANSITIONS: dict[PickPlaceState, set[PickPlaceState]] = {
    PickPlaceState.IDLE: {PickPlaceState.INITIALIZING},
    PickPlaceState.INITIALIZING: {PickPlaceState.CAPTURING_IMAGE, PickPlaceState.SELECTING_OBJECT},
    PickPlaceState.CAPTURING_IMAGE: {PickPlaceState.DETECTING_OBJECTS},
    PickPlaceState.DETECTING_OBJECTS: {PickPlaceState.SELECTING_OBJECT},
    PickPlaceState.SELECTING_OBJECT: {PickPlaceState.CALCULATING_POSITION},
    PickPlaceState.CALCULATING_POSITION: {PickPlaceState.VALIDATING_TARGET},
    PickPlaceState.VALIDATING_TARGET: {PickPlaceState.PLANNING_GRASP},
    PickPlaceState.PLANNING_GRASP: {PickPlaceState.CALCULATING_IK},
    PickPlaceState.CALCULATING_IK: {PickPlaceState.GENERATING_TRAJECTORY},
    PickPlaceState.GENERATING_TRAJECTORY: {PickPlaceState.VALIDATING_TRAJECTORY},
    PickPlaceState.VALIDATING_TRAJECTORY: {PickPlaceState.MOVING_TO_APPROACH, PickPlaceState.COMPLETED},
    PickPlaceState.MOVING_TO_APPROACH: {PickPlaceState.DESCENDING_TO_OBJECT},
    PickPlaceState.DESCENDING_TO_OBJECT: {PickPlaceState.GRIPPER_CLOSING},
    PickPlaceState.GRIPPER_CLOSING: {PickPlaceState.OBJECT_LIFTING},
    PickPlaceState.OBJECT_LIFTING: {PickPlaceState.MOVING_TO_DESTINATION},
    PickPlaceState.MOVING_TO_DESTINATION: {PickPlaceState.DESCENDING_TO_DESTINATION},
    PickPlaceState.DESCENDING_TO_DESTINATION: {PickPlaceState.GRIPPER_OPENING},
    PickPlaceState.GRIPPER_OPENING: {PickPlaceState.RETURNING_HOME},
    PickPlaceState.RETURNING_HOME: {PickPlaceState.VERIFYING_RESULT},
    PickPlaceState.VERIFYING_RESULT: {PickPlaceState.COMPLETED},
}


class PickPlaceStateMachine:
    """Enforces deterministic state transitions and records history."""

    def __init__(self) -> None:
        self._state = PickPlaceState.IDLE
        self._history: list[str] = [PickPlaceState.IDLE.value]

    @property
    def state(self) -> PickPlaceState:
        return self._state

    @property
    def history(self) -> list[str]:
        return list(self._history)

    def transition(self, target: PickPlaceState) -> PickPlaceState:
        if self._state in TERMINAL_STATES:
            raise InvalidStateTransitionError(
                f"Cannot transition out of terminal state {self._state.value} to {target.value}."
            )
        if target in (PickPlaceState.FAILED, PickPlaceState.CANCELLED, PickPlaceState.EMERGENCY_STOPPED):
            self._state = target
            self._history.append(target.value)
            return self._state
        allowed = ALLOWED_TRANSITIONS.get(self._state, set())
        if target not in allowed:
            raise InvalidStateTransitionError(
                f"Invalid transition {self._state.value} -> {target.value}."
            )
        self._state = target
        self._history.append(target.value)
        return self._state
