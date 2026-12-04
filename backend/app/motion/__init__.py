"""VISION-X joint movement and advanced trajectory planning package."""

from app.motion.motion_config import MotionConfig, motion_config
from app.motion.motion_errors import (
    ConstraintViolationError,
    InvalidBlendError,
    InvalidDurationError,
    InvalidProfileError,
    InvalidSampleTimeError,
    InvalidSpeedScaleError,
    InvalidTrajectoryError,
    MotionError,
)
from app.motion.motion_types import Trajectory, TrajectoryPoint, TrajectoryValidationResult
from app.motion.polynomial import CubicPolynomial, QuinticPolynomial
from app.motion.trajectory import TrajectoryPlanner
from app.motion.trajectory_blender import blend_waypoints
from app.motion.trajectory_generator import ALL_PROFILES, TrajectoryGenerator
from app.motion.trajectory_retimer import retime_trajectory
from app.motion.trajectory_sampler import sample_trajectory
from app.motion.trajectory_validator import TrajectoryValidator
from app.motion.velocity_profile import SCurveProfile, TrapezoidalProfile

__all__ = [
    "ALL_PROFILES",
    "ConstraintViolationError",
    "CubicPolynomial",
    "InvalidBlendError",
    "InvalidDurationError",
    "InvalidProfileError",
    "InvalidSampleTimeError",
    "InvalidSpeedScaleError",
    "InvalidTrajectoryError",
    "MotionConfig",
    "MotionError",
    "QuinticPolynomial",
    "SCurveProfile",
    "Trajectory",
    "TrajectoryGenerator",
    "TrajectoryPlanner",
    "TrajectoryPoint",
    "TrajectoryValidationResult",
    "TrajectoryValidator",
    "TrapezoidalProfile",
    "blend_waypoints",
    "motion_config",
    "retime_trajectory",
    "sample_trajectory",
]
