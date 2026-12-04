"""Reprojection error and residual calculation utilities."""

from __future__ import annotations

import numpy as np


def compute_homography_errors(
    H: np.ndarray,
    pixel_points: np.ndarray,
    world_points: np.ndarray,
) -> tuple[float, float, list[float]]:
    """Compute (mean_error_m, rmse_m, per_point_errors_m) for a planar homography."""
    n = len(pixel_points)
    homog_px = np.hstack([pixel_points, np.ones((n, 1), dtype=np.float64)])
    projected = (H @ homog_px.T).T
    w = projected[:, 2:3]
    pred_xy = projected[:, :2] / w
    diffs = np.linalg.norm(pred_xy - world_points, axis=1)
    per_point = [float(d) for d in diffs]
    mean_err = float(np.mean(diffs))
    rmse = float(np.sqrt(np.mean(diffs ** 2)))
    return (mean_err, rmse, per_point)
