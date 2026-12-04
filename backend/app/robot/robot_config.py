"""Robot configuration and fixed 4-actuator mapping for VISION-X."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ActuatorSpec:
    """Definition of one of the four independently controlled VISION-X actuators."""

    id: str
    name: str
    joint_name: str


DEFAULT_ACTUATORS: tuple[ActuatorSpec, ...] = (
    ActuatorSpec(id="M1", name="base", joint_name="base_joint"),
    ActuatorSpec(id="M2", name="shoulder", joint_name="shoulder_joint"),
    ActuatorSpec(id="M3", name="elbow", joint_name="elbow_joint"),
    ActuatorSpec(id="M4", name="gripper", joint_name="gripper_joint"),
)


def _default_repo_root() -> Path:
    """Resolve the repository root relative to backend/app/robot/robot_config.py."""
    return Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class RobotConfig:
    """Central robot configuration preserving the fixed 4-motor architecture."""

    name: str = "VISION-X"
    expected_actuator_count: int = 4
    actuators: tuple[ActuatorSpec, ...] = DEFAULT_ACTUATORS
    urdf_path: Path = _default_repo_root() / "robot" / "urdf" / "vision_x.urdf"
    config_yaml_path: Path = _default_repo_root() / "robot" / "config" / "robot.yaml"

    @property
    def actuator_ids(self) -> tuple[str, ...]:
        return tuple(spec.id for spec in self.actuators)

    @property
    def actuator_joint_names(self) -> tuple[str, ...]:
        return tuple(spec.joint_name for spec in self.actuators)

    def get_actuator_for_joint(self, joint_name: str) -> ActuatorSpec | None:
        for spec in self.actuators:
            if spec.joint_name == joint_name:
                return spec
        return None

    @classmethod
    def from_env(cls) -> "RobotConfig":
        """Build RobotConfig using optional ROBOT_URDF_PATH override."""
        repo_root = _default_repo_root()
        urdf_env = os.getenv("ROBOT_URDF_PATH")
        urdf_path = Path(urdf_env).resolve() if urdf_env else repo_root / "robot" / "urdf" / "vision_x.urdf"
        return cls(
            urdf_path=urdf_path,
            config_yaml_path=repo_root / "robot" / "config" / "robot.yaml",
        )


robot_config = RobotConfig.from_env()
