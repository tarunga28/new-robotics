"""Central configuration and HSV colour ranges for VISION-X object detection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.vision.detection.detection_errors import InvalidDetectionConfigError


@dataclass(frozen=True)
class HSVRange:
    """Inclusive OpenCV HSV bounds (H: 0–179, S: 0–255, V: 0–255)."""

    lower: tuple[int, int, int]
    upper: tuple[int, int, int]

    def validate(self) -> None:
        if len(self.lower) != 3 or len(self.upper) != 3:
            raise InvalidDetectionConfigError("HSV lower and upper bounds must have 3 values.")
        lo_h, lo_s, lo_v = self.lower
        hi_h, hi_s, hi_v = self.upper
        if not (0 <= lo_h <= hi_h <= 179 and 0 <= lo_s <= hi_s <= 255 and 0 <= lo_v <= hi_v <= 255):
            raise InvalidDetectionConfigError(
                f"Invalid HSV range: lower={self.lower}, upper={self.upper}."
            )


DEFAULT_COLOUR_RANGES: dict[str, tuple[HSVRange, ...]] = {
    # Red wraps around H=0 / H=179 in OpenCV HSV
    "red": (
        HSVRange((0, 100, 70), (10, 255, 255)),
        HSVRange((170, 100, 70), (179, 255, 255)),
    ),
    "green": (HSVRange((35, 80, 60), (85, 255, 255)),),
    "blue": (HSVRange((95, 80, 60), (135, 255, 255)),),
    "yellow": (HSVRange((18, 100, 80), (34, 255, 255)),),
}

SUPPORTED_SHAPE_CLASSES: tuple[str, ...] = (
    "circle",
    "rectangle",
    "square",
    "triangle",
    "polygon",
    "unknown",
)
SUPPORTED_DETECTION_METHODS: tuple[str, ...] = ("colour", "contour")


@dataclass(frozen=True)
class DetectionConfig:
    """Configurable parameters for the OpenCV object detection engine."""

    method: str = "colour"
    enabled_colours: tuple[str, ...] = ("red", "green", "blue", "yellow")
    custom_colour_ranges: dict[str, tuple[HSVRange, ...]] = field(default_factory=dict)
    min_area_pixels: float = 150.0
    max_area_pixels: float = 500_000.0
    min_width: int = 8
    min_height: int = 8
    blur_kernel: int = 5
    morph_kernel: int = 5
    max_detections: int = 25
    iou_suppression_threshold: float = 0.7

    def validate(self) -> None:
        if self.method not in SUPPORTED_DETECTION_METHODS:
            raise InvalidDetectionConfigError(
                f"Unsupported detection method '{self.method}'. "
                f"Supported: {', '.join(SUPPORTED_DETECTION_METHODS)}."
            )
        if self.min_area_pixels <= 0 or self.max_area_pixels < self.min_area_pixels:
            raise InvalidDetectionConfigError("Invalid min_area_pixels / max_area_pixels.")
        if self.min_width <= 0 or self.min_height <= 0:
            raise InvalidDetectionConfigError("min_width and min_height must be positive.")
        if self.blur_kernel < 1 or self.blur_kernel % 2 == 0:
            raise InvalidDetectionConfigError("blur_kernel must be a positive odd integer.")
        if self.morph_kernel < 1 or self.morph_kernel % 2 == 0:
            raise InvalidDetectionConfigError("morph_kernel must be a positive odd integer.")
        if self.max_detections <= 0:
            raise InvalidDetectionConfigError("max_detections must be positive.")
        if not (0.0 < self.iou_suppression_threshold <= 1.0):
            raise InvalidDetectionConfigError("iou_suppression_threshold must be in (0, 1].")
        for ranges in self.custom_colour_ranges.values():
            for rng in ranges:
                rng.validate()

    def get_active_colour_ranges(self) -> dict[str, tuple[HSVRange, ...]]:
        combined = dict(DEFAULT_COLOUR_RANGES)
        combined.update(self.custom_colour_ranges)
        active: dict[str, tuple[HSVRange, ...]] = {}
        for colour in self.enabled_colours:
            if colour not in combined:
                raise InvalidDetectionConfigError(f"Unknown colour class '{colour}'.")
            active[colour] = combined[colour]
        return active

    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "enabled_colours": list(self.enabled_colours),
            "min_area_pixels": self.min_area_pixels,
            "max_area_pixels": self.max_area_pixels,
            "min_width": self.min_width,
            "min_height": self.min_height,
            "blur_kernel": self.blur_kernel,
            "morph_kernel": self.morph_kernel,
            "max_detections": self.max_detections,
            "iou_suppression_threshold": self.iou_suppression_threshold,
        }
