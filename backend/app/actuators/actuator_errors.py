"""Structured exceptions for VISION-X four-actuator control (Part 11)."""


class ActuatorError(Exception):
    """Base exception for actuator control errors."""


class ActuatorConfigError(ActuatorError):
    """Raised when actuator configuration or calibration is missing or invalid."""


class ActuatorSafetyError(ActuatorError):
    """Raised when a safety precondition, E-stop, or live-hardware lock blocks an action."""


class ActuatorLimitError(ActuatorError):
    """Raised when a commanded joint target violates configured limits."""
