"""Typed data structures for VISION-X camera calibration and coordinate conversion."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IntrinsicCalibrationData:
    """Camera intrinsic matrix and distortion coefficients."""

    camera_matrix: tuple[tuple[float, float, float], ...]
    dist_coeffs: tuple[float, ...]
    image_width: int
    image_height: int
    pattern_cols: int
    pattern_rows: int
    square_size_m: float
    view_count: int
    reprojection_error_px: float
    timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "camera_matrix": [list(row) for row in self.camera_matrix],
            "dist_coeffs": list(self.dist_coeffs),
            "image_width": self.image_width,
            "image_height": self.image_height,
            "pattern_size": [self.pattern_cols, self.pattern_rows],
            "square_size_m": self.square_size_m,
            "view_count": self.view_count,
            "reprojection_error_px": self.reprojection_error_px,
            "timestamp": self.timestamp,
        }


@dataclass(frozen=True)
class PlanarCalibrationData:
    """Planar workspace homography mapping image pixels (u, v) to robot-base (X, Y) metres."""

    homography: tuple[tuple[float, float, float], ...]
    inverse_homography: tuple[tuple[float, float, float], ...]
    image_width: int
    image_height: int
    workspace_z_m: float
    point_count: int
    inlier_count: int
    inlier_ratio: float
    mean_reprojection_error_m: float
    rmse_m: float
    condition_number: float
    operates_on_undistorted: bool
    timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "homography": [list(row) for row in self.homography],
            "inverse_homography": [list(row) for row in self.inverse_homography],
            "image_width": self.image_width,
            "image_height": self.image_height,
            "workspace_z_m": self.workspace_z_m,
            "point_count": self.point_count,
            "inlier_count": self.inlier_count,
            "inlier_ratio": self.inlier_ratio,
            "mean_reprojection_error_m": self.mean_reprojection_error_m,
            "rmse_m": self.rmse_m,
            "condition_number": self.condition_number,
            "operates_on_undistorted": self.operates_on_undistorted,
            "timestamp": self.timestamp,
        }


@dataclass(frozen=True)
class CalibrationBundle:
    """Persistent bundle holding intrinsic and/or planar workspace calibration."""

    intrinsic: IntrinsicCalibrationData | None = None
    planar: PlanarCalibrationData | None = None
    version: str = "1.0.0"
    coordinate_frame: str = "robot_base"
    units: str = "metres"

    @property
    def is_calibrated(self) -> bool:
        return self.planar is not None

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "coordinate_frame": self.coordinate_frame,
            "units": self.units,
            "is_calibrated": self.is_calibrated,
            "intrinsic": self.intrinsic.to_dict() if self.intrinsic is not None else None,
            "planar": self.planar.to_dict() if self.planar is not None else None,
        }


@dataclass(frozen=True)
class WorldCoordinateResult:
    """Result of converting a pixel coordinate into the robot_base frame."""

    u: float
    v: float
    x: float
    y: float
    z: float | None
    coordinate_frame: str
    calibration_status: str
    depth_known: bool
    depth_note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "pixel": {"u": self.u, "v": self.v},
            "robot_base_position": {"x": self.x, "y": self.y, "z": self.z},
            "coordinate_frame": self.coordinate_frame,
            "units": "metres",
            "calibration_status": self.calibration_status,
            "depth_known": self.depth_known,
            "depth_note": self.depth_note,
        }
