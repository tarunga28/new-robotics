"""Image and pixel-coordinate lens distortion correction."""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.calibration.calibration_errors import ResolutionMismatchError
from app.vision.calibration.calibration_types import IntrinsicCalibrationData


def undistort_image(frame: np.ndarray, intrinsic: IntrinsicCalibrationData) -> np.ndarray:
    """Return an undistorted copy of `frame` without mutating the original."""
    h, w = frame.shape[:2]
    if w != intrinsic.image_width or h != intrinsic.image_height:
        raise ResolutionMismatchError(
            f"Frame resolution {w}x{h} does not match intrinsic calibration "
            f"{intrinsic.image_width}x{intrinsic.image_height}."
        )
    K = np.array(intrinsic.camera_matrix, dtype=np.float64)
    dist = np.array(intrinsic.dist_coeffs, dtype=np.float64)
    return cv2.undistort(frame.copy(), K, dist)


def undistort_point(
    u: float, v: float, intrinsic: IntrinsicCalibrationData
) -> tuple[float, float]:
    """Undistort a single pixel coordinate (u, v) back into pixel space with P=K."""
    K = np.array(intrinsic.camera_matrix, dtype=np.float64)
    dist = np.array(intrinsic.dist_coeffs, dtype=np.float64)
    pt = np.array([[[float(u), float(v)]]], dtype=np.float64)
    undist = cv2.undistortPoints(pt, K, dist, P=K)
    return (float(undist[0, 0, 0]), float(undist[0, 0, 1]))
