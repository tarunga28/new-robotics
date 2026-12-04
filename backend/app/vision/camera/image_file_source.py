"""Local image file source for repeatable offline OpenCV testing."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from app.vision.camera.camera_config import CameraConfig
from app.vision.camera.camera_errors import CameraInitError, CameraNotFoundError, InvalidFrameError
from app.vision.camera.camera_interface import CameraInterface
from app.vision.camera.camera_metadata import CapturedFrame, FrameMetadata
from app.vision.camera.frame_validator import validate_frame


class ImageFileSource(CameraInterface):
    """Loads a local image file and serves immutable copies as BGR frames."""

    def __init__(self, config: CameraConfig) -> None:
        self._config = config
        self._image: np.ndarray | None = None
        self._running = False
        self._frame_count = 0
        self._last_metadata: FrameMetadata | None = None

    def initialize(self) -> None:
        if not self._config.source_path:
            raise CameraInitError("ImageFileSource requires config.source_path.")
        path = Path(self._config.source_path)
        if not path.is_file():
            raise CameraNotFoundError(f"Image file not found: {path}")
        img = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if img is None:
            raise InvalidFrameError(f"Failed to decode image file (corrupted or unsupported): {path}")
        validate_frame(img)
        self._image = img
        self._frame_count = 0

    def start(self) -> None:
        if self._image is None:
            self.initialize()
        self._running = True

    def _serve(self) -> CapturedFrame:
        if self._image is None:
            raise CameraInitError("ImageFileSource is not initialized.")
        self._frame_count += 1
        frame_copy = self._image.copy()
        h, w, c = validate_frame(frame_copy)
        meta = FrameMetadata(
            width=w,
            height=h,
            channels=c,
            color_space="BGR" if c == 3 else "GRAY",
            source_type="image_file",
            is_simulated=True,
            fps=self._config.fps,
            timestamp=time.time(),
            frame_number=self._frame_count,
            image_format=self._config.image_format,
            status="ok",
        )
        self._last_metadata = meta
        return CapturedFrame(frame=frame_copy, metadata=meta)

    def read_frame(self) -> CapturedFrame:
        return self._serve()

    def capture_image(self) -> CapturedFrame:
        return self._serve()

    def get_status(self) -> dict[str, Any]:
        return {
            "source_type": "image_file",
            "is_simulated": True,
            "initialized": self._image is not None,
            "running": self._running,
            "frames_captured": self._frame_count,
        }

    def get_metadata(self) -> FrameMetadata | None:
        return self._last_metadata

    def stop(self) -> None:
        self._running = False

    def release(self) -> None:
        self._running = False
        self._image = None
