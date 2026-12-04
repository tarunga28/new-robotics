"""Deterministic synthetic test camera source (explicitly marked is_simulated=True)."""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from app.vision.camera.camera_config import CameraConfig
from app.vision.camera.camera_errors import CameraDisconnectedError, CameraInitError
from app.vision.camera.camera_interface import CameraInterface
from app.vision.camera.camera_metadata import CapturedFrame, FrameMetadata
from app.vision.camera.frame_validator import validate_frame


class TestCameraSource(CameraInterface):
    """Deterministic BGR image generator for hardware-independent development and testing."""

    def __init__(self, config: CameraConfig) -> None:
        self._config = config
        self._initialized = False
        self._running = False
        self._frame_count = 0
        self._last_metadata: FrameMetadata | None = None

    def initialize(self) -> None:
        if self._config.width <= 0 or self._config.height <= 0:
            raise CameraInitError("Test camera width and height must be positive.")
        self._initialized = True
        self._frame_count = 0

    def start(self) -> None:
        if not self._initialized:
            self.initialize()
        self._running = True

    def _generate_frame(self) -> CapturedFrame:
        if not self._initialized:
            raise CameraDisconnectedError("TestCameraSource is not initialized.")
        self._frame_count += 1
        h, w = self._config.height, self._config.width
        # Deterministic BGR gradient pattern with frame-dependent intensity shift
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        frame[:, :, 0] = (self._frame_count * 7) % 256  # B
        frame[:, :, 1] = np.linspace(0, 255, w, dtype=np.uint8)[None, :]  # G
        frame[:, :, 2] = np.linspace(0, 255, h, dtype=np.uint8)[:, None]  # R
        validate_frame(frame, expected_width=w, expected_height=h, expected_channels=3)

        meta = FrameMetadata(
            width=w,
            height=h,
            channels=3,
            color_space="BGR",
            source_type="test",
            is_simulated=True,
            fps=self._config.fps,
            timestamp=time.time(),
            frame_number=self._frame_count,
            image_format=self._config.image_format,
            status="ok",
        )
        self._last_metadata = meta
        return CapturedFrame(frame=frame, metadata=meta)

    def read_frame(self) -> CapturedFrame:
        return self._generate_frame()

    def capture_image(self) -> CapturedFrame:
        return self._generate_frame()

    def get_status(self) -> dict[str, Any]:
        return {
            "source_type": "test",
            "is_simulated": True,
            "initialized": self._initialized,
            "running": self._running,
            "frames_captured": self._frame_count,
        }

    def get_metadata(self) -> FrameMetadata | None:
        return self._last_metadata

    def stop(self) -> None:
        self._running = False

    def release(self) -> None:
        self._running = False
        self._initialized = False
