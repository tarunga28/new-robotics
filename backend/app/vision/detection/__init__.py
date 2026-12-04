"""VISION-X OpenCV object detection package."""

from app.vision.detection.annotation import annotate_frame
from app.vision.detection.bounding_box import (
    compute_bounding_box,
    compute_iou,
    compute_rotated_rect_angle,
)
from app.vision.detection.centroid import compute_centroid
from app.vision.detection.colour_detector import ColourDetector
from app.vision.detection.contour_detector import analyze_contour, extract_external_contours
from app.vision.detection.detection_config import (
    DEFAULT_COLOUR_RANGES,
    SUPPORTED_DETECTION_METHODS,
    SUPPORTED_SHAPE_CLASSES,
    DetectionConfig,
    HSVRange,
)
from app.vision.detection.detection_engine import DetectionEngine, shared_detection_engine
from app.vision.detection.detection_errors import (
    DetectionError,
    DetectionFailedError,
    InvalidDetectionConfigError,
    InvalidImageInputError,
)
from app.vision.detection.detection_filters import filter_and_order_detections
from app.vision.detection.detection_types import (
    BoundingBox,
    DetectedObject,
    DetectionResult,
    PixelPoint,
)
from app.vision.detection.detector_interface import DetectorInterface
from app.vision.detection.preprocessing import (
    apply_gaussian_blur,
    apply_median_blur,
    bgr_to_hsv,
    morphological_close,
    morphological_open,
)
from app.vision.detection.shape_classifier import classify_shape

__all__ = [
    "BoundingBox",
    "ColourDetector",
    "DEFAULT_COLOUR_RANGES",
    "DetectedObject",
    "DetectionConfig",
    "DetectionEngine",
    "DetectionError",
    "DetectionFailedError",
    "DetectionResult",
    "DetectorInterface",
    "HSVRange",
    "InvalidDetectionConfigError",
    "InvalidImageInputError",
    "PixelPoint",
    "SUPPORTED_DETECTION_METHODS",
    "SUPPORTED_SHAPE_CLASSES",
    "analyze_contour",
    "annotate_frame",
    "apply_gaussian_blur",
    "apply_median_blur",
    "bgr_to_hsv",
    "classify_shape",
    "compute_bounding_box",
    "compute_centroid",
    "compute_iou",
    "compute_rotated_rect_angle",
    "extract_external_contours",
    "filter_and_order_detections",
    "morphological_close",
    "morphological_open",
    "shared_detection_engine",
]
