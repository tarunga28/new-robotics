"""Image preprocessing functions for VISION-X object detection."""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.camera.camera_errors import InvalidFrameError
from app.vision.camera.frame_validator import validate_frame
from app.vision.detection.detection_errors import InvalidImageInputError


def _ensure_valid_bgr(frame: np.ndarray) -> np.ndarray:
    try:
        validate_frame(frame, expected_channels=3)
    except InvalidFrameError as exc:
        raise InvalidImageInputError(str(exc)) from exc
    return frame


def bgr_to_hsv(frame: np.ndarray) -> np.ndarray:
    """Convert a 3-channel BGR image to OpenCV HSV without modifying input."""
    _ensure_valid_bgr(frame)
    return cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)


def apply_gaussian_blur(frame: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    """Apply Gaussian blur without mutating input."""
    try:
        validate_frame(frame)
    except InvalidFrameError as exc:
        raise InvalidImageInputError(str(exc)) from exc
    if kernel_size <= 1:
        return frame.copy()
    k = kernel_size if kernel_size % 2 == 1 else kernel_size + 1
    return cv2.GaussianBlur(frame, (k, k), 0)


def apply_median_blur(frame: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    """Apply median filter without mutating input."""
    try:
        validate_frame(frame)
    except InvalidFrameError as exc:
        raise InvalidImageInputError(str(exc)) from exc
    if kernel_size <= 1:
        return frame.copy()
    k = kernel_size if kernel_size % 2 == 1 else kernel_size + 1
    return cv2.medianBlur(frame, k)


def morphological_open(mask: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    """Apply morphological opening to remove small speckle noise."""
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    return cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)


def morphological_close(mask: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    """Apply morphological closing to fill small interior holes."""
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
