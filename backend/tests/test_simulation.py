"""Automated unit, physics, and trajectory-integration tests for Part 6 MuJoCo simulation."""

import math
import time
from pathlib import Path

import pytest

from app.kinematics import ForwardKinematicsEngine
from app.motion import TrajectoryPlanner
from app.robot import RobotConfig, load_urdf
from app.simulation import (
    InvalidCommandError,
    ModelLoadError,
    SimulationEngine,
    SimulationNotInitializedError,
    TrajectoryExecutionError,
    load_mujoco_model,
)


def test_mjcf_loading_and_four_actuator_validation(tmp_path: Path) -> None:
    t0 = time.perf_counter()
    loaded = load_mujoco_model()
    load_ms = (time.perf_counter() - t0) * 1000.0
    assert load_ms < 5000.0
    assert loaded.model.nu == 4
    assert set(loaded.actuator_indices_by_joint.keys()) == {
        "base_joint",
        "shoulder_joint",
        "elbow_joint",
        "gripper_joint",
    }
    assert "gripper_mimic_joint" in loaded.joint_qpos_indices
    assert "gripper_mimic_joint" not in loaded.actuator_indices_by_joint

    # Missing file
    with pytest.raises(ModelLoadError, match="not found"):
        load_mujoco_model(tmp_path / "missing.xml")

    # Invalid XML
    bad_xml = tmp_path / "bad.xml"
    bad_xml.write_text("<mujoco><broken></mujoco>", encoding="utf-8")
    with pytest.raises(ModelLoadError):
        load_mujoco_model(bad_xml)

    # Duplicate actuator on same joint
    dup_xml = tmp_path / "dup.xml"
    dup_xml.write_text(
        """
        <mujoco>
          <worldbody>
            <body name="b1">
              <joint name="base_joint" type="hinge"/>
              <geom type="sphere" size="0.05" mass="0.1"/>
              <site name="end_effector_site"/>
            </body>
          </worldbody>
          <actuator>
            <position name="a1" joint="base_joint"/>
            <position name="a2" joint="base_joint"/>
            <position name="a3" joint="base_joint"/>
            <position name="a4" joint="base_joint"/>
          </actuator>
        </mujoco>
        """,
        encoding="utf-8",
    )
    with pytest.raises(ModelLoadError, match="Duplicate actuator"):
        load_mujoco_model(dup_xml)


def test_simulation_lifecycle_stepping_and_safety() -> None:
    engine = SimulationEngine()
    with pytest.raises(SimulationNotInitializedError):
        engine.step()

    info = engine.initialize()
    assert info["independent_actuator_count"] == 4
    assert info["gravity"] == pytest.approx([0.0, 0.0, -9.81])
    assert info["timestep"] == pytest.approx(0.002)

    snap0 = engine.get_simulation_status()
    assert snap0.simulation_time == pytest.approx(0.0)
    # Zero pose end-effector z matches URDF gripper_base_link z = 0.39 m
    assert snap0.end_effector.z == pytest.approx(0.39, abs=1e-4)

    snap1 = engine.step()
    assert snap1.simulation_time == pytest.approx(0.002)

    snap50 = engine.step_multiple(50)
    assert snap50.simulation_time == pytest.approx(0.102, abs=1e-6)

    # Invalid commands
    with pytest.raises(InvalidCommandError):
        engine.set_joint_targets({"unknown_joint": 0.1})
    with pytest.raises(InvalidCommandError):
        engine.set_joint_targets({"base_joint": float("nan")})
    with pytest.raises(InvalidCommandError):
        engine.set_joint_targets({"base_joint": 10.0})  # outside limit
    with pytest.raises(InvalidCommandError):
        engine.set_joint_targets({"gripper_mimic_joint": -0.1})  # not independently actuated

    # Reset
    snap_reset = engine.reset()
    assert snap_reset.simulation_time == pytest.approx(0.0)
    engine.close()


def test_four_actuators_and_mimic_coupling() -> None:
    engine = SimulationEngine()
    engine.initialize()

    targets = {
        "base_joint": 0.5,
        "shoulder_joint": 0.3,
        "elbow_joint": -0.3,
        "gripper_joint": 0.2,
    }
    engine.set_joint_targets(targets)
    engine.step_multiple(400)  # 0.8s of simulated PD settling

    states = engine.get_joint_states()
    assert states["base_joint"].position == pytest.approx(0.5, abs=0.05)
    assert states["shoulder_joint"].position == pytest.approx(0.3, abs=0.05)
    assert states["elbow_joint"].position == pytest.approx(-0.3, abs=0.05)
    assert states["gripper_joint"].position == pytest.approx(0.2, abs=0.05)
    # Gripper mimic joint must track -1.0 * gripper_joint via MuJoCo equality constraint
    assert states["gripper_mimic_joint"].position == pytest.approx(
        -states["gripper_joint"].position, abs=0.03
    )

    # Verify stop holds position and zeroes velocities
    stopped = engine.stop()
    assert stopped.simulation_status == "stopped"
    for st in stopped.joint_states.values():
        assert st.velocity == pytest.approx(0.0, abs=1e-9)
    engine.close()


def test_part5_trajectory_execution_and_fk_comparison() -> None:
    urdf_model = load_urdf(RobotConfig.from_env().urdf_path)
    planner = TrajectoryPlanner(urdf_model)
    fk = ForwardKinematicsEngine(urdf_model)

    start = {
        "base_joint": 0.0,
        "shoulder_joint": 0.0,
        "elbow_joint": 0.0,
        "gripper_joint": 0.0,
    }
    target = {
        "base_joint": 0.4,
        "shoulder_joint": 0.25,
        "elbow_joint": -0.25,
        "gripper_joint": 0.3,
    }
    traj = planner.plan(start, target, profile="quintic", speed_scale=0.6)

    engine = SimulationEngine()
    engine.initialize()
    res = engine.execute_trajectory(traj)

    assert res.completed is True
    assert res.steps_executed > 0
    assert res.max_joint_tracking_error < 0.15
    assert res.fk_position_error is not None
    # MuJoCo simulated end-effector must match Part 3 URDF FK at the actual simulated joint angles
    assert res.fk_position_error < 1e-3

    # Independent cross-check with FK directly
    sim_actuated = {j: res.final_joint_positions[j] for j in start}
    fk_pose = fk.calculate_link_transform("gripper_base_link", sim_actuated)
    dist = math.sqrt(
        (res.final_end_effector.x - fk_pose.x) ** 2
        + (res.final_end_effector.y - fk_pose.y) ** 2
        + (res.final_end_effector.z - fk_pose.z) ** 2
    )
    assert dist < 1e-3
    engine.close()
