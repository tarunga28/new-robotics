"""Comprehensive validator for VISION-X joint-space trajectories."""

from __future__ import annotations

import math

from app.motion.motion_config import MotionConfig, motion_config
from app.motion.motion_types import Trajectory, TrajectoryValidationResult
from app.robot.robot_model import RobotModel


class TrajectoryValidator:
    """Validates trajectory structure, continuity, URDF joint limits, and kinematic constraints."""

    def __init__(
        self,
        model: RobotModel,
        config: MotionConfig = motion_config,
        *,
        max_velocity: float | None = None,
        max_acceleration: float | None = None,
        max_jerk: float | None = None,
    ) -> None:
        self._model = model
        self._config = config
        self._max_velocity = max_velocity
        self._max_acceleration = max_acceleration
        self._max_jerk = max_jerk

    def validate(self, trajectory: Trajectory) -> TrajectoryValidationResult:
        errors: list[str] = []
        warnings: list[str] = []

        if len(set(trajectory.joint_names)) != len(trajectory.joint_names):
            errors.append("Trajectory contains duplicate joint names.")

        if not trajectory.points:
            errors.append("Trajectory contains no points.")
            return TrajectoryValidationResult(
                valid=False,
                errors=tuple(errors),
                warnings=tuple(warnings),
                summary="Trajectory validation failed: no points.",
            )

        if not math.isfinite(trajectory.duration) or trajectory.duration <= 0.0:
            errors.append(f"Invalid trajectory duration: {trajectory.duration}.")

        # Check timestamps strictly increasing and finite
        prev_t: float | None = None
        for idx, pt in enumerate(trajectory.points):
            if not math.isfinite(pt.time):
                errors.append(f"Point {idx} has non-finite timestamp: {pt.time}.")
            elif prev_t is not None and pt.time <= prev_t:
                errors.append(
                    f"Timestamps must be strictly increasing (point {idx}: {pt.time} <= {prev_t})."
                )
            prev_t = pt.time

            # Check finite values & missing participating joints
            for jname in trajectory.joint_names:
                if jname not in pt.positions:
                    errors.append(f"Point {idx} is missing position for joint '{jname}'.")
                    continue
                pos = pt.positions[jname]
                vel = pt.velocities.get(jname, 0.0)
                acc = pt.accelerations.get(jname, 0.0)
                if not (math.isfinite(pos) and math.isfinite(vel) and math.isfinite(acc)):
                    errors.append(f"Point {idx} has non-finite state for joint '{jname}'.")
                    continue

                joint = self._model.get_joint(jname)
                if joint is None:
                    errors.append(f"Trajectory references unknown URDF joint '{jname}'.")
                    continue

                # Joint position limits from URDF
                if joint.limits is not None:
                    if joint.limits.lower is not None and pos < joint.limits.lower - 1e-6:
                        errors.append(
                            f"Joint '{jname}' at t={pt.time:.3f}s violates lower limit "
                            f"({pos:.4f} < {joint.limits.lower:.4f})."
                        )
                    if joint.limits.upper is not None and pos > joint.limits.upper + 1e-6:
                        errors.append(
                            f"Joint '{jname}' at t={pt.time:.3f}s violates upper limit "
                            f"({pos:.4f} > {joint.limits.upper:.4f})."
                        )

                # Velocity limit
                v_limit = self._max_velocity
                if v_limit is None:
                    v_limit = (
                        joint.limits.velocity
                        if (joint.limits is not None and joint.limits.velocity is not None)
                        else self._config.default_max_velocity
                    )
                if abs(vel) > v_limit + 1e-5:
                    errors.append(
                        f"Joint '{jname}' at t={pt.time:.3f}s exceeds velocity limit "
                        f"(|{vel:.4f}| > {v_limit:.4f})."
                    )

                # Acceleration limit
                a_limit = (
                    self._max_acceleration
                    if self._max_acceleration is not None
                    else self._config.default_max_acceleration
                )
                if abs(acc) > a_limit + 1e-4:
                    errors.append(
                        f"Joint '{jname}' at t={pt.time:.3f}s exceeds acceleration limit "
                        f"(|{acc:.4f}| > {a_limit:.4f})."
                    )

                # Jerk limit (when configured and jerks are present)
                if self._max_jerk is not None and pt.jerks is not None and jname in pt.jerks:
                    j_val = pt.jerks[jname]
                    if abs(j_val) > self._max_jerk + 1e-3:
                        errors.append(
                            f"Joint '{jname}' at t={pt.time:.3f}s exceeds jerk limit "
                            f"(|{j_val:.4f}| > {self._max_jerk:.4f})."
                        )

        # Boundary checks
        first = trajectory.points[0]
        last = trajectory.points[-1]
        if abs(first.time - 0.0) > 1e-9:
            errors.append(f"First point time must be 0.0, got {first.time}.")
        if abs(last.time - trajectory.duration) > 1e-6:
            errors.append(
                f"Final point time ({last.time}) does not match trajectory duration ({trajectory.duration})."
            )

        for jname, expected_start in trajectory.start_positions.items():
            if jname in first.positions and abs(first.positions[jname] - expected_start) > 1e-5:
                errors.append(
                    f"Initial position mismatch for '{jname}': "
                    f"got {first.positions[jname]}, expected {expected_start}."
                )
        for jname, expected_target in trajectory.target_positions.items():
            if jname in last.positions and abs(last.positions[jname] - expected_target) > 1e-5:
                errors.append(
                    f"Final position mismatch for '{jname}': "
                    f"got {last.positions[jname]}, expected {expected_target}."
                )

        valid = len(errors) == 0
        summary = (
            f"Trajectory '{trajectory.trajectory_id}' is valid "
            f"({len(trajectory.points)} points, {trajectory.duration:.3f}s, {trajectory.profile})."
            if valid
            else f"Trajectory '{trajectory.trajectory_id}' failed validation with {len(errors)} error(s)."
        )
        return TrajectoryValidationResult(
            valid=valid,
            errors=tuple(errors),
            warnings=tuple(warnings),
            summary=summary,
        )
