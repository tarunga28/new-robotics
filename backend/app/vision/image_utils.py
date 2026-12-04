"""Reusable OpenCV/NumPy image processing utilities for VISION-X.

Colour-space convention:
- OpenCV captures colour frames in BGR order by default.
- Use bgr_to_rgb() / rgb_to_bgr() explicitly; input frames are never mutated in-place.
"""

from __future__ import annotations

import cv2
import numpy as np

from app.vision.camera.camera_config import SUPPORTED_IMAGE_FORMATS
from app.vision.camera.camera_errors import InvalidFrameError, UnsupportedFormatError
from app.vision.camera.frame_validator import validate_frame


def bgr_to_rgb(frame: np.ndarray) -> np.ndarray:
    """Convert a 3-channel BGR image to RGB without modifying the input."""
    validate_frame(frame, expected_channels=3)
    return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)


def rgb_to_bgr(frame: np.ndarray) -> np.ndarray:
    """Convert a 3-channel RGB image to BGR without modifying the input."""
    validate_frame(frame, expected_channels=3)
    return cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)


def bgr_to_gray(frame: np.ndarray) -> np.ndarray:
    """Convert a 3-channel BGR image to single-channel grayscale."""
    validate_frame(frame, expected_channels=3)
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def resize_frame(frame: np.ndarray, width: int, height: int) -> np.ndarray:
    """Resize a validated frame to (width, height) without modifying the input."""
    validate_frame(frame)
    if width <= 0 or height <= 0:
        raise InvalidFrameError(f"Target resize dimensions must be positive, got {width}x{height}.")
    return cv2.resize(frame, (int(width), int(height)), interpolation=cv2.INTER_AREA)


def get_image_dimensions(frame: np.ndarray) -> dict[str, int]:
    """Return validated width, height, and channel count."""
    height, width, channels = validate_frame(frame)
    return {"width": width, "height": height, "channels": channels}


def encode_image(frame: np.ndarray, image_format: str = "jpg") -> bytes:
    """Encode a validated image frame to JPEG, PNG, or BMP bytes."""
    validate_frame(frame)
    fmt = image_format.strip().lower().lstrip(".")
    if fmt not in SUPPORTED_IMAGE_FORMATS:
        raise UnsupportedFormatError(
            f"Unsupported image format '{image_format}'. Supported: {', '.join(sorted(SUPPORTED_IMAGE_FORMATS))}."
        )
    ext = ".jpg" if fmt in ("jpg", "jpeg") else f".{fmt}"
    ok, buf = cv2.imencode(ext, frame)
    if not ok:
        raise InvalidFrameError(f"OpenCV failed to encode image as '{ext}'.")
    return buf.tobytes()


def decode_image(raw_bytes: bytes) -> np.ndarray:
    """Decode JPEG, PNG, or BMP bytes into a validated BGR OpenCV image."""
    if not raw_bytes:
        raise InvalidFrameError("Cannot decode empty image bytes.")
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    decoded = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
    if decoded is None:
        raise InvalidFrameError("Failed to decode image bytes (corrupted or unsupported format).")
    validate_frame(decoded)
    return decoded
