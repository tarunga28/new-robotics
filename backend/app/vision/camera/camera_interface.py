"""Abstract camera interface for all VISION-X image acquisition sources."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.vision.camera.camera_metadata import CapturedFrame, FrameMetadata


class CameraInterface(ABC):
    """Common interface implemented by all camera adapters (test, USB, Pi, file, video)."""

    @abstractmethod
    def initialize(self) -> None:
        """Open and configure the camera source."""

    @abstractmethod
    def start(self) -> None:
        """Begin active frame acquisition."""

    @abstractmethod
    def read_frame(self) -> CapturedFrame:
        """Read the next validated frame and its metadata."""

    @abstractmethod
    def capture_image(self) -> CapturedFrame:
        """Capture a single validated image frame."""

    @abstractmethod
    def get_status(self) -> dict[str, Any]:
        """Return current source connection and acquisition status."""

    @abstractmethod
    def get_metadata(self) -> FrameMetadata | None:
        """Return metadata of the most recent frame, or None if no frame captured yet."""

    @abstractmethod
    def stop(self) -> None:
        """Stop active acquisition without necessarily destroying configuration."""

    @abstractmethod
    def release(self) -> None:
        """Release all underlying camera/file resources safely."""
