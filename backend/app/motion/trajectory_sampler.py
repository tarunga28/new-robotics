"""Trajectory sampling at arbitrary timestamps."""

from __future__ import annotations

import bisect
import math

from app.motion.motion_errors import InvalidSampleTimeError, InvalidTrajectoryError
from app.motion.motion_types import Trajectory, TrajectoryPoint


def sample_trajectory(trajectory: Trajectory, timestamp: float) -> TrajectoryPoint:
    """Evaluate position, velocity, acceleration, and jerk at `timestamp` via linear interpolation."""
    if not trajectory.points:
        raise InvalidTrajectoryError("Cannot sample an empty trajectory.")
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)) or not math.isfinite(float(timestamp)):
        raise InvalidSampleTimeError(f"Sample time must be finite, got {timestamp!r}.")

    t = float(timestamp)
    if t < -1e-9 or t > trajectory.duration + 1e-9:
        raise InvalidSampleTimeError(
            f"Sample time {t} is outside trajectory bounds [0.0, {trajectory.duration}]."
        )
    t = max(0.0, min(trajectory.duration, t))

    times = [pt.time for pt in trajectory.points]
    idx = bisect.bisect_left(times, t)

    if idx == 0:
        return trajectory.points[0]
    if idx >= len(times):
        return trajectory.points[-1]
    if abs(times[idx] - t) <= 1e-12:
        return trajectory.points[idx]

    p0 = trajectory.points[idx - 1]
    p1 = trajectory.points[idx]
    dt = p1.time - p0.time
    alpha = 0.0 if dt <= 1e-12 else (t - p0.time) / dt

    def _lerp_map(m0: dict[str, float], m1: dict[str, float]) -> dict[str, float]:
        return {k: m0[k] + alpha * (m1[k] - m0[k]) for k in m0}

    jerks = None
    if p0.jerks is not None and p1.jerks is not None:
        jerks = _lerp_map(p0.jerks, p1.jerks)

    return TrajectoryPoint(
        time=t,
        positions=_lerp_map(p0.positions, p1.positions),
        velocities=_lerp_map(p0.velocities, p1.velocities),
        accelerations=_lerp_map(p0.accelerations, p1.accelerations),
        jerks=jerks,
    )
