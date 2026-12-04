"""Configuration for the VISION-X MuJoCo simulation engine.

Simulation actuator gains and solver settings are provisional simulation-only
parameters and do not represent calibrated physical servo specifications.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class SimulationConfig:
    """Central MuJoCo simulation configuration."""

    mjcf_path: Path = _default_repo_root() / "robot" / "mujoco" / "vision_x.xml"
    expected_actuator_count: int = 4
    expected_actuated_joints: tuple[str, ...] = (
        "base_joint",
        "shoulder_joint",
        "elbow_joint",
        "gripper_joint",
    )
    end_effector_site: str = "end_effector_site"
    max_steps_per_request: int = 5000
    trajectory_settle_time: float = 0.25  # extra seconds after trajectory end for PD settling

    @classmethod
    def from_env(cls) -> "SimulationConfig":
        repo_root = _default_repo_root()
        env_path = os.getenv("ROBOT_MJCF_PATH")
        mjcf_path = Path(env_path).resolve() if env_path else repo_root / "robot" / "mujoco" / "vision_x.xml"
        return cls(mjcf_path=mjcf_path)


simulation_config = SimulationConfig.from_env()
