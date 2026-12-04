"""Thread-safe CameraManager handling lifecycle, buffering, storage, and shutdown."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from app.vision.camera.camera_config import SUPPORTED_IMAGE_FORMATS, CameraConfig
from app.vision.camera.camera_errors import CameraInitError
from app.vision.camera.camera_interface import CameraInterface
from app.vision.camera.camera_metadata import CapturedFrame
from app.vision.camera.frame_capture import FrameCaptureService
from app.vision.camera.image_source import create_camera_source


class CameraManager:
    """High-level lifecycle manager for VISION-X camera sources."""

    def __init__(self, config: CameraConfig | None = None) -> None:
        self._config = config or CameraConfig.from_env()
        self._lock = threading.RLock()
        self._source: CameraInterface | None = None
        self._capture: FrameCaptureService | None = None
        self._storage: Any = None

    @property
    def config(self) -> CameraConfig:
        return self._config

    @property
    def storage(self) -> Any:
        if self._storage is None:
            from app.vision.image_storage import ImageStorage

            self._storage = ImageStorage(
                self._config.output_dir, max_stored_images=self._config.max_stored_images
            )
        return self._storage

    def initialize(self, config: CameraConfig | None = None, *, start_continuous: bool = False) -> dict[str, Any]:
        """Initialize (or re-initialize) the configured camera source safely."""
        with self._lock:
            self.release()
            if config is not None:
                from app.vision.image_storage import ImageStorage

                self._config = config
                self._storage = ImageStorage(
                    self._config.output_dir, max_stored_images=self._config.max_stored_images
                )
            source = create_camera_source(self._config)
            source.initialize()
            capture = FrameCaptureService(
                source, buffer_size=self._config.buffer_size, fps=self._config.fps
            )
            self._source = source
            self._capture = capture
            if start_continuous:
                capture.start_continuous()
            return self.get_status()

    def start(self) -> dict[str, Any]:
        with self._lock:
            if self._capture is None:
                raise CameraInitError("CameraManager is not initialized.")
            self._capture.start_continuous()
            return self.get_status()

    def capture_image(self, *, save: bool = False) -> tuple[CapturedFrame, Path | None]:
        with self._lock:
            if self._capture is None:
                raise CameraInitError("CameraManager is not initialized.")
            captured = self._capture.capture_single()
            saved_path = (
                self.storage.save_frame(captured.frame, self._config.image_format)
                if save
                else None
            )
            return captured, saved_path

    def get_latest_frame(self, timeout_s: float | None = None) -> CapturedFrame:
        with self._lock:
            if self._capture is None:
                raise CameraInitError("CameraManager is not initialized.")
            timeout = timeout_s if timeout_s is not None else self._config.capture_timeout_s
            return self._capture.get_latest_frame(timeout_s=timeout)

    def get_info(self) -> dict[str, Any]:
        with self._lock:
            return {
                "config": self._config.to_dict(),
                "source_type": self._config.source_type,
                "resolution": {"width": self._config.width, "height": self._config.height},
                "configured_fps": self._config.fps,
                "supported_formats": sorted(SUPPORTED_IMAGE_FORMATS),
                "initialized": self._source is not None,
            }

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            if self._source is None or self._capture is None:
                return {
                    "initialized": False,
                    "running": False,
                    "source_type": self._config.source_type,
                    "is_simulated": self._config.source_type in ("test", "image_file", "video_file"),
                    "buffer_length": 0,
                    "last_error": None,
                }
            status = self._source.get_status()
            status["running"] = self._capture.is_running
            status["buffer_length"] = self._capture.buffer_length
            status["last_error"] = self._capture.last_error
            return status

    def stop(self) -> dict[str, Any]:
        with self._lock:
            if self._capture is not None:
                self._capture.stop()
            return self.get_status()

    def release(self) -> None:
        with self._lock:
            if self._capture is not None:
                try:
                    self._capture.stop()
                finally:
                    self._capture = None
            if self._source is not None:
                try:
                    self._source.release()
                finally:
                    self._source = None


shared_camera_manager = CameraManager()
