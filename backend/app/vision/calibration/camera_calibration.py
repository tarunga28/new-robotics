"""Thread-safe CalibrationManager coordinating intrinsic, planar, and pixel-to-world workflows."""

from __future__ import annotations

import threading
from typing import Any

import numpy as np

from app.vision.calibration.calibration_config import CalibrationConfig
from app.vision.calibration.calibration_errors import NotCalibratedError
from app.vision.calibration.calibration_storage import (
    load_calibration_bundle,
    save_calibration_bundle,
)
from app.vision.calibration.calibration_types import CalibrationBundle, WorldCoordinateResult
from app.vision.calibration.calibration_validator import validate_calibration_bundle
from app.vision.calibration.intrinsic_calibration import calibrate_intrinsics
from app.vision.calibration.pixel_to_world import (
    pixel_to_robot_base,
    transform_detections,
    workspace_to_pixel,
)
from app.vision.calibration.planar_calibration import calibrate_workspace_plane
from app.vision.detection.detection_types import DetectionResult


class CalibrationManager:
    """Central manager for camera intrinsic & planar workspace calibration."""

    def __init__(self, config: CalibrationConfig | None = None) -> None:
        self._config = config or CalibrationConfig()
        self._lock = threading.RLock()
        self._bundle = CalibrationBundle(version=self._config.calibration_version)

    @property
    def bundle(self) -> CalibrationBundle:
        with self._lock:
            return self._bundle

    def calibrate_intrinsic(
        self,
        object_points_list: list[np.ndarray],
        image_points_list: list[np.ndarray],
        image_size: tuple[int, int],
        *,
        pattern_cols: int,
        pattern_rows: int,
        square_size_m: float,
    ) -> CalibrationBundle:
        intrinsic = calibrate_intrinsics(
            object_points_list,
            image_points_list,
            image_size,
            pattern_cols=pattern_cols,
            pattern_rows=pattern_rows,
            square_size_m=square_size_m,
            config=self._config,
        )
        with self._lock:
            self._bundle = CalibrationBundle(
                intrinsic=intrinsic,
                planar=self._bundle.planar,
                version=self._config.calibration_version,
            )
            return self._bundle

    def calibrate_planar(
        self,
        pixel_points: list[tuple[float, float]],
        world_points: list[tuple[float, float]],
        *,
        image_width: int,
        image_height: int,
        workspace_z_m: float = 0.0,
        operates_on_undistorted: bool = False,
    ) -> CalibrationBundle:
        planar = calibrate_workspace_plane(
            pixel_points,
            world_points,
            image_width=image_width,
            image_height=image_height,
            workspace_z_m=workspace_z_m,
            operates_on_undistorted=operates_on_undistorted,
            config=self._config,
        )
        with self._lock:
            self._bundle = CalibrationBundle(
                intrinsic=self._bundle.intrinsic,
                planar=planar,
                version=self._config.calibration_version,
            )
            return self._bundle

    def pixel_to_world(
        self, u: float, v: float, *, on_workspace_plane: bool = True
    ) -> WorldCoordinateResult:
        with self._lock:
            if self._bundle.planar is None:
                raise NotCalibratedError(
                    "Workspace plane is not calibrated. Run planar calibration first."
                )
            return pixel_to_robot_base(
                u,
                v,
                self._bundle.planar,
                on_workspace_plane=on_workspace_plane,
                intrinsic=self._bundle.intrinsic,
            )

    def world_to_pixel(self, x: float, y: float) -> tuple[float, float]:
        with self._lock:
            if self._bundle.planar is None:
                raise NotCalibratedError("Workspace plane is not calibrated.")
            return workspace_to_pixel(x, y, self._bundle.planar)

    def transform_detections(
        self, detection_result: DetectionResult, *, on_workspace_plane: bool = True
    ) -> list[dict[str, Any]]:
        with self._lock:
            if self._bundle.planar is None:
                raise NotCalibratedError("Workspace plane is not calibrated.")
            return transform_detections(
                detection_result,
                self._bundle.planar,
                on_workspace_plane=on_workspace_plane,
                intrinsic=self._bundle.intrinsic,
            )

    def validate(self) -> dict[str, Any]:
        with self._lock:
            return validate_calibration_bundle(self._bundle, self._config)

    def save(self) -> str:
        with self._lock:
            path = save_calibration_bundle(self._bundle, self._config.storage_path)
            return str(path)

    def load(self) -> CalibrationBundle:
        loaded = load_calibration_bundle(self._config.storage_path)
        with self._lock:
            self._bundle = loaded
            return self._bundle

    def reset(self) -> CalibrationBundle:
        with self._lock:
            self._bundle = CalibrationBundle(version=self._config.calibration_version)
            return self._bundle


shared_calibration_manager = CalibrationManager()
