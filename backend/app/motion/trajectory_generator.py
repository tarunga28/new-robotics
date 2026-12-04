"""Synchronized joint-space trajectory generator for VISION-X."""

from __future__ import annotations

import math
import uuid
from collections.abc import Mapping

import numpy as np

from app.kinematics.joint_transform import resolve_joint_positions
from app.kinematics.kinematics_errors import KinematicsError
from app.motion.motion_config import MotionConfig, motion_config
from app.motion.motion_errors import (
    ConstraintViolationError,
    InvalidDurationError,
    InvalidProfileError,
    InvalidSpeedScaleError,
    InvalidTrajectoryError,
)
from app.motion.motion_types import Trajectory, TrajectoryPoint
from app.motion.polynomial import CubicPolynomial, QuinticPolynomial
from app.motion.trajectory_validator import TrajectoryValidator
from app.motion.velocity_profile import SCurveProfile, TrapezoidalProfile
from app.robot.robot_model import RobotModel

ALL_PROFILES: frozenset[str] = frozenset({"cubic", "quintic", "trapezoidal", "scurve"})


class TrajectoryGenerator:
    """Generates synchronized, constraint-checked joint-space trajectories."""

    def __init__(self, model: RobotModel, config: MotionConfig = motion_config) -> None:
        self._model = model
        self._config = config

    def _joint_velocity_limit(self, joint_name: str, speed_scale: float) -> float:
        joint = self._model.get_joint(joint_name)
        base_v = (
            joint.limits.velocity
            if (joint is not None and joint.limits is not None and joint.limits.velocity is not None)
            else self._config.default_max_velocity
        )
        return base_v * speed_scale

    def _joint_acceleration_limit(self, speed_scale: float) -> float:
        return self._config.default_max_acceleration * speed_scale

    def _joint_jerk_limit(self, speed_scale: float) -> float:
        return self._config.default_max_jerk * speed_scale

    def _validate_joint_map(
        self,
        positions: Mapping[str, float],
        *,
        allow_subset: bool = True,
    ) -> dict[str, float]:
        if not positions:
            raise InvalidTrajectoryError("Joint positions mapping cannot be empty.")
        try:
            if allow_subset:
                # Validate only supplied joints + propagate mimic joints if their master is present
                validated: dict[str, float] = {}
                for jname, val in positions.items():
                    joint = self._model.get_joint(jname)
                    if joint is None:
                        raise InvalidTrajectoryError(f"Unknown URDF joint '{jname}'.")
                    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)):
                        raise InvalidTrajectoryError(
                            f"Joint '{jname}' position must be finite, got {val!r}."
                        )
                    fval = float(val)
                    if joint.limits is not None:
                        if joint.limits.lower is not None and fval < joint.limits.lower - 1e-9:
                            raise ConstraintViolationError(
                                f"Joint '{jname}' value {fval} is below lower limit {joint.limits.lower}."
                            )
                        if joint.limits.upper is not None and fval > joint.limits.upper + 1e-9:
                            raise ConstraintViolationError(
                                f"Joint '{jname}' value {fval} exceeds upper limit {joint.limits.upper}."
                            )
                    validated[jname] = fval
                return validated
            return resolve_joint_positions(self._model, positions, check_limits=True)
        except KinematicsError as exc:
            raise InvalidTrajectoryError(str(exc)) from exc

    def _propagate_mimic_joints(self, state: dict[str, float]) -> dict[str, float]:
        out = dict(state)
        for mimic_joint in self._model.mimic_joints:
            assert mimic_joint.mimic is not None
            master = mimic_joint.mimic.joint
            if master in out and mimic_joint.name not in out:
                out[mimic_joint.name] = (
                    mimic_joint.mimic.multiplier * out[master] + mimic_joint.mimic.offset
                )
        return out

    def _compute_minimum_duration(
        self,
        start: dict[str, float],
        target: dict[str, float],
        profile: str,
        speed_scale: float,
    ) -> float:
        min_t = 0.0
        for jname in start:
            dist = abs(target[jname] - start[jname])
            if dist <= 1e-12:
                continue
            v_max = self._joint_velocity_limit(jname, speed_scale)
            a_max = self._joint_acceleration_limit(speed_scale)
            j_max = self._joint_jerk_limit(speed_scale)

            if profile == "cubic":
                t_v = (1.5 * dist) / v_max
                t_a = math.sqrt((6.0 * dist) / a_max)
                t_req = max(t_v, t_a)
            elif profile == "quintic":
                t_v = (15.0 * dist) / (8.0 * v_max)
                t_a = math.sqrt((10.0 * math.sqrt(3.0) * dist) / (3.0 * a_max))
                t_req = max(t_v, t_a)
            elif profile == "trapezoidal":
                t_req = TrapezoidalProfile.minimum_duration(dist, v_max, a_max)
            else:  # scurve
                t_req = SCurveProfile.minimum_duration(dist, v_max, a_max, j_max)

            min_t = max(min_t, t_req)

        return max(min_t, 0.1)

    def plan(
        self,
        start_positions: Mapping[str, float],
        target_positions: Mapping[str, float],
        *,
        profile: str = "quintic",
        duration: float | None = None,
        speed_scale: float = 1.0,
        sample_rate_hz: float | None = None,
        trajectory_id: str | None = None,
    ) -> Trajectory:
        """Generate a synchronized trajectory between start_positions and target_positions."""
        if profile not in ALL_PROFILES:
            raise InvalidProfileError(
                f"Unsupported profile '{profile}'. Choose from: {', '.join(sorted(ALL_PROFILES))}."
            )
        if not math.isfinite(speed_scale) or speed_scale <= 0.0 or speed_scale > 1.0:
            raise InvalidSpeedScaleError(f"speed_scale must be in (0, 1], got {speed_scale}.")

        start = self._validate_joint_map(start_positions)
        target = self._validate_joint_map(target_positions)

        if set(start.keys()) != set(target.keys()):
            raise InvalidTrajectoryError(
                "start_positions and target_positions must contain the exact same joint names."
            )

        # Propagate mimic joints automatically for any included master joint
        start = self._propagate_mimic_joints(start)
        target = self._propagate_mimic_joints(target)
        joint_names = tuple(start.keys())

        min_duration = self._compute_minimum_duration(start, target, profile, speed_scale)
        if duration is not None:
            if not math.isfinite(duration) or duration <= 0.0:
                raise InvalidDurationError(f"Duration must be finite and > 0, got {duration}.")
            if duration < min_duration - 1e-6:
                raise ConstraintViolationError(
                    f"Requested duration {duration:.4f}s violates motion limits "
                    f"(minimum feasible duration: {min_duration:.4f}s)."
                )
            total_duration = float(duration)
        else:
            total_duration = min_duration

        # Build per-joint 1D trajectory evaluators synchronized to total_duration
        evaluators = {}
        for jname in joint_names:
            q0, qf = start[jname], target[jname]
            v_max = self._joint_velocity_limit(jname, speed_scale)
            a_max = self._joint_acceleration_limit(speed_scale)
            j_max = self._joint_jerk_limit(speed_scale)
            if profile == "cubic":
                evaluators[jname] = CubicPolynomial.from_boundary_conditions(
                    q0, qf, total_duration
                )
            elif profile == "quintic":
                evaluators[jname] = QuinticPolynomial.from_boundary_conditions(
                    q0, qf, total_duration
                )
            elif profile == "trapezoidal":
                evaluators[jname] = TrapezoidalProfile.plan(
                    q0, qf, v_max, a_max, duration=total_duration
                )
            else:
                evaluators[jname] = SCurveProfile.plan(
                    q0, qf, v_max, a_max, j_max, duration=total_duration
                )

        hz = sample_rate_hz if sample_rate_hz is not None else self._config.default_sample_rate_hz
        num_steps = max(2, int(math.ceil(total_duration * hz)) + 1)
        timestamps = np.linspace(0.0, total_duration, num_steps)

        points: list[TrajectoryPoint] = []
        for t in timestamps:
            tf = float(t)
            pos_map: dict[str, float] = {}
            vel_map: dict[str, float] = {}
            acc_map: dict[str, float] = {}
            jerk_map: dict[str, float] = {}
            for jname in joint_names:
                p, v, a, j = evaluators[jname].evaluate(tf)
                pos_map[jname] = p
                vel_map[jname] = v
                acc_map[jname] = a
                jerk_map[jname] = j
            points.append(
                TrajectoryPoint(
                    time=tf,
                    positions=pos_map,
                    velocities=vel_map,
                    accelerations=acc_map,
                    jerks=jerk_map,
                )
            )

        traj = Trajectory(
            trajectory_id=trajectory_id or f"traj-{uuid.uuid4().hex[:8]}",
            duration=total_duration,
            joint_names=joint_names,
            start_positions=start,
            target_positions=target,
            points=tuple(points),
            profile=profile,
            speed_scale=speed_scale,
            status="validated",
        )

        validator = TrajectoryValidator(
            self._model,
            self._config,
            max_jerk=self._joint_jerk_limit(speed_scale) if profile == "scurve" else None,
        )
        validation = validator.validate(traj)
        if not validation.valid:
            raise ConstraintViolationError("; ".join(validation.errors))

        return traj
