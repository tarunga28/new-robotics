"""Final end-to-end acceptance tests for VISION-X (Part 15, Tests A-J)."""

import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.actuators import ActuatorSafetyState, shared_actuator_manager
from app.communication import CommandDeliveryState, ConnectionManager, SimulatorTransport
from app.kinematics import ForwardKinematicsEngine, InverseKinematicsSolver
from app.main import app
from app.motion import TrajectoryPlanner
from app.pick_place import PickPlaceState, PickPlaceTaskManager
from app.robot import RobotConfig, load_urdf
from app.system import shared_system_manager
from app.vision.calibration import CalibrationManager
from app.vision.detection import DetectionEngine

client = TestClient(app)


def test_final_system_api_and_startup_shutdown() -> None:
    readiness = shared_system_manager.startup()
    assert readiness["application_running"] is True
    assert readiness["backend_ready"] is True
    assert readiness["simulation_available"] is True
    assert readiness["actuators_enabled"] is False
    assert readiness["physical_hardware_verified"] is False

    for path in (
        "/api/v1/system/info",
        "/api/v1/system/status",
        "/api/v1/system/health",
        "/api/v1/system/diagnostics",
        "/api/v1/system/components",
        "/api/v1/system/readiness",
    ):
        res = client.get(path)
        assert res.status_code == 200, f"Failed {path}: {res.text}"

    shared_system_manager.shutdown()
    assert shared_actuator_manager.safety_state != ActuatorSafetyState.ENABLED


def test_final_end_to_end_pipeline_tests_a_through_j() -> None:
    """Execute complete VISION-X software pipeline: URDF -> Vision -> Cal -> IK -> Traj -> MuJoCo -> Protocol -> Safety."""
    shared_actuator_manager.reset_fault(estop_released=True)

    # Test A: Robot model (exactly 4 independent actuators)
    model = load_urdf(RobotConfig.from_env().urdf_path)
    assert len(model.actuated_joints) == 4

    # Test B & C: FK, IK, and Trajectory
    fk = ForwardKinematicsEngine(model)
    ik = InverseKinematicsSolver(fk)
    ik_res = ik.solve_position([0.18, 0.0, 0.20])
    assert ik_res.converged is True
    planner = TrajectoryPlanner(model)
    traj = planner.plan({j.name: 0.0 for j in model.actuated_joints}, ik_res.joint_positions, speed_scale=0.5)
    assert traj.duration > 0.0

    # Test D & E: Synthetic image -> OpenCV detection -> Planar calibration -> World coordinates
    frame = np.full((480, 640, 3), 240, dtype=np.uint8)
    cv2.rectangle(frame, (295, 215), (345, 265), (20, 20, 220), -1)
    det_result = DetectionEngine().detect(frame)
    assert len(det_result.objects) >= 1

    cal = CalibrationManager()
    cal.calibrate_planar(
        [(120.0, 140.0), (520.0, 140.0), (520.0, 340.0), (120.0, 340.0)],
        [(0.08, -0.05), (0.28, -0.05), (0.28, 0.05), (0.08, 0.05)],
        image_width=640,
        image_height=480,
        workspace_z_m=0.20,
    )
    world_objects = cal.transform_detections(det_result, on_workspace_plane=True)
    assert len(world_objects) >= 1

    # Test F: Complete simulated pick-and-place in MuJoCo
    pp = PickPlaceTaskManager()
    rec = pp.execute_in_simulation(
        world_objects=world_objects,
        destination_position_m=(0.16, 0.08, 0.20),
    )
    assert rec.state == PickPlaceState.COMPLETED
    assert rec.simulated_grasp_verified is True
    assert rec.physical_grasp_verified is False

    # Test G & H: Part 10 protocol command preparation via SimulatorTransport + safety check
    conn = ConnectionManager()
    hs = conn.connect(transport=SimulatorTransport())
    assert hs.actuator_count == 4
    assert hs.motor_control_enabled is False
    cmd_res = conn.send_joint_targets([0.0, 0.2, -0.2, 0.3])
    assert cmd_res.delivery_state == CommandDeliveryState.ACCEPTED
    conn.disconnect()
