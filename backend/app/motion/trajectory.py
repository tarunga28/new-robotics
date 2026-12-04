"""High-level Trajectory planner facade combining generation, blending, retiming, sampling, and validation."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from app.motion.motion_config import MotionConfig, motion_config
from app.motion.motion_types import Trajectory, TrajectoryPoint, TrajectoryValidationResult
from app.motion.trajectory_blender import blend_waypoints
from app.motion.trajectory_generator import TrajectoryGenerator
from app.motion.trajectory_retimer import retime_trajectory
from app.motion.trajectory_sampler import sample_trajectory
from app.motion.trajectory_validator import TrajectoryValidator
from app.robot.robot_model import RobotModel


class TrajectoryPlanner:
    """Unified motion-planning interface for VISION-X."""

    def __init__(self, model: RobotModel, config: MotionConfig = motion_config) -> None:
        self._model = model
        self._config = config
        self._generator = TrajectoryGenerator(model, config)
        self._validator = TrajectoryValidator(model, config)

    @property
    def model(self) -> RobotModel:
        return self._model

    @property
    def config(self) -> MotionConfig:
        return self._config

    def plan(
        self,
        start_positions: Mapping[str, float],
        target_positions: Mapping[str, float],
        *,
        profile: str = "quintic",
        duration: float | None = None,
        speed_scale: float = 1.0,
        sample_rate_hz: float | None = None,
    ) -> Trajectory:
        return self._generator.plan(
            start_positions,
            target_positions,
            profile=profile,
            duration=duration,
            speed_scale=speed_scale,
            sample_rate_hz=sample_rate_hz,
        )

    def blend(
        self,
        waypoints: Sequence[Mapping[str, float]],
        *,
        blend_radius: float = 0.2,
        speed_scale: float = 1.0,
        sample_rate_hz: float | None = None,
    ) -> Trajectory:
        return blend_waypoints(
            self._model,
            waypoints,
            blend_radius=blend_radius,
            speed_scale=speed_scale,
            sample_rate_hz=sample_rate_hz,
            config=self._config,
        )

    def retime(
        self,
        trajectory: Trajectory,
        *,
        new_duration: float | None = None,
        speed_scale: float | None = None,
        validate: bool = True,
    ) -> Trajectory:
        return retime_trajectory(
            trajectory,
            self._model,
            new_duration=new_duration,
            speed_scale=speed_scale,
            validate=validate,
        )

    def sample(self, trajectory: Trajectory, timestamp: float) -> TrajectoryPoint:
        return sample_trajectory(trajectory, timestamp)

    def validate(self, trajectory: Trajectory) -> TrajectoryValidationResult:
        return self._validator.validate(trajectory)
