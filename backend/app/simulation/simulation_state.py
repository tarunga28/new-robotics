"""Extraction and numerical stability verification of MuJoCo simulation state."""

from __future__ import annotations

import mujoco
import numpy as np

from app.kinematics.transformations import rotation_matrix_to_quaternion
from app.simulation.collision_monitor import read_collisions
from app.simulation.mujoco_loader import LoadedMuJoCoModel
from app.simulation.simulation_errors import SimulationStateError
from app.simulation.simulation_types import EndEffectorState, JointState, SimulationSnapshot


def check_numerical_stability(data: mujoco.MjData) -> None:
    """Verify qpos, qvel, and qacc contain only finite numbers."""
    if not (
        np.all(np.isfinite(data.qpos))
        and np.all(np.isfinite(data.qvel))
        and np.all(np.isfinite(data.qacc))
    ):
        raise SimulationStateError(
            "MuJoCo simulation state became numerically unstable (NaN/Inf detected)."
        )


def read_joint_states(loaded: LoadedMuJoCoModel, data: mujoco.MjData) -> dict[str, JointState]:
    """Read actual simulated joint positions, velocities, and accelerations from MuJoCo."""
    states: dict[str, JointState] = {}
    for jname, qpos_idx in loaded.joint_qpos_indices.items():
        qvel_idx = loaded.joint_qvel_indices[jname]
        states[jname] = JointState(
            position=float(data.qpos[qpos_idx]),
            velocity=float(data.qvel[qvel_idx]),
            acceleration=float(data.qacc[qvel_idx]),
        )
    return states


def read_end_effector_state(loaded: LoadedMuJoCoModel, data: mujoco.MjData) -> EndEffectorState:
    """Read actual simulated end-effector XYZ and [x, y, z, w] quaternion from MuJoCo."""
    sid = loaded.end_effector_site_id
    pos = data.site_xpos[sid]
    rot = data.site_xmat[sid].reshape(3, 3)
    qx, qy, qz, qw = rotation_matrix_to_quaternion(rot)
    return EndEffectorState(
        x=float(pos[0]),
        y=float(pos[1]),
        z=float(pos[2]),
        qx=qx,
        qy=qy,
        qz=qz,
        qw=qw,
    )


def build_snapshot(
    loaded: LoadedMuJoCoModel,
    data: mujoco.MjData,
    status: str,
) -> SimulationSnapshot:
    """Build a complete structured SimulationSnapshot from live MuJoCo data."""
    check_numerical_stability(data)
    collisions = read_collisions(loaded.model, data)
    controls = {
        jname: float(data.ctrl[aid])
        for jname, aid in loaded.actuator_indices_by_joint.items()
    }
    return SimulationSnapshot(
        simulation_status=status,
        simulation_time=float(data.time),
        joint_states=read_joint_states(loaded, data),
        actuator_controls=controls,
        end_effector=read_end_effector_state(loaded, data),
        collision_count=len(collisions),
        collisions=collisions,
    )
