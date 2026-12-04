"""Exception hierarchy for the VISION-X MuJoCo simulation engine."""


class SimulationError(Exception):
    """Base exception for all simulation errors."""


class ModelLoadError(SimulationError):
    """Raised when an MJCF model file is missing, invalid XML, or incompatible."""


class SimulationNotInitializedError(SimulationError):
    """Raised when an operation is requested before the simulation is initialized."""


class InvalidCommandError(SimulationError):
    """Raised when an actuator command is non-finite, unknown, or out of limits."""


class SimulationStateError(SimulationError):
    """Raised when the physics state becomes numerically unstable (NaN/Inf)."""


class TrajectoryExecutionError(SimulationError):
    """Raised when trajectory execution inside MuJoCo fails or is invalid."""
