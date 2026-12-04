"""Multi-waypoint trajectory blending with C^1/C^2 continuity."""

from __future__ import annotations

import math
import uuid
from collections.abc import Mapping, Sequence

import numpy as np

from app.motion.motion_config import MotionConfig, motion_config
from app.motion.motion_errors import (
    ConstraintViolationError,
    InvalidBlendError,
    InvalidSpeedScaleError,
    InvalidTrajectoryError,
)
from app.motion.motion_types import Trajectory, TrajectoryPoint
from app.motion.polynomial import QuinticPolynomial
from app.motion.trajectory_generator import TrajectoryGenerator
from app.motion.trajectory_validator import TrajectoryValidator
from app.robot.robot_model import RobotModel


def blend_waypoints(
    model: RobotModel,
    waypoints: Sequence[Mapping[str, float]],
    *,
    blend_radius: float = 0.2,
    speed_scale: float = 1.0,
    sample_rate_hz: float | None = None,
    config: MotionConfig = motion_config,
    trajectory_id: str | None = None,
) -> Trajectory:
    """Generate a continuous multi-waypoint trajectory with smooth quintic waypoint blends.

    `blend_radius` is a dimensionless blend ratio in [0.0, 0.45]:
      - 0.0 produces exact stop-at-waypoint quintic segments.
      - (0.0, 0.45] assigns non-zero smooth pass-through velocities at interior waypoints
        using Catmull-Rom-style tangent scaling so the arm flows smoothly without stopping,
        while preserving exact start/end rest conditions and C^1/C^2 continuity.
    """
    if len(waypoints) < 2:
        raise InvalidTrajectoryError("At least 2 waypoints (start and target) are required.")
    if not math.isfinite(blend_radius) or blend_radius < 0.0 or blend_radius > 0.45:
        raise InvalidBlendError(
            f"blend_radius must be in [0.0, 0.45], got {blend_radius}."
        )
    if not math.isfinite(speed_scale) or speed_scale <= 0.0 or speed_scale > 1.0:
        raise InvalidSpeedScaleError(f"speed_scale must be in (0, 1], got {speed_scale}.")

    generator = TrajectoryGenerator(model, config)
    validated_wps = [generator._propagate_mimic_joints(generator._validate_joint_map(wp)) for wp in waypoints]
    joint_names = tuple(validated_wps[0].keys())
    for idx, wp in enumerate(validated_wps[1:], start=1):
        if set(wp.keys()) != set(joint_names):
            raise InvalidTrajectoryError(f"Waypoint {idx} has mismatched joint names.")

    if len(validated_wps) == 2:
        return generator.plan(
            validated_wps[0],
            validated_wps[1],
            profile="quintic",
            speed_scale=speed_scale,
            sample_rate_hz=sample_rate_hz,
            trajectory_id=trajectory_id,
        )

    # Compute conservative segment durations
    seg_durations: list[float] = []
    for i in range(len(validated_wps) - 1):
        seg_t = generator._compute_minimum_duration(
            validated_wps[i], validated_wps[i + 1], "quintic", speed_scale
        )
        # Add modest margin when blending so interior non-zero velocities stay within limits
        seg_durations.append(seg_t * (1.0 + 0.5 * blend_radius))

    # Compute smooth interior waypoint velocities (0 at start and end)
    wp_velocities: list[dict[str, float]] = [{j: 0.0 for j in joint_names}]
    for i in range(1, len(validated_wps) - 1):
        v_map: dict[str, float] = {}
        for j in joint_names:
            dq_prev = validated_wps[i][j] - validated_wps[i - 1][j]
            dq_next = validated_wps[i + 1][j] - validated_wps[i][j]
            if blend_radius == 0.0 or dq_prev * dq_next <= 0.0:
                v_map[j] = 0.0
            else:
                v_avg = 0.5 * ((dq_prev / seg_durations[i - 1]) + (dq_next / seg_durations[i]))
                v_limit = generator._joint_velocity_limit(j, speed_scale) * 0.6
                v_scaled = v_avg * (blend_radius / 0.45)
                v_map[j] = max(-v_limit, min(v_limit, v_scaled))
        wp_velocities.append(v_map)
    wp_velocities.append({j: 0.0 for j in joint_names})

    hz = sample_rate_hz if sample_rate_hz is not None else config.default_sample_rate_hz
    all_points: list[TrajectoryPoint] = []
    t_offset = 0.0

    for seg_idx in range(len(validated_wps) - 1):
        T_seg = seg_durations[seg_idx]
        polys = {
            j: QuinticPolynomial.from_boundary_conditions(
                q0=validated_wps[seg_idx][j],
                qf=validated_wps[seg_idx + 1][j],
                duration=T_seg,
                v0=wp_velocities[seg_idx][j],
                vf=wp_velocities[seg_idx + 1][j],
                acc0=0.0,
                accf=0.0,
            )
            for j in joint_names
        }
        steps = max(2, int(math.ceil(T_seg * hz)) + 1)
        local_times = np.linspace(0.0, T_seg, steps)
        # Skip duplicate t=0 point on subsequent segments
        start_k = 0 if seg_idx == 0 else 1
        for k in range(start_k, len(local_times)):
            tl = float(local_times[k])
            pos_map: dict[str, float] = {}
            vel_map: dict[str, float] = {}
            acc_map: dict[str, float] = {}
            jerk_map: dict[str, float] = {}
            for j in joint_names:
                p, v, a, jk = polys[j].evaluate(tl)
                pos_map[j] = p
                vel_map[j] = v
                acc_map[j] = a
                jerk_map[j] = jk
            all_points.append(
                TrajectoryPoint(
                    time=t_offset + tl,
                    positions=pos_map,
                    velocities=vel_map,
                    accelerations=acc_map,
                    jerks=jerk_map,
                )
            )
        t_offset += T_seg

    traj = Trajectory(
        trajectory_id=trajectory_id or f"blend-{uuid.uuid4().hex[:8]}",
        duration=t_offset,
        joint_names=joint_names,
        start_positions=validated_wps[0],
        target_positions=validated_wps[-1],
        points=tuple(all_points),
        profile="blended_quintic" if blend_radius > 0.0 else "quintic",
        speed_scale=speed_scale,
        status="validated",
    )

    validation = TrajectoryValidator(model, config).validate(traj)
    if not validation.valid:
        raise ConstraintViolationError("; ".join(validation.errors))

    return traj
