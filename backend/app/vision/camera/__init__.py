"""VISION-X camera acquisition package."""

from app.vision.camera.camera_config import (
    SUPPORTED_IMAGE_FORMATS,
    SUPPORTED_SOURCE_TYPES,
    CameraConfig,
)
from app.vision.camera.camera_errors import (
    CameraDisconnectedError,
    CameraError,
    CameraInitError,
    CameraNotFoundError,
    CaptureError,
    CaptureTimeoutError,
    InvalidFrameError,
    ResourceCleanupError,
    UnsupportedFormatError,
)
from app.vision.camera.camera_interface import CameraInterface
from app.vision.camera.camera_manager import CameraManager, shared_camera_manager
from app.vision.camera.camera_metadata import CapturedFrame, FrameMetadata
from app.vision.camera.frame_capture import FrameCaptureService
from app.vision.camera.frame_validator import validate_frame
from app.vision.camera.image_file_source import ImageFileSource
from app.vision.camera.image_source import create_camera_source
from app.vision.camera.opencv_camera import OpenCVCameraSource
from app.vision.camera.picamera_adapter import PiCameraAdapter
from app.vision.camera.test_camera import TestCameraSource
from app.vision.camera.video_file_source import VideoFileSource

__all__ = [
    "CameraConfig",
    "CameraDisconnectedError",
    "CameraError",
    "CameraInitError",
    "CameraInterface",
    "CameraManager",
    "CameraNotFoundError",
    "CaptureError",
    "CaptureTimeoutError",
    "CapturedFrame",
    "FrameCaptureService",
    "FrameMetadata",
    "ImageFileSource",
    "InvalidFrameError",
    "OpenCVCameraSource",
    "PiCameraAdapter",
    "ResourceCleanupError",
    "SUPPORTED_IMAGE_FORMATS",
    "SUPPORTED_SOURCE_TYPES",
    "TestCameraSource",
    "UnsupportedFormatError",
    "VideoFileSource",
    "create_camera_source",
    "shared_camera_manager",
    "validate_frame",
]
