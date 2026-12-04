"""Exception hierarchy for VISION-X OpenCV object detection."""


class DetectionError(Exception):
    """Base exception for all object detection errors."""


class InvalidDetectionConfigError(DetectionError):
    """Raised when detector configuration parameters are invalid."""


class InvalidImageInputError(DetectionError):
    """Raised when an input image is empty, corrupted, or invalid for detection."""


class DetectionFailedError(DetectionError):
    """Raised when object detection fails unexpectedly."""
