"""FastAPI endpoints for VISION-X OpenCV object detection."""

import base64
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.vision import decode_image
from app.vision.camera import CameraError, shared_camera_manager
from app.vision.detection import (
    DetectionConfig,
    DetectionError,
    InvalidDetectionConfigError,
    InvalidImageInputError,
    shared_detection_engine,
)

router = APIRouter(prefix="/vision/detection", tags=["detection"])


class ConfigureDetectionRequest(BaseModel):
    method: str = Field(default="colour", description="colour | contour")
    enabled_colours: list[str] = Field(default_factory=lambda: ["red", "green", "blue", "yellow"])
    min_area_pixels: float = Field(default=150.0, gt=0.0)
    max_area_pixels: float = Field(default=500_000.0, gt=0.0)
    min_width: int = Field(default=8, gt=0)
    min_height: int = Field(default=8, gt=0)
    blur_kernel: int = Field(default=5, ge=1)
    morph_kernel: int = Field(default=5, ge=1)
    max_detections: int = Field(default=25, ge=1, le=200)


class RunDetectionRequest(BaseModel):
    image_base64: str | None = Field(default=None, description="Optional base64-encoded image")
    stored_filename: str | None = Field(
        default=None, description="Optional filename inside permitted capture storage directory"
    )
    use_camera: bool = Field(
        default=True,
        description="If no image_base64 or stored_filename is provided, capture from active camera.",
    )


def _handle_detection_error(exc: DetectionError) -> HTTPException:
    if isinstance(exc, (InvalidDetectionConfigError, InvalidImageInputError)):
        return HTTPException(status_code=422, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


@router.get("/info", summary="Get object detection engine metadata and configuration")
def get_detection_info() -> dict[str, Any]:
    return shared_detection_engine.get_info()


@router.get("/status", summary="Get object detection processing status")
def get_detection_status() -> dict[str, Any]:
    return shared_detection_engine.get_status()


@router.post("/configure", summary="Update object detector configuration")
def configure_detection(request: ConfigureDetectionRequest) -> dict[str, Any]:
    cfg = DetectionConfig(
        method=request.method,
        enabled_colours=tuple(request.enabled_colours),
        min_area_pixels=request.min_area_pixels,
        max_area_pixels=request.max_area_pixels,
        min_width=request.min_width,
        min_height=request.min_height,
        blur_kernel=request.blur_kernel,
        morph_kernel=request.morph_kernel,
        max_detections=request.max_detections,
    )
    try:
        updated = shared_detection_engine.configure_detector(cfg)
    except DetectionError as exc:
        raise _handle_detection_error(exc) from exc
    return {"status": "configured", "config": updated.to_dict()}


@router.post("/run", summary="Run object detection on an image or active camera frame")
def run_detection(request: RunDetectionRequest = RunDetectionRequest()) -> dict[str, Any]:
    try:
        if request.image_base64:
            try:
                raw = base64.b64decode(request.image_base64, validate=True)
            except Exception as exc:
                raise InvalidImageInputError(f"Invalid base64 image payload: {exc}") from exc
            frame = decode_image(raw)
            is_sim = True
        elif request.stored_filename:
            safe_path = shared_camera_manager.storage.resolve_safe_path(request.stored_filename)
            frame = decode_image(safe_path.read_bytes())
            is_sim = True
        elif request.use_camera:
            captured, _ = shared_camera_manager.capture_image(save=False)
            frame = captured.frame
            is_sim = captured.metadata.is_simulated
        else:
            raise HTTPException(
                status_code=422,
                detail="Provide image_base64, stored_filename, or set use_camera=True.",
            )

        result = shared_detection_engine.detect(frame, source_is_simulated=is_sim)
        return result.to_dict()
    except CameraError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DetectionError as exc:
        raise _handle_detection_error(exc) from exc


@router.get("/latest", summary="Get latest object detection results")
def get_latest_detection() -> dict[str, Any]:
    result = shared_detection_engine.get_detection_results()
    if result is None:
        raise HTTPException(status_code=404, detail="No detection results available yet.")
    return result.to_dict()


@router.get("/annotated", summary="Get latest annotated detection image as base64 JPEG")
def get_latest_annotated_image() -> dict[str, Any]:
    encoded = shared_detection_engine.get_latest_annotated_bytes("jpg")
    if encoded is None:
        raise HTTPException(status_code=404, detail="No annotated image available yet.")
    return {
        "image_format": "jpg",
        "image_base64": base64.b64encode(encoded).decode("ascii"),
    }
