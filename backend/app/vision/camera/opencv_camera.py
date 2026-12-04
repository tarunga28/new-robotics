"""USB camera adapter using OpenCV VideoCapture."""

from __future__ import annotations

import time
from typing import Any

import cv2

from app.vision.camera.camera_config import CameraConfig
from app.vision.camera.camera_errors import CameraDisconnectedError, CameraNotFoundError
from app.vision.camera.camera_interface import CameraInterface
from app.vision.camera.camera_metadata import CapturedFrame, FrameMetadata
from app.vision.camera.frame_validator import validate_frame


class OpenCVCameraSource(CameraInterface):
    """Real USB/V4L2 camera adapter via OpenCV VideoCapture."""

    def __init__(self, config: CameraConfig) -> None:
        self._config = config
        self._cap: cv2.VideoCapture | None = None
        self._running = False
        self._frame_count = 0
        self._last_metadata: FrameMetadata | None = None

    def initialize(self) -> None:
        cap = cv2.VideoCapture(self._config.device_index)
        if not cap.isOpened():
            cap.release()
            raise CameraNotFoundError(
                f"USB camera at device index {self._config.device_index} could not be opened."
            )
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._config.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._config.height)
        cap.set(cv2.CAP_PROP_FPS, self._config.fps)
        self._cap = cap
        self._frame_count = 0

    def start(self) -> None:
        if self._cap is None:
            self.initialize()
        self._running = True

    def read_frame(self) -> CapturedFrame:
        if self._cap is None or not self._cap.isOpened():
            raise CameraDisconnectedError("USB camera is not connected.")
        ok, frame = self._cap.read()
        if not ok or frame is None:
            raise CameraDisconnectedError("USB camera disconnected or returned an empty frame.")
        h, w, c = validate_frame(frame)
        self._frame_count += 1
        meta = FrameMetadata(
            width=w,
            height=h,
            channels=c,
            color_space="BGR" if c == 3 else "GRAY",
            source_type="usb",
            is_simulated=False,
            fps=float(self._cap.get(cv2.CAP_PROP_FPS)) or self._config.fps,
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
            "source_type": "usb",
            "is_simulated": False,
            "initialized": self._cap is not None and self._cap.isOpened(),
            "running": self._running,
            "frames_captured": self._frame_count,
        }

    def get_metadata(self) -> FrameMetadata | None:
        return self._last_metadata

    def stop(self) -> None:
        self._running = False

    def release(self) -> None:
        self._running = False
        if self._cap is not None:
            self._cap.release()
            self._cap = None
