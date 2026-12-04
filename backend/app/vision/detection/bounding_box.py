"""Bounding box, rotated rectangle, and IoU utilities."""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.detection.detection_types import BoundingBox


def compute_bounding_box(contour: np.ndarray, img_width: int, img_height: int) -> BoundingBox | None:
    """Compute a validated axis-aligned bounding box clamped within image boundaries."""
    if contour is None or len(contour) < 3:
        return None
    x, y, w, h = cv2.boundingRect(contour)
    x0 = max(0, int(x))
    y0 = max(0, int(y))
    x1 = min(img_width, int(x + w))
    y1 = min(img_height, int(y + h))
    clamped_w = x1 - x0
    clamped_h = y1 - y0
    if clamped_w <= 0 or clamped_h <= 0:
        return None
    return BoundingBox(x=x0, y=y0, width=clamped_w, height=clamped_h)


def compute_rotated_rect_angle(contour: np.ndarray) -> float:
    """Return orientation angle in degrees from cv2.minAreaRect."""
    if contour is None or len(contour) < 3:
        return 0.0
    _, _, angle = cv2.minAreaRect(contour)
    return float(angle)


def compute_iou(a: BoundingBox, b: BoundingBox) -> float:
    """Compute Intersection-over-Union between two bounding boxes."""
    inter_x0 = max(a.x, b.x)
    inter_y0 = max(a.y, b.y)
    inter_x1 = min(a.x + a.width, b.x + b.width)
    inter_y1 = min(a.y + a.height, b.y + b.height)
    inter_w = max(0, inter_x1 - inter_x0)
    inter_h = max(0, inter_y1 - inter_y0)
    inter_area = inter_w * inter_h
    if inter_area == 0:
        return 0.0
    union_area = (a.width * a.height) + (b.width * b.height) - inter_area
    return inter_area / union_area if union_area > 0 else 0.0
