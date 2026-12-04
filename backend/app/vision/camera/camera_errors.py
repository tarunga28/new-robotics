"""Exception hierarchy for VISION-X camera and image acquisition."""


class CameraError(Exception):
    """Base exception for all camera and image acquisition errors."""


class CameraNotFoundError(CameraError):
    """Raised when the requested camera device or file source cannot be found."""


class CameraInitError(CameraError):
    """Raised when camera initialization fails."""


class CaptureError(CameraError):
    """Raised when capturing a frame fails."""


class InvalidFrameError(CameraError):
    """Raised when a captured or supplied frame fails validation."""


class UnsupportedFormatError(CameraError):
    """Raised when an unsupported image format or source type is requested."""


class CameraDisconnectedError(CameraError):
    """Raised when an active camera source disconnects or reaches EOF."""


class CaptureTimeoutError(CameraError):
    """Raised when frame acquisition exceeds the configured timeout."""


class ResourceCleanupError(CameraError):
    """Raised when releasing camera resources fails."""
