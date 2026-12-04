"""Image-moment centroid calculation with safe degenerate contour handling."""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.detection.detection_types import PixelPoint


def compute_centroid(contour: np.ndarray) -> PixelPoint | None:
    """Compute (cx, cy) centroid from image moments, returning None for degenerate contours."""
    if contour is None or len(contour) < 3:
        return None
    moments = cv2.moments(contour)
    m00 = float(moments.get("m00", 0.0))
    if abs(m00) <= 1e-9:
        return None
    cx = float(moments["m10"]) / m00
    cy = float(moments["m01"]) / m00
    return PixelPoint(x=cx, y=cy)
