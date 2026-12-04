"""Workspace plane calibration coordinating homography estimation."""

from __future__ import annotations

from datetime import datetime, timezone

from app.vision.calibration.calibration_config import CalibrationConfig
from app.vision.calibration.calibration_errors import InvalidCalibrationDataError
from app.vision.calibration.calibration_types import PlanarCalibrationData
from app.vision.calibration.homography import estimate_homography


def calibrate_workspace_plane(
    pixel_points: list[tuple[float, float]],
    world_points: list[tuple[float, float]],
    *,
    image_width: int,
    image_height: int,
    workspace_z_m: float = 0.0,
    operates_on_undistorted: bool = False,
    ransac_threshold_m: float = 0.005,
    config: CalibrationConfig = CalibrationConfig(),
) -> PlanarCalibrationData:
    """Calibrate planar homography from image pixels to robot_base (X, Y) metres."""
    if image_width <= 0 or image_height <= 0:
        raise InvalidCalibrationDataError(
            f"Invalid calibration image resolution: {image_width}x{image_height}."
        )

    H, H_inv, inlier_count, inlier_ratio, mean_err, rmse, cond = estimate_homography(
        pixel_points,
        world_points,
        ransac_threshold_m=ransac_threshold_m,
        config=config,
    )

    return PlanarCalibrationData(
        homography=tuple(tuple(float(v) for v in row) for row in H),
        inverse_homography=tuple(tuple(float(v) for v in row) for row in H_inv),
        image_width=int(image_width),
        image_height=int(image_height),
        workspace_z_m=float(workspace_z_m),
        point_count=len(pixel_points),
        inlier_count=inlier_count,
        inlier_ratio=inlier_ratio,
        mean_reprojection_error_m=mean_err,
        rmse_m=rmse,
        condition_number=cond,
        operates_on_undistorted=operates_on_undistorted,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
