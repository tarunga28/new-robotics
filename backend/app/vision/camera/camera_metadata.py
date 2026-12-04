"""Metadata and captured frame data structures for VISION-X vision."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class FrameMetadata:
    """Metadata describing a captured image frame."""

    width: int
    height: int
    channels: int
    color_space: str  # "BGR", "RGB", or "GRAY"
    source_type: str
    is_simulated: bool
    fps: float
    timestamp: float
    frame_number: int
    image_format: str
    status: str = "ok"

    def to_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "channels": self.channels,
            "color_space": self.color_space,
            "source_type": self.source_type,
            "is_simulated": self.is_simulated,
            "fps": self.fps,
            "timestamp": self.timestamp,
            "frame_number": self.frame_number,
            "image_format": self.image_format,
            "status": self.status,
        }


@dataclass(frozen=True)
class CapturedFrame:
    """A validated image array paired with its FrameMetadata."""

    frame: np.ndarray
    metadata: FrameMetadata
