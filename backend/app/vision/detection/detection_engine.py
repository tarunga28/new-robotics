"""Main VISION-X OpenCV object detection coordinator."""

from __future__ import annotations

import threading
import time
from typing import Any

import cv2
import numpy as np

from app.vision.camera.camera_errors import InvalidFrameError
from app.vision.camera.frame_validator import validate_frame
from app.vision.detection.annotation import annotate_frame
from app.vision.detection.colour_detector import ColourDetector
from app.vision.detection.contour_detector import analyze_contour, extract_external_contours
from app.vision.detection.detection_config import (
    DEFAULT_COLOUR_RANGES,
    SUPPORTED_DETECTION_METHODS,
    SUPPORTED_SHAPE_CLASSES,
    DetectionConfig,
)
from app.vision.detection.detection_errors import InvalidImageInputError
from app.vision.detection.detection_filters import filter_and_order_detections
from app.vision.detection.detection_types import DetectionResult
from app.vision.detection.detector_interface import DetectorInterface
from app.vision.detection.preprocessing import apply_gaussian_blur
from app.vision.image_utils import bgr_to_gray, encode_image


class DetectionEngine(DetectorInterface):
    """Thread-safe OpenCV object detection engine supporting colour and contour methods."""

    def __init__(self, config: DetectionConfig | None = None) -> None:
        self._config = config or DetectionConfig()
        self._config.validate()
        self._colour_detector = ColourDetector()
        self._lock = threading.RLock()
        self._latest_result: DetectionResult | None = None
        self._latest_annotated: np.ndarray | None = None
        self._frames_processed: int = 0

    @property
    def config(self) -> DetectionConfig:
        return self._config

    def configure_detector(self, new_config: DetectionConfig) -> DetectionConfig:
        new_config.validate()
        with self._lock:
            self._config = new_config
            return self._config

    def _detect_contours_grayscale(self, frame: np.ndarray, config: DetectionConfig) -> list:
        gray = bgr_to_gray(frame)
        blurred = apply_gaussian_blur(gray, config.blur_kernel)
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        img_h, img_w = frame.shape[:2]
        raw = []
        for contour in extract_external_contours(thresh):
            obj = analyze_contour(
                contour, img_w, img_h, label="object", detector_name="opencv_contour"
            )
            if obj is not None:
                raw.append(obj)
        return raw

    def detect(self, frame: np.ndarray, *, source_is_simulated: bool = True) -> DetectionResult:
        try:
            img_h, img_w, _ = validate_frame(frame, expected_channels=3)
        except InvalidFrameError as exc:
            raise InvalidImageInputError(str(exc)) from exc

        with self._lock:
            cfg = self._config

        t0 = time.perf_counter()
        if cfg.method == "colour":
            raw_objects = self._colour_detector.detect_objects(frame, cfg)
        else:
            raw_objects = self._detect_contours_grayscale(frame, cfg)

        filtered = filter_and_order_detections(raw_objects, cfg)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        result = DetectionResult(
            objects=filtered,
            image_width=img_w,
            image_height=img_h,
            detector_method=cfg.method,
            processing_time_ms=elapsed_ms,
            source_is_simulated=source_is_simulated,
        )
        annotated = annotate_frame(frame, result)

        with self._lock:
            self._latest_result = result
            self._latest_annotated = annotated
            self._frames_processed += 1

        return result

    def process_frame(self, frame: np.ndarray, *, source_is_simulated: bool = True) -> tuple[DetectionResult, np.ndarray]:
        result = self.detect(frame, source_is_simulated=source_is_simulated)
        with self._lock:
            assert self._latest_annotated is not None
            return result, self._latest_annotated.copy()

    def get_detection_results(self) -> DetectionResult | None:
        with self._lock:
            return self._latest_result

    def get_latest_annotated_bytes(self, image_format: str = "jpg") -> bytes | None:
        with self._lock:
            if self._latest_annotated is None:
                return None
            return encode_image(self._latest_annotated, image_format)

    def get_info(self) -> dict[str, Any]:
        with self._lock:
            return {
                "status": "ready",
                "supported_methods": list(SUPPORTED_DETECTION_METHODS),
                "supported_colours": sorted(
                    set(DEFAULT_COLOUR_RANGES.keys()) | set(self._config.custom_colour_ranges.keys())
                ),
                "supported_shapes": list(SUPPORTED_SHAPE_CLASSES),
                "config": self._config.to_dict(),
            }

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "status": "ready",
                "frames_processed": self._frames_processed,
                "has_latest_result": self._latest_result is not None,
                "latest_object_count": (
                    len(self._latest_result.objects) if self._latest_result is not None else 0
                ),
                "last_processing_time_ms": (
                    self._latest_result.processing_time_ms if self._latest_result is not None else None
                ),
            }


shared_detection_engine = DetectionEngine()
