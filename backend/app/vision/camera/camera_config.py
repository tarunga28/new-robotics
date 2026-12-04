"""Configuration for VISION-X camera acquisition and image storage."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_SOURCE_TYPES: frozenset[str] = frozenset(
    {"test", "usb", "picamera", "video_file", "image_file"}
)
SUPPORTED_IMAGE_FORMATS: frozenset[str] = frozenset({"jpg", "jpeg", "png", "bmp"})


def _default_output_dir() -> Path:
    return Path(__file__).resolve().parents[4] / "captures"


@dataclass(frozen=True)
class CameraConfig:
    """Central camera acquisition settings."""

    source_type: str = "test"
    device_index: int = 0
    source_path: str | None = None
    width: int = 640
    height: int = 480
    fps: float = 30.0
    image_format: str = "jpg"
    capture_timeout_s: float = 2.0
    buffer_size: int = 4
    output_dir: Path = _default_output_dir()
    max_stored_images: int = 50

    def to_dict(self) -> dict[str, object]:
        return {
            "source_type": self.source_type,
            "device_index": self.device_index,
            "source_path": self.source_path,
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "image_format": self.image_format,
            "capture_timeout_s": self.capture_timeout_s,
            "buffer_size": self.buffer_size,
            "output_dir": str(self.output_dir),
            "max_stored_images": self.max_stored_images,
        }

    @classmethod
    def from_env(cls) -> "CameraConfig":
        return cls(
            source_type=os.getenv("CAMERA_SOURCE_TYPE", "test").strip().lower(),
            device_index=int(os.getenv("CAMERA_DEVICE_INDEX", "0")),
            source_path=os.getenv("CAMERA_SOURCE_PATH") or None,
            width=int(os.getenv("CAMERA_WIDTH", "640")),
            height=int(os.getenv("CAMERA_HEIGHT", "480")),
            fps=float(os.getenv("CAMERA_FPS", "30.0")),
            image_format=os.getenv("CAMERA_IMAGE_FORMAT", "jpg").strip().lower(),
        )
