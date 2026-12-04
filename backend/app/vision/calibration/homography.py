"""Planar homography estimation with RANSAC outlier rejection and conditioning checks."""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.calibration.calibration_config import CalibrationConfig
from app.vision.calibration.calibration_errors import (
    CalibrationValidationError,
    InvalidCalibrationDataError,
)
from app.vision.calibration.reprojection import compute_homography_errors


def _are_points_collinear(points: np.ndarray, tol: float = 1e-6) -> bool:
    """Return True if all 2D points are nearly collinear (rank < 2)."""
    centered = points - np.mean(points, axis=0)
    _, s, _ = np.linalg.svd(centered, full_matrices=False)
    return len(s) < 2 or float(s[1]) <= tol * max(1.0, float(s[0]))


def estimate_homography(
    pixel_points: list[tuple[float, float]],
    world_points: list[tuple[float, float]],
    *,
    ransac_threshold_m: float = 0.005,
    config: CalibrationConfig = CalibrationConfig(),
) -> tuple[np.ndarray, np.ndarray, int, float, float, float, float]:
    """Estimate H mapping pixels (u, v) -> robot-base (X, Y).

    Returns (H, H_inv, inlier_count, inlier_ratio, mean_err_m, rmse_m, cond_number).
    """
    if len(pixel_points) != len(world_points):
        raise InvalidCalibrationDataError("pixel_points and world_points must have equal length.")
    if len(pixel_points) < config.min_planar_points:
        raise InvalidCalibrationDataError(
            f"At least {config.min_planar_points} correspondences are required, got {len(pixel_points)}."
        )

    px = np.asarray(pixel_points, dtype=np.float64)
    wd = np.asarray(world_points, dtype=np.float64)
    if px.ndim != 2 or px.shape[1] != 2 or wd.ndim != 2 or wd.shape[1] != 2:
        raise InvalidCalibrationDataError("Correspondences must be 2D (x, y) pairs.")
    if not (np.all(np.isfinite(px)) and np.all(np.isfinite(wd))):
        raise InvalidCalibrationDataError("Correspondences contain non-finite values.")
    if _are_points_collinear(px) or _are_points_collinear(wd):
        raise CalibrationValidationError("Calibration points are collinear or degenerate.")

    H, mask = cv2.findHomography(px, wd, method=cv2.RANSAC, ransacReprojThreshold=ransac_threshold_m)
    if H is None or not np.all(np.isfinite(H)):
        raise CalibrationValidationError("OpenCV failed to estimate a valid homography matrix.")

    det = float(np.linalg.det(H))
    if abs(det) <= 1e-12:
        raise CalibrationValidationError("Estimated homography matrix is singular.")

    cond = float(np.linalg.cond(H))
    if not np.isfinite(cond) or cond > config.max_condition_number:
        raise CalibrationValidationError(
            f"Homography is ill-conditioned (cond={cond:.2e} > {config.max_condition_number:.2e})."
        )

    H_inv = np.linalg.inv(H)
    inlier_mask = mask.ravel().astype(bool) if mask is not None else np.ones(len(px), dtype=bool)
    inlier_count = int(np.sum(inlier_mask))
    inlier_ratio = inlier_count / float(len(px))

    if inlier_ratio < config.min_inlier_ratio:
        raise CalibrationValidationError(
            f"Homography inlier ratio {inlier_ratio:.2f} is below minimum {config.min_inlier_ratio:.2f}."
        )

    # Compute error on inliers
    mean_err, rmse, _ = compute_homography_errors(H, px[inlier_mask], wd[inlier_mask])
    if rmse > config.max_planar_rmse_m:
        raise CalibrationValidationError(
            f"Planar calibration RMSE {rmse:.5f}m exceeds threshold {config.max_planar_rmse_m:.5f}m."
        )

    return (H, H_inv, inlier_count, inlier_ratio, mean_err, rmse, cond)
