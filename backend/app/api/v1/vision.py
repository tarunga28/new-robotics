"""FastAPI endpoints for VISION-X camera integration and image capture."""

import base64
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.vision import decode_image, encode_image, get_image_dimensions
from app.vision.camera import (
    CameraConfig,
    CameraDisconnectedError,
    CameraError,
    CameraInitError,
    CameraNotFoundError,
    CaptureTimeoutError,
    InvalidFrameError,
    UnsupportedFormatError,
    shared_camera_manager,
)

router = APIRouter(prefix="/vision", tags=["vision"])


class InitializeCameraRequest(BaseModel):
    source_type: str = Field(default="test", description="test | usb | picamera | video_file | image_file")
    device_index: int = Field(default=0, ge=0)
    width: int = Field(default=640, gt=0, le=4096)
    height: int = Field(default=480, gt=0, le=4096)
    fps: float = Field(default=30.0, gt=0.0, le=240.0)
    image_format: str = Field(default="jpg")
    start_continuous: bool = Field(default=False)


class CaptureRequest(BaseModel):
    save: bool = Field(default=False, description="Save captured image to configured storage dir")
    include_base64: bool = Field(default=False, description="Include base64-encoded image bytes")


class ValidateImageRequest(BaseModel):
    image_base64: str | None = Field(default=None, description="Base64-encoded image bytes")
    stored_filename: str | None = Field(
        default=None, description="Filename inside configured capture storage directory"
    )


def _handle_camera_error(exc: CameraError) -> HTTPException:
    if isinstance(exc, CameraNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, (UnsupportedFormatError, InvalidFrameError)):
        return HTTPException(status_code=422, detail=str(exc))
    if isinstance(exc, (CameraInitError, CameraDisconnectedError)):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, CaptureTimeoutError):
        return HTTPException(status_code=504, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


@router.get("/camera/info", summary="Get camera configuration and supported formats")
def get_camera_info() -> dict[str, Any]:
    return shared_camera_manager.get_info()


@router.get("/camera/status", summary="Get actual camera connection and acquisition status")
def get_camera_status() -> dict[str, Any]:
    return shared_camera_manager.get_status()


@router.post("/camera/initialize", summary="Initialize configured camera source")
def initialize_camera(request: InitializeCameraRequest) -> dict[str, Any]:
    cfg = CameraConfig(
        source_type=request.source_type,
        device_index=request.device_index,
        width=request.width,
        height=request.height,
        fps=request.fps,
        image_format=request.image_format,
    )
    try:
        return shared_camera_manager.initialize(cfg, start_continuous=request.start_continuous)
    except CameraError as exc:
        raise _handle_camera_error(exc) from exc


@router.post("/camera/capture", summary="Capture a single validated image frame")
def capture_camera_image(request: CaptureRequest = CaptureRequest()) -> dict[str, Any]:
    try:
        captured, saved_path = shared_camera_manager.capture_image(save=request.save)
    except CameraError as exc:
        raise _handle_camera_error(exc) from exc

    resp: dict[str, Any] = {
        "metadata": captured.metadata.to_dict(),
        "saved_filename": saved_path.name if saved_path is not None else None,
    }
    if request.include_base64:
        encoded = encode_image(captured.frame, captured.metadata.image_format)
        resp["image_base64"] = base64.b64encode(encoded).decode("ascii")
    return resp


@router.get("/camera/frame", summary="Get latest buffered frame metadata and encoded image")
def get_latest_camera_frame() -> dict[str, Any]:
    try:
        captured = shared_camera_manager.get_latest_frame(timeout_s=0.5)
    except CameraError as exc:
        raise _handle_camera_error(exc) from exc

    encoded = encode_image(captured.frame, captured.metadata.image_format)
    return {
        "metadata": captured.metadata.to_dict(),
        "image_base64": base64.b64encode(encoded).decode("ascii"),
    }


@router.post("/camera/stop", summary="Stop camera acquisition safely")
def stop_camera() -> dict[str, Any]:
    return shared_camera_manager.stop()


@router.post("/image/validate", summary="Validate a base64 image or permitted stored image")
def validate_image_endpoint(request: ValidateImageRequest) -> dict[str, Any]:
    if not request.image_base64 and not request.stored_filename:
        raise HTTPException(
            status_code=422, detail="Provide either 'image_base64' or 'stored_filename'."
        )
    try:
        if request.image_base64:
            try:
                raw = base64.b64decode(request.image_base64, validate=True)
            except Exception as exc:
                raise InvalidFrameError(f"Invalid base64 payload: {exc}") from exc
        else:
            assert request.stored_filename is not None
            safe_path = shared_camera_manager.storage.resolve_safe_path(request.stored_filename)
            raw = safe_path.read_bytes()

        frame = decode_image(raw)
        dims = get_image_dimensions(frame)
        return {"valid": True, "dimensions": dims, "dtype": str(frame.dtype)}
    except CameraError as exc:
        raise _handle_camera_error(exc) from exc
