"""Controlled MuJoCo stepping and Part 5 trajectory execution."""

from __future__ import annotations

import math

import mujoco

from app.kinematics.forward_kinematics import ForwardKinematicsEngine
from app.motion.motion_types import Trajectory
from app.motion.trajectory_sampler import sample_trajectory
from app.simulation.actuator_controller import ActuatorController
from app.simulation.collision_monitor import read_collisions
from app.simulation.mujoco_loader import LoadedMuJoCoModel
from app.simulation.simulation_config import SimulationConfig
from app.simulation.simulation_errors import TrajectoryExecutionError
from app.simulation.simulation_state import (
    check_numerical_stability,
    read_end_effector_state,
    read_joint_states,
)
from app.simulation.simulation_types import TrajectoryExecutionResult


def execute_trajectory_in_mujoco(
    loaded: LoadedMuJoCoModel,
    data: mujoco.MjData,
    controller: ActuatorController,
    trajectory: Trajectory,
    config: SimulationConfig,
    *,
    fk_engine: ForwardKinematicsEngine | None = None,
) -> TrajectoryExecutionResult:
    """Execute a validated Part 5 trajectory inside MuJoCo and measure tracking + FK accuracy."""
    if not trajectory.points or trajectory.duration <= 0.0:
        raise TrajectoryExecutionError("Cannot execute an empty or zero-duration trajectory.")

    actuated_set = set(loaded.actuator_indices_by_joint.keys())
    participating_actuated = [j for j in trajectory.joint_names if j in actuated_set]
    if not participating_actuated:
        raise TrajectoryExecutionError(
            "Trajectory does not reference any independently actuated MuJoCo joints."
        )

    dt = float(loaded.model.opt.timestep)
    total_time = trajectory.duration + config.trajectory_settle_time
    total_steps = int(math.ceil(total_time / dt))
    if total_steps > config.max_steps_per_request * 4:
        raise TrajectoryExecutionError(
            f"Trajectory requires {total_steps} steps, exceeding safe execution limit."
        )

    start_sim_time = float(data.time)
    max_tracking_error = 0.0
    steps_executed = 0

    for step_idx in range(total_steps):
        elapsed = step_idx * dt
        sample_t = min(elapsed, trajectory.duration)
        pt = sample_trajectory(trajectory, sample_t)

        cmd = {j: pt.positions[j] for j in participating_actuated}
        controller.apply_targets(data, cmd)
        mujoco.mj_step(loaded.model, data)
        check_numerical_stability(data)
        steps_executed += 1

        # Measure actual simulated tracking error during trajectory execution
        if elapsed <= trajectory.duration:
            current_states = read_joint_states(loaded, data)
            for j in participating_actuated:
                err = abs(current_states[j].position - pt.positions[j])
                if err > max_tracking_error:
                    max_tracking_error = err

    final_states = read_joint_states(loaded, data)
    final_positions = {j: st.position for j, st in final_states.items()}
    final_ee = read_end_effector_state(loaded, data)
    collisions = read_collisions(loaded.model, data)

    fk_error: float | None = None
    if fk_engine is not None:
        actuated_positions = {
            j: final_positions[j] for j in loaded.actuator_indices_by_joint
        }
        fk_pose = fk_engine.calculate_link_transform("gripper_base_link", actuated_positions)
        fk_error = math.sqrt(
            (final_ee.x - fk_pose.x) ** 2
            + (final_ee.y - fk_pose.y) ** 2
            + (final_ee.z - fk_pose.z) ** 2
        )

    return TrajectoryExecutionResult(
        completed=True,
        trajectory_id=trajectory.trajectory_id,
        planned_duration=trajectory.duration,
        simulated_duration=float(data.time) - start_sim_time,
        steps_executed=steps_executed,
        max_joint_tracking_error=max_tracking_error,
        final_joint_positions=final_positions,
        final_end_effector=final_ee,
        fk_position_error=fk_error,
        collision_count=len(collisions),
    )
