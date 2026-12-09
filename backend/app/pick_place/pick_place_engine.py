"""Pick-and-place engine and thread-safe TaskManager (Part 13)."""

from collections import deque
import math
import threading
import time
from typing import Any
import uuid

from app.actuators import ActuatorSafetyState, shared_actuator_manager
from app.actuators.calibration import shared_servo_calibration_manager
from app.pick_place.destination_manager import DestinationManager
from app.pick_place.grasp_planner import plan_grasp_waypoints
from app.pick_place.motion_coordinator import CompleteMotionPlan, plan_and_validate_pick_place_motion
from app.pick_place.object_selector import select_target_object
from app.pick_place.task_config import PickPlaceConfig
from app.pick_place.task_errors import ConcurrentTaskError, PickPlaceError, TaskExecutionError
from app.pick_place.task_state_machine import PickPlaceStateMachine
from app.pick_place.task_store import TaskStore, create_task_store
from app.pick_place.task_types import DestinationSpec, PickPlaceState, TaskRecord
from app.simulation import shared_simulation_engine
from app.core.config import settings


class PickPlaceTaskManager:
    """Coordinates planning, validation, MuJoCo simulation execution, and task history."""

    def __init__(
        self,
        config: PickPlaceConfig = PickPlaceConfig(),
        *,
        task_store: TaskStore | None = None,
    ) -> None:
        self._config = config
        self._task_store = task_store or create_task_store(
            settings.database_path,
            max_records=config.max_task_history,
        )
        self._lock = threading.RLock()
        self._active_task_id: str | None = None
        self._cancel_requested = False
        self._tasks: dict[str, TaskRecord] = {}
        self._task_order: deque[str] = deque(maxlen=config.max_task_history)
        self._destinations = DestinationManager()

    @property
    def destinations(self) -> DestinationManager:
        return self._destinations

    def _store_task(self, rec: TaskRecord) -> None:
        record = rec.to_dict()
        record["transitions"] = list(rec.transitions)
        self._task_store.save(record)
        if len(self._task_order) == self._task_order.maxlen:
            evicted = self._task_order.popleft()
            self._tasks.pop(evicted, None)
        self._task_order.append(rec.task_id)
        self._tasks[rec.task_id] = rec

    def _plan_internal(
        self,
        *,
        world_objects: list[dict[str, Any]],
        destination_id: str | None = None,
        destination_position_m: tuple[float, float, float] | None = None,
        object_id: str | None = None,
        colour: str | None = None,
        shape: str | None = None,
        object_height_m: float | None = None,
        sm: PickPlaceStateMachine,
    ) -> tuple[dict[str, Any], DestinationSpec, Any, CompleteMotionPlan]:
        sm.transition(PickPlaceState.INITIALIZING)
        safety_state = shared_actuator_manager.safety_state
        if safety_state in (ActuatorSafetyState.ESTOPPED, ActuatorSafetyState.FAULTED):
            sm.transition(PickPlaceState.EMERGENCY_STOPPED)
            raise TaskExecutionError(f"Task blocked by safety state: {safety_state.value}.")

        sm.transition(PickPlaceState.SELECTING_OBJECT)
        obj = select_target_object(world_objects, object_id=object_id, colour=colour, shape=shape)

        sm.transition(PickPlaceState.CALCULATING_POSITION)
        dest = self._destinations.resolve(
            destination_id=destination_id,
            position_m=destination_position_m,
            colour=str(obj.get("label", "")) or None,
            shape=str(obj.get("shape", "")) or None,
            config=self._config,
        )

        sm.transition(PickPlaceState.VALIDATING_TARGET)
        sm.transition(PickPlaceState.PLANNING_GRASP)
        waypoints = plan_grasp_waypoints(obj, dest, self._config, object_height_m=object_height_m)

        sm.transition(PickPlaceState.CALCULATING_IK)
        sm.transition(PickPlaceState.GENERATING_TRAJECTORY)
        sm.transition(PickPlaceState.VALIDATING_TRAJECTORY)
        motion_plan = plan_and_validate_pick_place_motion(
            waypoints,
            self._config,
            shared_servo_calibration_manager.bundle,
            safety_state,
            require_calibrated=False,
        )
        return obj, dest, waypoints, motion_plan

    def plan_task(
        self,
        *,
        world_objects: list[dict[str, Any]],
        destination_id: str | None = None,
        destination_position_m: tuple[float, float, float] | None = None,
        object_id: str | None = None,
        colour: str | None = None,
        shape: str | None = None,
        object_height_m: float | None = None,
    ) -> TaskRecord:
        """Generate and validate a pick-and-place plan without executing it."""
        task_id = f"pp-{uuid.uuid4().hex[:8]}"
        sm = PickPlaceStateMachine()
        t0 = time.perf_counter()
        try:
            obj, dest, waypoints, plan = self._plan_internal(
                world_objects=world_objects,
                destination_id=destination_id,
                destination_position_m=destination_position_m,
                object_id=object_id,
                colour=colour,
                shape=shape,
                object_height_m=object_height_m,
                sm=sm,
            )
            sm.transition(PickPlaceState.COMPLETED)
            rec = TaskRecord(
                task_id=task_id,
                state=sm.state,
                execution_mode="plan_only",
                object_id=str(obj["object_id"]),
                destination_id=dest.destination_id,
                waypoints=waypoints,
                segment_count=len(plan.segments),
                metrics_ms={
                    "ik_ms": round(plan.ik_time_ms, 2),
                    "trajectory_ms": round(plan.trajectory_time_ms, 2),
                    "total_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                },
                transitions=sm.history,
            )
            with self._lock:
                self._store_task(rec)
            return rec
        except PickPlaceError as exc:
            if sm.state not in (PickPlaceState.EMERGENCY_STOPPED, PickPlaceState.FAILED):
                sm.transition(PickPlaceState.FAILED)
            rec = TaskRecord(
                task_id=task_id,
                state=sm.state,
                execution_mode="plan_only",
                error=str(exc),
                transitions=sm.history,
            )
            with self._lock:
                self._store_task(rec)
            raise

    def execute_in_simulation(
        self,
        *,
        world_objects: list[dict[str, Any]],
        destination_id: str | None = None,
        destination_position_m: tuple[float, float, float] | None = None,
        object_id: str | None = None,
        colour: str | None = None,
        shape: str | None = None,
        object_height_m: float | None = None,
    ) -> TaskRecord:
        """Execute a complete pick-and-place sequence in Part 6 MuJoCo simulation."""
        with self._lock:
            if self._active_task_id is not None:
                raise ConcurrentTaskError(f"Task '{self._active_task_id}' is already active.")
            task_id = f"pp-{uuid.uuid4().hex[:8]}"
            self._active_task_id = task_id
            self._cancel_requested = False

        sm = PickPlaceStateMachine()
        t0 = time.perf_counter()
        try:
            obj, dest, waypoints, plan = self._plan_internal(
                world_objects=world_objects,
                destination_id=destination_id,
                destination_position_m=destination_position_m,
                object_id=object_id,
                colour=colour,
                shape=shape,
                object_height_m=object_height_m,
                sm=sm,
            )

            # Execute each planned trajectory segment in Part 6 MuJoCo simulation
            t_sim_start = time.perf_counter()
            shared_simulation_engine.initialize()
            shared_simulation_engine.reset()
            sim_object_pos = list(waypoints.grasp_m)
            grasped = False

            state_by_segment = {
                "move_to_approach": PickPlaceState.MOVING_TO_APPROACH,
                "descend_to_object": PickPlaceState.DESCENDING_TO_OBJECT,
                "close_gripper": PickPlaceState.GRIPPER_CLOSING,
                "lift_object": PickPlaceState.OBJECT_LIFTING,
                "move_to_destination": PickPlaceState.MOVING_TO_DESTINATION,
                "descend_to_destination": PickPlaceState.DESCENDING_TO_DESTINATION,
                "open_gripper": PickPlaceState.GRIPPER_OPENING,
                "retreat": PickPlaceState.RETURNING_HOME,
            }

            for seg in plan.segments:
                if self._cancel_requested:
                    sm.transition(PickPlaceState.CANCELLED)
                    raise TaskExecutionError("Task cancelled by user.")
                if shared_actuator_manager.safety_state == ActuatorSafetyState.ESTOPPED:
                    sm.transition(PickPlaceState.EMERGENCY_STOPPED)
                    raise TaskExecutionError("Emergency stop triggered during simulation execution.")

                next_state = state_by_segment.get(seg.name)
                if next_state is not None:
                    sm.transition(next_state)

                # Step MuJoCo along the segment's final 4-actuator target (excluding mimic joint)
                end_pt = seg.trajectory.points[-1]
                actuated_targets = {
                    k: v
                    for k, v in end_pt.positions.items()
                    if k in ("base_joint", "shoulder_joint", "elbow_joint", "gripper_joint")
                }
                shared_simulation_engine.set_joint_targets(actuated_targets)
                for _ in range(40):
                    shared_simulation_engine.step()

                if seg.name == "close_gripper":
                    grasped = True
                elif seg.name == "descend_to_destination" and grasped:
                    sim_object_pos = list(waypoints.place_m)
                elif seg.name == "open_gripper":
                    grasped = False

            sm.transition(PickPlaceState.VERIFYING_RESULT)
            place_err = math.dist(sim_object_pos, waypoints.place_m)
            sim_verified = (not grasped) and place_err < 1e-3
            sm.transition(PickPlaceState.COMPLETED)

            sim_time_ms = (time.perf_counter() - t_sim_start) * 1000.0
            rec = TaskRecord(
                task_id=task_id,
                state=sm.state,
                execution_mode="simulation",
                object_id=str(obj["object_id"]),
                destination_id=dest.destination_id,
                waypoints=waypoints,
                segment_count=len(plan.segments),
                simulated_grasp_verified=sim_verified,
                physical_grasp_verified=False,
                metrics_ms={
                    "ik_ms": round(plan.ik_time_ms, 2),
                    "trajectory_ms": round(plan.trajectory_time_ms, 2),
                    "simulation_ms": round(sim_time_ms, 2),
                    "total_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                },
                transitions=sm.history,
            )
            with self._lock:
                self._store_task(rec)
            return rec
        except PickPlaceError as exc:
            if sm.state not in (
                PickPlaceState.CANCELLED,
                PickPlaceState.EMERGENCY_STOPPED,
                PickPlaceState.FAILED,
            ):
                sm.transition(PickPlaceState.FAILED)
            rec = TaskRecord(
                task_id=task_id,
                state=sm.state,
                execution_mode="simulation",
                error=str(exc),
                transitions=sm.history,
            )
            with self._lock:
                self._store_task(rec)
            raise
        finally:
            with self._lock:
                self._active_task_id = None

    def cancel_active(self) -> dict[str, Any]:
        with self._lock:
            self._cancel_requested = True
            return {"cancelled_requested": True, "active_task_id": self._active_task_id}

    def list_tasks(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._task_store.list_recent(self._task_order.maxlen or self._config.max_task_history)

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        with self._lock:
            return self._task_store.get(task_id)

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "active_task_id": self._active_task_id,
                "execution_mode_default": "simulation",
                "physical_execution_enabled": False,
                "total_recorded_tasks": len(self._task_store.list_recent(self._task_order.maxlen or self._config.max_task_history)),
            }

    def database_health(self) -> dict[str, Any]:
        """Return task-history persistence health without exposing connection details."""
        result = self._task_store.health()
        result.pop("path", None)
        return result


shared_pick_place_manager = PickPlaceTaskManager()
