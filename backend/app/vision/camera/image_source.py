"""Factory for instantiating the configured VISION-X camera source."""

from __future__ import annotations

from app.vision.camera.camera_config import SUPPORTED_SOURCE_TYPES, CameraConfig
from app.vision.camera.camera_errors import UnsupportedFormatError
from app.vision.camera.camera_interface import CameraInterface
from app.vision.camera.image_file_source import ImageFileSource
from app.vision.camera.opencv_camera import OpenCVCameraSource
from app.vision.camera.picamera_adapter import PiCameraAdapter
from app.vision.camera.test_camera import TestCameraSource
from app.vision.camera.video_file_source import VideoFileSource


def create_camera_source(config: CameraConfig) -> CameraInterface:
    """Create a concrete CameraInterface matching config.source_type."""
    stype = config.source_type.strip().lower()
    if stype not in SUPPORTED_SOURCE_TYPES:
        raise UnsupportedFormatError(
            f"Unsupported camera source_type '{config.source_type}'. "
            f"Supported: {', '.join(sorted(SUPPORTED_SOURCE_TYPES))}."
        )
    if stype == "test":
        return TestCameraSource(config)
    if stype == "usb":
        return OpenCVCameraSource(config)
    if stype == "picamera":
        return PiCameraAdapter(config)
    if stype == "video_file":
        return VideoFileSource(config)
    return ImageFileSource(config)
