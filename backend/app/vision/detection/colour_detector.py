"""Configurable HSV colour-based object detector with red hue wraparound support."""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.detection.contour_detector import analyze_contour, extract_external_contours
from app.vision.detection.detection_config import DetectionConfig
from app.vision.detection.detection_types import DetectedObject
from app.vision.detection.preprocessing import (
    apply_gaussian_blur,
    bgr_to_hsv,
    morphological_close,
    morphological_open,
)


class ColourDetector:
    """Detects objects via configurable HSV colour masks and external contour analysis."""

    def detect_objects(self, frame: np.ndarray, config: DetectionConfig) -> list[DetectedObject]:
        blurred = apply_gaussian_blur(frame, config.blur_kernel)
        hsv = bgr_to_hsv(blurred)
        img_h, img_w = frame.shape[:2]

        active_ranges = config.get_active_colour_ranges()
        raw_objects: list[DetectedObject] = []

        for colour_label, ranges in active_ranges.items():
            combined_mask = np.zeros((img_h, img_w), dtype=np.uint8)
            for hsv_range in ranges:
                lower = np.array(hsv_range.lower, dtype=np.uint8)
                upper = np.array(hsv_range.upper, dtype=np.uint8)
                mask = cv2.inRange(hsv, lower, upper)
                combined_mask = cv2.bitwise_or(combined_mask, mask)

            if config.morph_kernel > 1:
                combined_mask = morphological_open(combined_mask, config.morph_kernel)
                combined_mask = morphological_close(combined_mask, config.morph_kernel)

            for contour in extract_external_contours(combined_mask):
                obj = analyze_contour(
                    contour,
                    img_w,
                    img_h,
                    label=colour_label,
                    detector_name="opencv_hsv_colour",
                )
                if obj is not None:
                    raw_objects.append(obj)

        return raw_objects
