"""Approximate geometric shape classification from OpenCV contours."""

from __future__ import annotations

import math

import cv2
import numpy as np


def classify_shape(contour: np.ndarray) -> str:
    """Classify a contour into triangle, square, rectangle, circle, polygon, or unknown."""
    if contour is None or len(contour) < 3:
        return "unknown"
    area = float(cv2.contourArea(contour))
    perimeter = float(cv2.arcLength(contour, True))
    if area <= 1e-6 or perimeter <= 1e-6:
        return "unknown"

    approx = cv2.approxPolyDP(contour, 0.03 * perimeter, True)
    vertices = len(approx)

    if vertices == 3:
        return "triangle"
    if vertices == 4:
        _, _, w, h = cv2.boundingRect(approx)
        aspect = float(w) / float(h) if h > 0 else 0.0
        if 0.88 <= aspect <= 1.12:
            return "square"
        return "rectangle"

    circularity = (4.0 * math.pi * area) / (perimeter * perimeter)
    if circularity >= 0.80:
        return "circle"
    if vertices >= 5:
        return "polygon"
    return "unknown"
