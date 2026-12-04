"""Exception hierarchy for VISION-X joint movement and trajectory planning."""


class MotionError(Exception):
    """Base exception for all motion-planning errors."""


class InvalidTrajectoryError(MotionError):
    """Raised when a trajectory structure or waypoint sequence is invalid."""


class InvalidDurationError(MotionError):
    """Raised when a requested duration is non-positive, non-finite, or infeasible."""


class InvalidSpeedScaleError(MotionError):
    """Raised when speed_scale is outside (0, 1] or non-finite."""


class ConstraintViolationError(MotionError):
    """Raised when position, velocity, acceleration, or jerk limits are violated."""


class InvalidBlendError(MotionError):
    """Raised when a waypoint blending parameter is invalid or unsafe."""


class InvalidProfileError(MotionError):
    """Raised when an unsupported motion profile is requested."""


class InvalidSampleTimeError(MotionError):
    """Raised when a sample timestamp is outside [0, duration] or non-finite."""
