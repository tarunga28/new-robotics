"""Comprehensive hardware-independent tests for Part 9 camera calibration."""

import math
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.kinematics import ForwardKinematicsEngine, InverseKinematicsSolver
from app.robot import RobotConfig, load_urdf
from app.vision.calibration import (
    CalibrationManager,
    CalibrationValidationError,
    NotCalibratedError,
    ResolutionMismatchError,
    generate_chessboard_object_points,
    load_calibration_bundle,
    save_calibration_bundle,
    undistort_image,
    undistort_point,
)
from app.vision.detection import DetectionEngine


def _make_synthetic_intrinsic_views(
    cols: int = 7, rows: int = 5, square_size: float = 0.025
) -> tuple[list[np.ndarray], list[np.ndarray], np.ndarray, np.ndarray]:
    k_true = np.array(
        [[600.0, 0.0, 320.0], [0.0, 600.0, 240.0], [0.0, 0.0, 1.0]], dtype=np.float64
    )
    dist_true = np.array([-0.12, 0.04, 0.0, 0.0, 0.0], dtype=np.float64)
    objp = generate_chessboard_object_points(cols, rows, square_size)

    poses = [
        (np.array([0.1, -0.1, 0.05]), np.array([-0.08, -0.05, 0.45])),
        (np.array([-0.15, 0.2, -0.1]), np.array([-0.05, -0.06, 0.50])),
        (np.array([0.2, 0.15, 0.1]), np.array([-0.07, -0.04, 0.55])),
        (np.array([-0.1, -0.2, 0.08]), np.array([-0.06, -0.05, 0.48])),
        (np.array([0.05, 0.25, -0.12]), np.array([-0.09, -0.03, 0.52])),
    ]
    obj_views = []
    img_views = []
    for rvec, tvec in poses:
        projected, _ = cv2.projectPoints(objp, rvec, tvec, k_true, dist_true)
        obj_views.append(objp.copy())
        img_views.append(projected.reshape(-1, 2).astype(np.float32))
    return obj_views, img_views, k_true, dist_true


def test_intrinsic_calibration_and_undistortion() -> None:
    obj_views, img_views, k_true, _ = _make_synthetic_intrinsic_views()
    mgr = CalibrationManager()
    bundle = mgr.calibrate_intrinsic(
        obj_views, img_views, (640, 480), pattern_cols=7, pattern_rows=5, square_size_m=0.025
    )

    assert bundle.intrinsic is not None
    assert bundle.intrinsic.reprojection_error_px < 0.5
    assert abs(bundle.intrinsic.camera_matrix[0][0] - k_true[0, 0]) < 10.0

    # Original image must be preserved during undistortion
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    img[100:200, 100:200] = 255
    img_copy = img.copy()
    undist = undistort_image(img, bundle.intrinsic)
    assert np.array_equal(img, img_copy)
    assert undist.shape == img.shape

    # Point undistortion
    u_undist, v_undist = undistort_point(320.0, 240.0, bundle.intrinsic)
    assert math.isclose(u_undist, 320.0, abs_tol=1.0)
    assert math.isclose(v_undist, 240.0, abs_tol=1.0)


def test_planar_homography_ransac_and_roundtrip() -> None:
    # Linear mapping: X = 0.05 + (u - 100) * 0.0005, Y = -0.10 + (v - 100) * 0.0005
    world_pts = [
        (0.05, -0.10),
        (0.25, -0.10),
        (0.25, 0.10),
        (0.05, 0.10),
        (0.15, 0.00),
        (0.10, 0.05),
        (0.20, -0.05),
    ]
    pixel_pts = [((x - 0.05) / 0.0005 + 100.0, (y + 0.10) / 0.0005 + 100.0) for x, y in world_pts]

    # Add an outlier to verify RANSAC rejection
    pixel_pts_with_outlier = pixel_pts + [(500.0, 400.0)]
    world_pts_with_outlier = world_pts + [(0.05, -0.10)]

    mgr = CalibrationManager()
    bundle = mgr.calibrate_planar(
        pixel_pts_with_outlier,
        world_pts_with_outlier,
        image_width=640,
        image_height=480,
        workspace_z_m=0.02,
    )
    assert bundle.planar is not None
    assert bundle.planar.rmse_m < 1e-4
    assert bundle.planar.inlier_count == len(world_pts)

    # Pixel -> World -> Pixel round trip
    res = mgr.pixel_to_world(300.0, 300.0, on_workspace_plane=True)
    assert res.depth_known is True
    assert math.isclose(res.x, 0.15, abs_tol=1e-4)
    assert math.isclose(res.y, 0.0, abs_tol=1e-4)
    assert res.z == 0.02

    u_back, v_back = mgr.world_to_pixel(res.x, res.y)
    assert math.isclose(u_back, 300.0, abs_tol=0.1)
    assert math.isclose(v_back, 300.0, abs_tol=0.1)

    # Honest 3D depth limitation for off-plane object
    off_plane = mgr.pixel_to_world(300.0, 300.0, on_workspace_plane=False)
    assert off_plane.depth_known is False
    assert off_plane.z is None
    assert "monocular" in off_plane.depth_note.lower()


def test_error_conditions_and_storage(tmp_path: Path) -> None:
    mgr = CalibrationManager()
    with pytest.raises(NotCalibratedError):
        mgr.pixel_to_world(100.0, 100.0)

    # Collinear points must be rejected
    with pytest.raises(CalibrationValidationError):
        mgr.calibrate_planar(
            [(0.0, 0.0), (10.0, 0.0), (20.0, 0.0), (30.0, 0.0)],
            [(0.0, 0.0), (0.1, 0.0), (0.2, 0.0), (0.3, 0.0)],
            image_width=640,
            image_height=480,
        )

    # Save & reload
    mgr.calibrate_planar(
        [(100.0, 100.0), (500.0, 100.0), (500.0, 400.0), (100.0, 400.0)],
        [(0.05, -0.10), (0.25, -0.10), (0.25, 0.05), (0.05, 0.05)],
        image_width=640,
        image_height=480,
    )
    cal_file = tmp_path / "cal.json"
    save_calibration_bundle(mgr.bundle, cal_file)
    reloaded = load_calibration_bundle(cal_file)
    assert reloaded.is_calibrated is True
    assert reloaded.planar is not None

    # Resolution mismatch rejected
    big_frame = np.full((720, 1280, 3), 240, dtype=np.uint8)
    cv2.rectangle(big_frame, (100, 100), (200, 200), (20, 20, 220), -1)
    big_det = DetectionEngine().detect(big_frame)
    with pytest.raises(ResolutionMismatchError):
        mgr.transform_detections(big_det)


def test_part8_to_part9_to_part4_ik_to_part3_fk_integration() -> None:
    """Verify full software pipeline: Part 8 detection -> Part 9 world -> Part 4 IK -> Part 3 FK."""
    # Create synthetic BGR frame with a red square at pixel (320, 240)
    frame = np.full((480, 640, 3), 240, dtype=np.uint8)
    cv2.rectangle(frame, (295, 215), (345, 265), (20, 20, 220), -1)

    det_engine = DetectionEngine()
    det_result = det_engine.detect(frame)
    assert len(det_result.objects) >= 1

    # Calibrate planar workspace so pixel (320, 240) maps to reachable robot_base (0.18, 0.0, 0.22)
    mgr = CalibrationManager()
    mgr.calibrate_planar(
        [(120.0, 140.0), (520.0, 140.0), (520.0, 340.0), (120.0, 340.0)],
        [(0.08, -0.05), (0.28, -0.05), (0.28, 0.05), (0.08, 0.05)],
        image_width=640,
        image_height=480,
        workspace_z_m=0.22,
    )
    world_objects = mgr.transform_detections(det_result, on_workspace_plane=True)
    assert len(world_objects) >= 1
    target = world_objects[0]["robot_base_position"]
    assert math.isclose(target["x"], 0.18, abs_tol=0.005)
    assert math.isclose(target["y"], 0.0, abs_tol=0.005)
    assert target["z"] == 0.22

    # Solve Part 4 IK for the detected world target
    model = load_urdf(RobotConfig.from_env().urdf_path)
    fk_engine = ForwardKinematicsEngine(model)
    ik_solver = InverseKinematicsSolver(fk_engine)
    ik_res = ik_solver.solve_position([target["x"], target["y"], target["z"]])
    assert ik_res.converged is True

    # Verify with Part 3 FK
    fk_pose = fk_engine.calculate_link_transform("gripper_base_link", ik_res.joint_positions)
    err = math.dist([fk_pose.x, fk_pose.y, fk_pose.z], [target["x"], target["y"], target["z"]])
    assert err < 0.005
