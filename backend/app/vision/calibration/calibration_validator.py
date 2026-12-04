"""Validation of stored and newly computed calibration bundles."""

from __future__ import annotations

from typing import Any

import numpy as np

from app.vision.calibration.calibration_config import CalibrationConfig
from app.vision.calibration.calibration_types import CalibrationBundle


def validate_calibration_bundle(
    bundle: CalibrationBundle,
    config: CalibrationConfig = CalibrationConfig(),
) -> dict[str, Any]:
    """Validate intrinsic and planar calibration matrices, conditioning, and quality metrics."""
    errors: list[str] = []
    warnings: list[str] = []

    if bundle.intrinsic is None and bundle.planar is None:
        errors.append("No intrinsic or planar calibration is loaded.")
    if bundle.intrinsic is not None:
        K = np.array(bundle.intrinsic.camera_matrix, dtype=np.float64)
        if K.shape != (3, 3) or not np.all(np.isfinite(K)):
            errors.append("Intrinsic camera_matrix must be a finite 3x3 matrix.")
        if bundle.intrinsic.reprojection_error_px > config.max_intrinsic_reprojection_error_px:
            errors.append("Intrinsic reprojection error exceeds configured threshold.")

    if bundle.planar is not None:
        H = np.array(bundle.planar.homography, dtype=np.float64)
        if H.shape != (3, 3) or not np.all(np.isfinite(H)):
            errors.append("Planar homography must be a finite 3x3 matrix.")
        elif abs(float(np.linalg.det(H))) <= 1e-12:
            errors.append("Planar homography is singular.")
        if bundle.planar.inlier_ratio < config.min_inlier_ratio:
            errors.append("Planar inlier_ratio is below configured minimum.")
        if bundle.planar.rmse_m > config.max_planar_rmse_m:
            errors.append("Planar RMSE exceeds configured threshold.")
    else:
        warnings.append("Workspace planar homography is not calibrated yet.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "version": bundle.version,
    }
