"""VISION-X four-actuator control package (Part 11)."""

from app.actuators.actuator_config import ActuatorSystemConfig
from app.actuators.actuator_errors import (
    ActuatorConfigError,
    ActuatorError,
    ActuatorLimitError,
    ActuatorSafetyError,
)
from app.actuators.actuator_manager import ActuatorManager, shared_actuator_manager
from app.actuators.actuator_types import (
    ActuatorDiagnostics,
    ActuatorSafetyState,
    SingleActuatorSpec,
    TrajectoryExecutionSummary,
)
from app.actuators.actuator_validation import validate_joint_targets
from app.actuators.movement_controller import execute_trajectory_over_protocol

__all__ = [
    "ActuatorConfigError",
    "ActuatorDiagnostics",
    "ActuatorError",
    "ActuatorLimitError",
    "ActuatorManager",
    "ActuatorSafetyError",
    "ActuatorSafetyState",
    "ActuatorSystemConfig",
    "SingleActuatorSpec",
    "TrajectoryExecutionSummary",
    "execute_trajectory_over_protocol",
    "shared_actuator_manager",
    "validate_joint_targets",
]
