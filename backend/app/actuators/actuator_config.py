"""Four-actuator configuration loader (M1 Base, M2 Shoulder, M3 Elbow, M4 Gripper)."""

from dataclasses import dataclass
import os

from app.actuators.actuator_types import SingleActuatorSpec
from app.robot import RobotConfig, load_urdf


@dataclass(frozen=True)
class ActuatorSystemConfig:
    """Configuration for the 4-servo VISION-X actuator subsystem."""

    actuators: tuple[SingleActuatorSpec, SingleActuatorSpec, SingleActuatorSpec, SingleActuatorSpec]
    allow_live_hardware: bool = False
    command_rate_hz: float = 50.0
    max_queue_size: int = 64

    @property
    def is_calibrated(self) -> bool:
        return all(a.calibrated for a in self.actuators)

    @classmethod
    def default_from_urdf(cls, *, calibrated: bool = False) -> "ActuatorSystemConfig":
        model = load_urdf(RobotConfig.from_env().urdf_path)
        joint_map = {j.name: j for j in model.actuated_joints}

        def _limits(name: str, default_lo: float, default_hi: float) -> tuple[float, float]:
            j = joint_map.get(name)
            if j and j.limits:
                return (j.limits.lower, j.limits.upper)
            return (default_lo, default_hi)

        specs = (
            SingleActuatorSpec("M1", "base_joint", "Base rotation", *_limits("base_joint", -1.5708, 1.5708), 1.0, 2.0, calibrated=calibrated),
            SingleActuatorSpec("M2", "shoulder_joint", "Arm lifting", *_limits("shoulder_joint", -1.5708, 1.5708), 1.0, 2.0, calibrated=calibrated),
            SingleActuatorSpec("M3", "elbow_joint", "Forearm movement", *_limits("elbow_joint", -1.5708, 1.5708), 1.0, 2.0, calibrated=calibrated),
            SingleActuatorSpec("M4", "gripper_joint", "Gripper opening/closing", *_limits("gripper_joint", 0.0, 0.8), 1.5, 3.0, calibrated=calibrated),
        )
        allow_live = os.getenv("VISION_X_ALLOW_LIVE_HARDWARE", "false").lower() == "true"
        return cls(actuators=specs, allow_live_hardware=allow_live)
