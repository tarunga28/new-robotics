"""Typed data structures for VISION-X object detection results.

Coordinate convention:
- Pixel coordinates use standard image coordinates: origin (0, 0) is top-left,
  X increases to the right, Y increases downward.
- Pixel coordinates are NOT physical robot XYZ coordinates.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BoundingBox:
    """Axis-aligned pixel bounding box (top-left origin)."""

    x: int
    y: int
    width: int
    height: int

    def to_dict(self) -> dict[str, int]:
        return {"x": self.x, "y": self.y, "width": self.width, "height": self.height}


@dataclass(frozen=True)
class PixelPoint:
    """2D image pixel coordinate."""

    x: float
    y: float

    def to_dict(self) -> dict[str, float]:
        return {"x": self.x, "y": self.y}


@dataclass(frozen=True)
class DetectedObject:
    """Structured representation of a single detected object in pixel space."""

    object_id: str
    label: str
    shape: str
    bounding_box: BoundingBox
    center_pixel: PixelPoint
    area_pixels: float
    orientation_degrees: float
    aspect_ratio: float
    solidity: float
    detector: str
    score: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "object_id": self.object_id,
            "label": self.label,
            "shape": self.shape,
            "bounding_box": self.bounding_box.to_dict(),
            "center_pixel": self.center_pixel.to_dict(),
            "area_pixels": self.area_pixels,
            "orientation_degrees": self.orientation_degrees,
            "aspect_ratio": self.aspect_ratio,
            "solidity": self.solidity,
            "detector": self.detector,
            "score": self.score,
        }


@dataclass(frozen=True)
class DetectionResult:
    """Complete output from running object detection on a single frame."""

    objects: tuple[DetectedObject, ...]
    image_width: int
    image_height: int
    detector_method: str
    processing_time_ms: float
    source_is_simulated: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "object_count": len(self.objects),
            "objects": [obj.to_dict() for obj in self.objects],
            "image_width": self.image_width,
            "image_height": self.image_height,
            "coordinate_convention": "top_left_pixel_xy",
            "detector_method": self.detector_method,
            "processing_time_ms": self.processing_time_ms,
            "source_is_simulated": self.source_is_simulated,
        }
