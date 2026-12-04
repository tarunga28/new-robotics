"""OpenCV camera intrinsic calibration from 3D-2D calibration board observations."""

from __future__ import annotations

from datetime import datetime, timezone

import cv2
import numpy as np

from app.vision.calibration.calibration_config import CalibrationConfig
from app.vision.calibration.calibration_errors import (
    CalibrationValidationError,
    InvalidCalibrationDataError,
)
from app.vision.calibration.calibration_types import IntrinsicCalibrationData


def generate_chessboard_object_points(
    cols: int, rows: int, square_size_m: float
) -> np.ndarray:
    """Generate planar 3D chessboard corner coordinates (Z=0) in metres."""
    if cols < 2 or rows < 2:
        raise InvalidCalibrationDataError("Calibration pattern must be at least 2x2.")
    if square_size_m <= 0.0:
        raise InvalidCalibrationDataError("square_size_m must be positive.")
    objp = np.zeros((rows * cols, 3), dtype=np.float32)
    objp[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * float(square_size_m)
    return objp


def calibrate_intrinsics(
    object_points_list: list[np.ndarray],
    image_points_list: list[np.ndarray],
    image_size: tuple[int, int],
    *,
    pattern_cols: int,
    pattern_rows: int,
    square_size_m: float,
    config: CalibrationConfig = CalibrationConfig(),
) -> IntrinsicCalibrationData:
    """Estimate camera matrix and distortion coefficients using cv2.calibrateCamera."""
    if len(object_points_list) != len(image_points_list):
        raise InvalidCalibrationDataError("object_points_list and image_points_list lengths differ.")
    if len(object_points_list) < config.min_intrinsic_views:
        raise InvalidCalibrationDataError(
            f"At least {config.min_intrinsic_views} calibration views are required, "
            f"got {len(object_points_list)}."
        )
    img_w, img_h = int(image_size[0]), int(image_size[1])
    if img_w <= 0 or img_h <= 0:
        raise InvalidCalibrationDataError(f"Invalid image size: {image_size}.")

    obj_pts = [np.asarray(p, dtype=np.float32).reshape(-1, 3) for p in object_points_list]
    img_pts = [np.asarray(p, dtype=np.float32).reshape(-1, 2) for p in image_points_list]

    for idx, (op, ip) in enumerate(zip(obj_pts, img_pts)):
        if len(op) != len(ip) or len(op) < 4:
            raise InvalidCalibrationDataError(f"View {idx} has mismatched or insufficient points.")
        if not (np.all(np.isfinite(op)) and np.all(np.isfinite(ip))):
            raise InvalidCalibrationDataError(f"View {idx} contains non-finite coordinates.")

    rms, camera_matrix, dist_coeffs, _, _ = cv2.calibrateCamera(
        obj_pts, img_pts, (img_w, img_h), None, None
    )

    if not (np.all(np.isfinite(camera_matrix)) and np.all(np.isfinite(dist_coeffs))):
        raise CalibrationValidationError("Intrinsic calibration produced non-finite parameters.")
    if float(rms) > config.max_intrinsic_reprojection_error_px:
        raise CalibrationValidationError(
            f"Intrinsic reprojection error {rms:.4f}px exceeds threshold "
            f"{config.max_intrinsic_reprojection_error_px:.4f}px."
        )

    cam_tuple = tuple(tuple(float(v) for v in row) for row in camera_matrix)
    dist_tuple = tuple(float(v) for v in dist_coeffs.ravel())

    return IntrinsicCalibrationData(
        camera_matrix=cam_tuple,
        dist_coeffs=dist_tuple,
        image_width=img_w,
        image_height=img_h,
        pattern_cols=pattern_cols,
        pattern_rows=pattern_rows,
        square_size_m=float(square_size_m),
        view_count=len(obj_pts),
        reprojection_error_px=float(rms),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
