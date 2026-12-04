"""Thread-safe main MuJoCo SimulationEngine interface for VISION-X."""

from __future__ import annotations

import threading
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import mujoco

from app.kinematics.forward_kinematics import ForwardKinematicsEngine
from app.motion.motion_types import Trajectory
from app.robot import RobotConfig, load_urdf
from app.simulation.actuator_controller import ActuatorController
from app.simulation.collision_monitor import read_collisions
from app.simulation.mujoco_loader import LoadedMuJoCoModel, load_mujoco_model
from app.simulation.simulation_config import SimulationConfig, simulation_config
from app.simulation.simulation_errors import (
    InvalidCommandError,
    SimulationNotInitializedError,
)
from app.simulation.simulation_runner import execute_trajectory_in_mujoco
from app.simulation.simulation_state import (
    build_snapshot,
    check_numerical_stability,
    read_end_effector_state,
    read_joint_states,
)
from app.simulation.simulation_types import (
    CollisionEvent,
    EndEffectorState,
    JointState,
    SimulationSnapshot,
    TrajectoryExecutionResult,
)


class SimulationEngine:
    """Headless, thread-safe MuJoCo simulation engine for the 4-actuator VISION-X arm."""

    def __init__(self, config: SimulationConfig = simulation_config) -> None:
        self._config = config
        self._lock = threading.RLock()
        self._loaded: LoadedMuJoCoModel | None = None
        self._data: mujoco.MjData | None = None
        self._controller: ActuatorController | None = None
        self._status: str = "uninitialized"
        self._fk_engine: ForwardKinematicsEngine | None = None

    def _require_initialized(self) -> tuple[LoadedMuJoCoModel, mujoco.MjData, ActuatorController]:
        if self._loaded is None or self._data is None or self._controller is None:
            raise SimulationNotInitializedError(
                "Simulation is not initialized. Call initialize() first."
            )
        return self._loaded, self._data, self._controller

    def initialize(self, mjcf_path: Path | str | None = None) -> dict[str, Any]:
        """Load the MJCF model, allocate MjData, and run forward kinematics."""
        with self._lock:
            self._loaded = load_mujoco_model(mjcf_path=mjcf_path, config=self._config)
            self._data = mujoco.MjData(self._loaded.model)
            mujoco.mj_forward(self._loaded.model, self._data)
            check_numerical_stability(self._data)
            self._controller = ActuatorController(self._loaded)
            self._status = "ready"

            # Optional FK engine for cross-verification against canonical URDF
            try:
                urdf_model = load_urdf(RobotConfig.from_env().urdf_path)
                self._fk_engine = ForwardKinematicsEngine(urdf_model)
            except Exception:
                self._fk_engine = None

            return self.get_info()

    def reset(self) -> SimulationSnapshot:
        """Reset simulation time, joint states, and controls to initial pose."""
        with self._lock:
            loaded, data, _ = self._require_initialized()
            mujoco.mj_resetData(loaded.model, data)
            mujoco.mj_forward(loaded.model, data)
            self._status = "ready"
            return build_snapshot(loaded, data, self._status)

    def step(self) -> SimulationSnapshot:
        """Advance simulation by one timestep."""
        return self.step_multiple(1)

    def step_multiple(self, steps: int) -> SimulationSnapshot:
        """Advance simulation by a bounded number of timesteps."""
        if not isinstance(steps, int) or steps < 1 or steps > self._config.max_steps_per_request:
            raise InvalidCommandError(
                f"steps must be an integer between 1 and {self._config.max_steps_per_request}, got {steps}."
            )
        with self._lock:
            loaded, data, _ = self._require_initialized()
            self._status = "running"
            for _ in range(steps):
                mujoco.mj_step(loaded.model, data)
            check_numerical_stability(data)
            return build_snapshot(loaded, data, self._status)

    def set_joint_targets(self, targets: Mapping[str, float]) -> dict[str, float]:
        """Apply validated joint position targets to the 4 MuJoCo actuators."""
        with self._lock:
            _, data, controller = self._require_initialized()
            return controller.apply_targets(data, targets)

    def get_joint_states(self) -> dict[str, JointState]:
        with self._lock:
            loaded, data, _ = self._require_initialized()
            return read_joint_states(loaded, data)

    def get_end_effector_state(self) -> EndEffectorState:
        with self._lock:
            loaded, data, _ = self._require_initialized()
            return read_end_effector_state(loaded, data)

    def get_collisions(self, *, include_expected_ground_contacts: bool = False) -> tuple[CollisionEvent, ...]:
        with self._lock:
            loaded, data, _ = self._require_initialized()
            return read_collisions(
                loaded.model,
                data,
                include_expected_ground_contacts=include_expected_ground_contacts,
            )

    def get_simulation_status(self) -> SimulationSnapshot:
        with self._lock:
            loaded, data, _ = self._require_initialized()
            return build_snapshot(loaded, data, self._status)

    def execute_trajectory(self, trajectory: Trajectory) -> TrajectoryExecutionResult:
        """Execute a Part 5 trajectory inside MuJoCo and return tracking + FK diagnostics."""
        with self._lock:
            loaded, data, controller = self._require_initialized()
            self._status = "running"
            result = execute_trajectory_in_mujoco(
                loaded,
                data,
                controller,
                trajectory,
                self._config,
                fk_engine=self._fk_engine,
            )
            self._status = "ready"
            return result

    def stop(self) -> SimulationSnapshot:
        """Simulation-only emergency stop: hold current joint positions and zero velocities."""
        with self._lock:
            loaded, data, _ = self._require_initialized()
            for jname, aid in loaded.actuator_indices_by_joint.items():
                qpos_idx = loaded.joint_qpos_indices[jname]
                data.ctrl[aid] = float(data.qpos[qpos_idx])
            data.qvel[:] = 0.0
            mujoco.mj_forward(loaded.model, data)
            self._status = "stopped"
            return build_snapshot(loaded, data, self._status)

    def close(self) -> None:
        with self._lock:
            self._loaded = None
            self._data = None
            self._controller = None
            self._status = "closed"

    def get_info(self) -> dict[str, Any]:
        with self._lock:
            if self._loaded is None:
                return {
                    "mujoco_version": mujoco.__version__,
                    "loaded_model": None,
                    "simulation_status": self._status,
                    "link_count": 0,
                    "joint_count": 0,
                    "independent_actuator_count": 0,
                    "timestep": None,
                }
            model = self._loaded.model
            return {
                "mujoco_version": mujoco.__version__,
                "loaded_model": self._loaded.model_name,
                "simulation_status": self._status,
                "link_count": int(model.nbody - 1),  # exclude world body
                "joint_count": len(self._loaded.joint_qpos_indices),
                "independent_actuator_count": int(model.nu),
                "actuators": dict(self._loaded.actuator_names_by_joint),
                "timestep": float(model.opt.timestep),
                "gravity": [float(g) for g in model.opt.gravity],
            }


# Shared thread-safe simulation engine instance for FastAPI endpoints
shared_simulation_engine = SimulationEngine()
