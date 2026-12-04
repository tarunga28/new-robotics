"""Frame validation utilities ensuring valid OpenCV/NumPy image arrays."""

from __future__ import annotations

import numpy as np

from app.vision.camera.camera_errors import InvalidFrameError

VALID_DTYPES = (np.uint8, np.uint16, np.float32)


def validate_frame(
    frame: object,
    *,
    expected_width: int | None = None,
    expected_height: int | None = None,
    expected_channels: int | None = None,
) -> tuple[int, int, int]:
    """Validate an image frame and return (height, width, channels)."""
    if not isinstance(frame, np.ndarray):
        raise InvalidFrameError(f"Frame must be a numpy.ndarray, got {type(frame).__name__}.")
    if frame.size == 0:
        raise InvalidFrameError("Frame is empty (size == 0).")
    if frame.dtype not in VALID_DTYPES:
        raise InvalidFrameError(
            f"Unsupported frame dtype '{frame.dtype}'. Allowed: uint8, uint16, float32."
        )
    if frame.ndim == 2:
        height, width = frame.shape
        channels = 1
    elif frame.ndim == 3:
        height, width, channels = frame.shape
    else:
        raise InvalidFrameError(f"Frame must be 2D or 3D, got {frame.ndim}D shape {frame.shape}.")

    if height <= 0 or width <= 0:
        raise InvalidFrameError(f"Invalid frame dimensions: {width}x{height}.")
    if channels not in (1, 3, 4):
        raise InvalidFrameError(f"Unsupported channel count: {channels} (expected 1, 3, or 4).")
    if np.issubdtype(frame.dtype, np.floating) and not np.all(np.isfinite(frame)):
        raise InvalidFrameError("Floating-point frame contains NaN or infinite pixel values.")

    if expected_width is not None and width != expected_width:
        raise InvalidFrameError(f"Frame width {width} does not match expected {expected_width}.")
    if expected_height is not None and height != expected_height:
        raise InvalidFrameError(f"Frame height {height} does not match expected {expected_height}.")
    if expected_channels is not None and channels != expected_channels:
        raise InvalidFrameError(
            f"Frame channels {channels} does not match expected {expected_channels}."
        )

    return (int(height), int(width), int(channels))
