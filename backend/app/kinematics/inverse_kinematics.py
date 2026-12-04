"""Numerical Damped Least Squares (DLS) Inverse Kinematics solver for VISION-X.

Bridges target Cartesian positions to URDF-valid joint positions for trajectory planning,
preserving gripper state when not explicitly optimized.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import math

import numpy as np

from app.kinematics.forward_kinematics import ForwardKinematicsEngine
from app.kinematics.kinematics_errors import InvalidJointPositionError, InvalidLinkNameError


@dataclass(frozen=True)
class IKResult:
    """Result of a damped-least-squares inverse kinematics solve."""

    converged: bool
    joint_positions: dict[str, float]
    position_error: float
    iterations: int
    target_link: str


class InverseKinematicsSolver:
    """Position-level Damped Least Squares IK solver backed by ForwardKinematicsEngine."""

    def __init__(self, fk_engine: ForwardKinematicsEngine) -> None:
        self._fk = fk_engine

    def solve_position(
        self,
        target_xyz: tuple[float, float, float],
        *,
        initial_positions: Mapping[str, float] | None = None,
        target_link: str = "gripper_base_link",
        max_iterations: int = 200,
        tolerance: float = 1e-4,
        damping: float = 0.05,
        step_size: float = 0.8,
    ) -> IKResult:
        """Solve for arm joint angles (M1–M3) to reach target_xyz while preserving gripper M4."""
        if target_link not in self._fk.model.links:
            raise InvalidLinkNameError(
                f"Unknown target link '{target_link}'. Available links: {', '.join(self._fk.model.link_names)}."
            )
        if len(target_xyz) != 3 or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))
            for v in target_xyz
        ):
            raise InvalidJointPositionError(
                f"target_xyz must contain 3 finite numbers, got {target_xyz!r}."
            )
        target = np.array(target_xyz, dtype=np.float64)
        actuated = self._fk.model.actuated_joints
        # Optimize positioning joints (exclude gripper_joint so gripper state is preserved)
        opt_joints = [j for j in actuated if j.name != "gripper_joint"]
        state = {
            j.name: float(initial_positions.get(j.name, 0.0)) if initial_positions else 0.0
            for j in actuated
        }

        eps = 1e-5
        error_norm = float("inf")
        iterations = 0

        for it in range(1, max_iterations + 1):
            iterations = it
            pose = self._fk.calculate_link_transform(
                target_link, state, check_limits=False
            )
            current = np.array([pose.x, pose.y, pose.z], dtype=np.float64)
            err = target - current
            error_norm = float(np.linalg.norm(err))
            if error_norm <= tolerance:
                return IKResult(
                    converged=True,
                    joint_positions=state,
                    position_error=error_norm,
                    iterations=iterations,
                    target_link=target_link,
                )

            # Numerical 3xN position Jacobian
            J = np.zeros((3, len(opt_joints)), dtype=np.float64)
            for col, joint in enumerate(opt_joints):
                perturbed = dict(state)
                perturbed[joint.name] += eps
                p_pert = self._fk.calculate_link_transform(
                    target_link, perturbed, check_limits=False
                )
                J[:, col] = (np.array([p_pert.x, p_pert.y, p_pert.z]) - current) / eps

            # Adaptive damped least squares: dq = J^T (J J^T + lambda^2 I)^-1 err
            eff_damping = min(damping, max(1e-3, 0.5 * error_norm))
            JJt = J @ J.T + (eff_damping * eff_damping) * np.eye(3, dtype=np.float64)
            dq = J.T @ np.linalg.solve(JJt, err)

            for idx, joint in enumerate(opt_joints):
                updated = state[joint.name] + step_size * float(dq[idx])
                if joint.limits is not None:
                    if joint.limits.lower is not None:
                        updated = max(joint.limits.lower, updated)
                    if joint.limits.upper is not None:
                        updated = min(joint.limits.upper, updated)
                state[joint.name] = updated

        return IKResult(
            converged=error_norm <= tolerance,
            joint_positions=state,
            position_error=error_norm,
            iterations=iterations,
            target_link=target_link,
        )
