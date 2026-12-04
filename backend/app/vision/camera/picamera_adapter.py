"""Optional Raspberry Pi Camera adapter using Picamera2 when available."""

from __future__ import annotations

import time
from typing import Any

from app.vision.camera.camera_config import CameraConfig
from app.vision.camera.camera_errors import CameraDisconnectedError, CameraInitError
from app.vision.camera.camera_interface import CameraInterface
from app.vision.camera.camera_metadata import CapturedFrame, FrameMetadata
from app.vision.camera.frame_validator import validate_frame


class PiCameraAdapter(CameraInterface):
    """Raspberry Pi 5 Picamera2 adapter (lazily imports picamera2 so non-Pi hosts work)."""

    def __init__(self, config: CameraConfig) -> None:
        self._config = config
        self._picam: Any = None
        self._running = False
        self._frame_count = 0
        self._last_metadata: FrameMetadata | None = None

    def initialize(self) -> None:
        try:
            from picamera2 import Picamera2  # type: ignore[import-not-found]
        except ImportError as exc:
            raise CameraInitError(
                "Picamera2 is not installed in this environment (expected on non-Raspberry Pi hosts)."
            ) from exc

        try:
            picam = Picamera2()
            cfg = picam.create_preview_configuration(
                main={"size": (self._config.width, self._config.height), "format": "BGR888"}
            )
            picam.configure(cfg)
            self._picam = picam
            self._frame_count = 0
        except Exception as exc:
            raise CameraInitError(f"Failed to initialize Picamera2: {exc}") from exc

    def start(self) -> None:
        if self._picam is None:
            self.initialize()
        self._picam.start()
        self._running = True

    def read_frame(self) -> CapturedFrame:
        if self._picam is None:
            raise CameraDisconnectedError("Picamera2 is not initialized.")
        frame = self._picam.capture_array()
        h, w, c = validate_frame(frame)
        self._frame_count += 1
        meta = FrameMetadata(
            width=w,
            height=h,
            channels=c,
            color_space="BGR",
            source_type="picamera",
            is_simulated=False,
            fps=self._config.fps,
            timestamp=time.time(),
            frame_number=self._frame_count,
            image_format=self._config.image_format,
            status="ok",
        )
        self._last_metadata = meta
        return CapturedFrame(frame=frame, metadata=meta)

    def capture_image(self) -> CapturedFrame:
        return self.read_frame()

    def get_status(self) -> dict[str, Any]:
        return {
            "source_type": "picamera",
            "is_simulated": False,
            "initialized": self._picam is not None,
            "running": self._running,
            "frames_captured": self._frame_count,
        }

    def get_metadata(self) -> FrameMetadata | None:
        return self._last_metadata

    def stop(self) -> None:
        if self._picam is not None and self._running:
            self._picam.stop()
        self._running = False

    def release(self) -> None:
        self.stop()
        if self._picam is not None:
            self._picam.close()
            self._picam = None
