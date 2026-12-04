"""Extensible abstract detector interface for VISION-X."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from app.vision.detection.detection_types import DetectionResult


class DetectorInterface(ABC):
    """Base interface for OpenCV and future model-based detectors."""

    @abstractmethod
    def detect(self, frame: np.ndarray, *, source_is_simulated: bool = True) -> DetectionResult:
        """Run object detection on a single validated BGR frame."""
