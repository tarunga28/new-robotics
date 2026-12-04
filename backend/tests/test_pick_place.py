"""Comprehensive end-to-end and unit tests for Part 13 automatic pick-and-place."""

import cv2
import numpy as np
import pytest

from app.actuators import shared_actuator_manager
from app.pick_place import (
    DestinationError,
    DestinationManager,
    DestinationSpec,
    GraspPlanningError,
    InvalidStateTransitionError,
    ObjectSelectionError,
    PickPlaceState,
    PickPlaceStateMachine,
    PickPlaceTaskManager,
    TaskExecutionError,
    plan_grasp_waypoints,
    select_target_object,
)
from app.vision.calibration import CalibrationManager
from app.vision.detection import DetectionEngine


def test_state_machine_transitions() -> None:
    sm = PickPlaceStateMachine()
    assert sm.state == PickPlaceState.IDLE
    sm.transition(PickPlaceState.INITIALIZING)
    with pytest.raises(InvalidStateTransitionError):
        sm.transition(PickPlaceState.COMPLETED)  # cannot skip mandatory validation
    sm.transition(PickPlaceState.FAILED)
    with pytest.raises(InvalidStateTransitionError):
        sm.transition(PickPlaceState.INITIALIZING)  # terminal state


def test_object_selection_destinations_and_depth_honesty() -> None:
    objs = [
        {"object_id": "obj_1", "label": "red", "shape": "square", "robot_base_position": {"x": 0.20, "y": 0.0, "z": 0.20}},
        {"object_id": "obj_2", "label": "blue", "shape": "circle", "robot_base_position": {"x": 0.16, "y": 0.02, "z": 0.20}},
    ]
    assert select_target_object(objs, colour="red")["object_id"] == "obj_1"
    assert select_target_object(objs, shape="circle")["object_id"] == "obj_2"
    assert select_target_object(objs)["object_id"] == "obj_2"  # nearest
    with pytest.raises(ObjectSelectionError):
        select_target_object(objs, colour="green")

    dm = DestinationManager(
        [
            DestinationSpec("zone_red", (0.15, 0.10, 0.20), colour_filter="red"),
            DestinationSpec("zone_blue", (0.15, -0.10, 0.20), colour_filter="blue"),
        ]
    )
    assert dm.resolve(colour="red").destination_id == "zone_red"
    with pytest.raises(DestinationError):
        dm.resolve(position_m=(1.5, 0.0, 0.20))  # unreachable

    # Monocular depth honesty: z=None rejected without explicit height assumption
    off_plane = {"object_id": "obj_3", "robot_base_position": {"x": 0.18, "y": 0.0, "z": None}}
    dest = DestinationSpec("zone_a", (0.16, 0.08, 0.20))
    with pytest.raises(GraspPlanningError):
        plan_grasp_waypoints(off_plane, dest)
    wp = plan_grasp_waypoints(off_plane, dest, object_height_m=0.20)
    assert wp.grasp_m == (0.18, 0.0, 0.20)


def test_full_part8_to_part9_to_part13_mujoco_pick_and_place_and_estop() -> None:
    """End-to-end: Part 8 detection -> Part 9 world -> Part 13 plan -> Part 4/5/12 -> Part 6 MuJoCo."""
    shared_actuator_manager.reset_fault(estop_released=True)

    # Part 8: Synthetic BGR frame with red square at (320, 240)
    frame = np.full((480, 640, 3), 240, dtype=np.uint8)
    cv2.rectangle(frame, (295, 215), (345, 265), (20, 20, 220), -1)
    det_result = DetectionEngine().detect(frame)

    # Part 9: Calibrate planar workspace so (320, 240) -> (0.18, 0.0, 0.20)
    cal = CalibrationManager()
    cal.calibrate_planar(
        [(120.0, 140.0), (520.0, 140.0), (520.0, 340.0), (120.0, 340.0)],
        [(0.08, -0.05), (0.28, -0.05), (0.28, 0.05), (0.08, 0.05)],
        image_width=640,
        image_height=480,
        workspace_z_m=0.20,
    )
    world_objects = cal.transform_detections(det_result, on_workspace_plane=True)

    # Part 13: Execute full pick-and-place in Part 6 MuJoCo simulation
    mgr = PickPlaceTaskManager()
    rec = mgr.execute_in_simulation(
        world_objects=world_objects,
        destination_position_m=(0.16, 0.08, 0.20),
    )
    assert rec.state == PickPlaceState.COMPLETED
    assert rec.execution_mode == "simulation"
    assert rec.simulated_grasp_verified is True
    assert rec.physical_grasp_verified is False
    assert rec.segment_count == 9
    assert rec.metrics_ms["total_ms"] > 0.0

    # Emergency stop blocks pick-and-place execution
    shared_actuator_manager.stop()
    with pytest.raises(TaskExecutionError):
        mgr.execute_in_simulation(
            world_objects=world_objects,
            destination_position_m=(0.16, 0.08, 0.20),
        )
    shared_actuator_manager.reset_fault(estop_released=True)
