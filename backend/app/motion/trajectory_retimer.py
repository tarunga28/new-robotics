"""Time-scaling and retiming for VISION-X trajectories."""

from __future__ import annotations

import math

from app.motion.motion_errors import (
    ConstraintViolationError,
    InvalidDurationError,
    InvalidSpeedScaleError,
    InvalidTrajectoryError,
)
from app.motion.motion_types import Trajectory, TrajectoryPoint
from app.motion.trajectory_validator import TrajectoryValidator
from app.robot.robot_model import RobotModel


def retime_trajectory(
    trajectory: Trajectory,
    model: RobotModel,
    *,
    new_duration: float | None = None,
    speed_scale: float | None = None,
    validate: bool = True,
) -> Trajectory:
    """Retime a trajectory while preserving its geometric joint-space path.

    For time scale alpha = T_new / T_old:
      t' = alpha * t
      v'(t') = v(t) / alpha
      a'(t') = a(t) / alpha^2
      j'(t') = j(t) / alpha^3
    """
    if not trajectory.points or trajectory.duration <= 0.0:
        raise InvalidTrajectoryError("Cannot retime an empty or zero-duration trajectory.")

    if new_duration is None and speed_scale is None:
        raise InvalidDurationError("Specify either new_duration or speed_scale to retime.")

    if new_duration is not None:
        if not math.isfinite(new_duration) or new_duration <= 0.0:
            raise InvalidDurationError(f"new_duration must be finite and > 0, got {new_duration}.")
        target_duration = float(new_duration)
        new_speed_scale = trajectory.speed_scale * (trajectory.duration / target_duration)
    else:
        assert speed_scale is not None
        if not math.isfinite(speed_scale) or speed_scale <= 0.0 or speed_scale > 1.0:
            raise InvalidSpeedScaleError(f"speed_scale must be in (0, 1], got {speed_scale}.")
        target_duration = trajectory.duration / float(speed_scale)
        new_speed_scale = float(speed_scale)

    alpha = target_duration / trajectory.duration
    alpha2 = alpha * alpha
    alpha3 = alpha2 * alpha

    retimed_points: list[TrajectoryPoint] = []
    for pt in trajectory.points:
        jerks = (
            {k: v / alpha3 for k, v in pt.jerks.items()} if pt.jerks is not None else None
        )
        retimed_points.append(
            TrajectoryPoint(
                time=pt.time * alpha,
                positions=dict(pt.positions),
                velocities={k: v / alpha for k, v in pt.velocities.items()},
                accelerations={k: v / alpha2 for k, v in pt.accelerations.items()},
                jerks=jerks,
            )
        )

    retimed = Trajectory(
        trajectory_id=f"{trajectory.trajectory_id}-retimed",
        duration=target_duration,
        joint_names=trajectory.joint_names,
        start_positions=dict(trajectory.start_positions),
        target_positions=dict(trajectory.target_positions),
        points=tuple(retimed_points),
        profile=trajectory.profile,
        speed_scale=new_speed_scale,
        status="retimed",
    )

    if validate:
        result = TrajectoryValidator(model).validate(retimed)
        if not result.valid:
            raise ConstraintViolationError("; ".join(result.errors))
        return Trajectory(
            trajectory_id=retimed.trajectory_id,
            duration=retimed.duration,
            joint_names=retimed.joint_names,
            start_positions=retimed.start_positions,
            target_positions=retimed.target_positions,
            points=retimed.points,
            profile=retimed.profile,
            speed_scale=retimed.speed_scale,
            status="validated",
        )

    return retimed
