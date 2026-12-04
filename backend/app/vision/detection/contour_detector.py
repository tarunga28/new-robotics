"""Contour extraction and geometric analysis."""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.detection.bounding_box import compute_bounding_box, compute_rotated_rect_angle
from app.vision.detection.centroid import compute_centroid
from app.vision.detection.detection_types import DetectedObject
from app.vision.detection.shape_classifier import classify_shape


def extract_external_contours(binary_mask: np.ndarray) -> list[np.ndarray]:
    """Extract only external contours so nested holes are not treated as separate objects."""
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return list(contours)


def analyze_contour(
    contour: np.ndarray,
    img_width: int,
    img_height: int,
    *,
    label: str,
    detector_name: str,
) -> DetectedObject | None:
    """Convert a single contour into a validated DetectedObject or None if degenerate."""
    area = float(cv2.contourArea(contour))
    if area <= 1e-6:
        return None
    bbox = compute_bounding_box(contour, img_width, img_height)
    centroid = compute_centroid(contour)
    if bbox is None or centroid is None:
        return None

    hull = cv2.convexHull(contour)
    hull_area = float(cv2.contourArea(hull))
    solidity = (area / hull_area) if hull_area > 1e-6 else 0.0
    aspect_ratio = float(bbox.width) / float(bbox.height) if bbox.height > 0 else 0.0

    return DetectedObject(
        object_id="pending",
        label=label,
        shape=classify_shape(contour),
        bounding_box=bbox,
        center_pixel=centroid,
        area_pixels=area,
        orientation_degrees=compute_rotated_rect_angle(contour),
        aspect_ratio=aspect_ratio,
        solidity=solidity,
        detector=detector_name,
        score=None,
    )
