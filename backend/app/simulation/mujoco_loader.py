"""MuJoCo MJCF model loader and structural compatibility validator."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import mujoco

from app.simulation.simulation_config import SimulationConfig, simulation_config
from app.simulation.simulation_errors import ModelLoadError


@dataclass(frozen=True)
class LoadedMuJoCoModel:
    """Validated MuJoCo MjModel plus resolved joint/actuator/site index maps."""

    model: mujoco.MjModel
    mjcf_path: Path
    model_name: str
    joint_qpos_indices: dict[str, int]
    joint_qvel_indices: dict[str, int]
    joint_limits: dict[str, tuple[float, float]]
    actuator_indices_by_joint: dict[str, int]
    actuator_names_by_joint: dict[str, str]
    end_effector_site_id: int


def load_mujoco_model(
    mjcf_path: Path | str | None = None,
    config: SimulationConfig = simulation_config,
) -> LoadedMuJoCoModel:
    """Load an MJCF file into MuJoCo and verify VISION-X 4-actuator compatibility."""
    path = Path(mjcf_path).resolve() if mjcf_path is not None else config.mjcf_path
    if not path.is_file():
        raise ModelLoadError(f"MuJoCo MJCF file not found: {path}")

    try:
        model = mujoco.MjModel.from_xml_path(str(path))
    except Exception as exc:
        raise ModelLoadError(f"Failed to load MuJoCo model '{path}': {exc}") from exc

    # Verify exactly 4 independent actuators
    if model.nu != config.expected_actuator_count:
        raise ModelLoadError(
            f"Expected exactly {config.expected_actuator_count} independent actuators in MJCF, "
            f"found {model.nu}."
        )

    joint_qpos_indices: dict[str, int] = {}
    joint_qvel_indices: dict[str, int] = {}
    joint_limits: dict[str, tuple[float, float]] = {}

    for jid in range(model.njnt):
        jname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid)
        if not jname:
            continue
        # Only track 1-DOF robot joints (skip freejoint of virtual target cube)
        if int(model.jnt_type[jid]) in (
            int(mujoco.mjtJoint.mjJNT_HINGE),
            int(mujoco.mjtJoint.mjJNT_SLIDE),
        ):
            joint_qpos_indices[jname] = int(model.jnt_qposadr[jid])
            joint_qvel_indices[jname] = int(model.jnt_dofadr[jid])
            if model.jnt_limited[jid]:
                joint_limits[jname] = (
                    float(model.jnt_range[jid, 0]),
                    float(model.jnt_range[jid, 1]),
                )

    actuator_indices_by_joint: dict[str, int] = {}
    actuator_names_by_joint: dict[str, str] = {}
    for aid in range(model.nu):
        aname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, aid) or f"actuator_{aid}"
        jid = int(model.actuator_trnid[aid, 0])
        jname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid)
        if not jname:
            raise ModelLoadError(f"Actuator '{aname}' does not reference a named joint.")
        if jname in actuator_indices_by_joint:
            raise ModelLoadError(f"Duplicate actuator mapped to joint '{jname}'.")
        actuator_indices_by_joint[jname] = aid
        actuator_names_by_joint[jname] = aname

    missing_joints = [
        j for j in config.expected_actuated_joints if j not in actuator_indices_by_joint
    ]
    if missing_joints:
        raise ModelLoadError(
            f"MJCF is missing required actuated joint(s): {', '.join(missing_joints)}."
        )

    site_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, config.end_effector_site)
    if site_id < 0:
        raise ModelLoadError(
            f"End-effector site '{config.end_effector_site}' not found in MJCF."
        )

    return LoadedMuJoCoModel(
        model=model,
        mjcf_path=path,
        model_name=path.stem,
        joint_qpos_indices=joint_qpos_indices,
        joint_qvel_indices=joint_qvel_indices,
        joint_limits=joint_limits,
        actuator_indices_by_joint=actuator_indices_by_joint,
        actuator_names_by_joint=actuator_names_by_joint,
        end_effector_site_id=int(site_id),
    )
