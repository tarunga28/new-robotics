"""Structured exception hierarchy for VISION-X automatic pick-and-place (Part 13)."""


class PickPlaceError(Exception):
    """Base exception for pick-and-place errors."""


class InvalidStateTransitionError(PickPlaceError):
    """Raised when a state machine transition is not allowed."""


class ObjectSelectionError(PickPlaceError):
    """Raised when no valid object can be selected."""


class DestinationError(PickPlaceError):
    """Raised when a target destination is missing or outside workspace limits."""


class GraspPlanningError(PickPlaceError):
    """Raised when grasp geometry, depth, or reachability cannot be established safely."""


class TaskValidationError(PickPlaceError):
    """Raised when a pick-and-place plan fails safety or trajectory validation."""


class TaskExecutionError(PickPlaceError):
    """Raised when execution fails or is blocked by safety/E-stop."""


class ConcurrentTaskError(PickPlaceError):
    """Raised when attempting to start a task while another task is active."""
