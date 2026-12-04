"""Pixel-to-world and world-to-pixel coordinate conversion for VISION-X."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from app.vision.calibration.calibration_errors import (
    InvalidCalibrationDataError,
    ResolutionMismatchError,
)
from app.vision.calibration.calibration_types import (
    IntrinsicCalibrationData,
    PlanarCalibrationData,
    WorldCoordinateResult,
)
from app.vision.calibration.distortion_correction import undistort_point
from app.vision.detection.detection_types import DetectedObject, DetectionResult


def _validate_finite_pair(a: float, b: float, label: str) -> tuple[float, float]:
    if not (math.isfinite(float(a)) and math.isfinite(float(b))):
        raise InvalidCalibrationDataError(f"{label} must be finite numbers, got ({a}, {b}).")
    return (float(a), float(b))


def pixel_to_workspace(
    u: float,
    v: float,
    planar: PlanarCalibrationData,
    *,
    intrinsic: IntrinsicCalibrationData | None = None,
) -> tuple[float, float]:
    """Map image pixel (u, v) to robot_base workspace (X, Y) in metres."""
    u_val, v_val = _validate_finite_pair(u, v, "pixel")
    if planar.operates_on_undistorted and intrinsic is not None:
        u_val, v_val = undistort_point(u_val, v_val, intrinsic)

    H = np.array(planar.homography, dtype=np.float64)
    vec = H @ np.array([u_val, v_val, 1.0], dtype=np.float64)
    if abs(float(vec[2])) <= 1e-12:
        raise InvalidCalibrationDataError("Homogeneous scale factor is zero during projection.")
    return (float(vec[0] / vec[2]), float(vec[1] / vec[2]))


def workspace_to_pixel(
    x: float,
    y: float,
    planar: PlanarCalibrationData,
) -> tuple[float, float]:
    """Project robot_base workspace (X, Y) in metres back to image pixel (u, v)."""
    x_val, y_val = _validate_finite_pair(x, y, "workspace")
    H_inv = np.array(planar.inverse_homography, dtype=np.float64)
    vec = H_inv @ np.array([x_val, y_val, 1.0], dtype=np.float64)
    if abs(float(vec[2])) <= 1e-12:
        raise InvalidCalibrationDataError("Homogeneous scale factor is zero during inverse projection.")
    return (float(vec[0] / vec[2]), float(vec[1] / vec[2]))


def pixel_to_robot_base(
    u: float,
    v: float,
    planar: PlanarCalibrationData,
    *,
    on_workspace_plane: bool = True,
    intrinsic: IntrinsicCalibrationData | None = None,
) -> WorldCoordinateResult:
    """Convert pixel (u, v) to robot_base (X, Y, Z) with honest 3D monocular depth semantics."""
    x, y = pixel_to_workspace(u, v, planar, intrinsic=intrinsic)
    if on_workspace_plane:
        return WorldCoordinateResult(
            u=float(u),
            v=float(v),
            x=x,
            y=y,
            z=planar.workspace_z_m,
            coordinate_frame="robot_base",
            calibration_status="valid",
            depth_known=True,
            depth_note="Object assumed resting on calibrated planar workspace surface.",
        )
    return WorldCoordinateResult(
        u=float(u),
        v=float(v),
        x=x,
        y=y,
        z=None,
        coordinate_frame="robot_base",
        calibration_status="valid_xy_only",
        depth_known=False,
        depth_note="Monocular planar homography cannot determine arbitrary 3D Z off the workspace plane.",
    )


def transform_detection(
    obj: DetectedObject,
    planar: PlanarCalibrationData,
    image_width: int,
    image_height: int,
    *,
    on_workspace_plane: bool = True,
    intrinsic: IntrinsicCalibrationData | None = None,
) -> dict[str, Any]:
    """Transform a Part 8 DetectedObject centroid into robot_base coordinates."""
    if image_width != planar.image_width or image_height != planar.image_height:
        raise ResolutionMismatchError(
            f"Detection resolution {image_width}x{image_height} does not match "
            f"calibrated resolution {planar.image_width}x{planar.image_height}."
        )
    world = pixel_to_robot_base(
        obj.center_pixel.x,
        obj.center_pixel.y,
        planar,
        on_workspace_plane=on_workspace_plane,
        intrinsic=intrinsic,
    )
    return {
        "object_id": obj.object_id,
        "label": obj.label,
        "shape": obj.shape,
        "pixel_centroid": obj.center_pixel.to_dict(),
        "robot_base_position": {"x": world.x, "y": world.y, "z": world.z},
        "coordinate_frame": world.coordinate_frame,
        "calibration_status": world.calibration_status,
        "depth_known": world.depth_known,
        "depth_note": world.depth_note,
    }


def transform_detections(
    detection_result: DetectionResult,
    planar: PlanarCalibrationData,
    *,
    on_workspace_plane: bool = True,
    intrinsic: IntrinsicCalibrationData | None = None,
) -> list[dict[str, Any]]:
    """Transform all objects in a Part 8 DetectionResult into robot_base coordinates."""
    return [
        transform_detection(
            obj,
            planar,
            detection_result.image_width,
            detection_result.image_height,
            on_workspace_plane=on_workspace_plane,
            intrinsic=intrinsic,
        )
        for obj in detection_result.objects
    ]
