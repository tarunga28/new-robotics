"""FastAPI endpoints for VISION-X camera calibration and pixel-to-world coordinates."""

from typing import Any

import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.vision.calibration import (
    CalibrationError,
    CalibrationValidationError,
    InvalidCalibrationDataError,
    NotCalibratedError,
    ResolutionMismatchError,
    shared_calibration_manager,
)
from app.vision.detection import shared_detection_engine

router = APIRouter(prefix="/vision", tags=["calibration"])


class IntrinsicCalibrationRequest(BaseModel):
    object_points: list[list[tuple[float, float, float]]]
    image_points: list[list[tuple[float, float]]]
    image_width: int = Field(gt=0)
    image_height: int = Field(gt=0)
    pattern_cols: int = Field(ge=2)
    pattern_rows: int = Field(ge=2)
    square_size_m: float = Field(gt=0.0)


class PlanarCalibrationRequest(BaseModel):
    pixel_points: list[tuple[float, float]]
    world_points: list[tuple[float, float]]
    image_width: int = Field(gt=0)
    image_height: int = Field(gt=0)
    workspace_z_m: float = 0.0
    operates_on_undistorted: bool = False


class PixelToWorldRequest(BaseModel):
    u: float
    v: float
    on_workspace_plane: bool = True


class WorldToPixelRequest(BaseModel):
    x: float
    y: float


class TransformDetectionsRequest(BaseModel):
    on_workspace_plane: bool = True


def _handle_cal_error(exc: CalibrationError) -> HTTPException:
    if isinstance(exc, NotCalibratedError):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(
        exc, (InvalidCalibrationDataError, CalibrationValidationError, ResolutionMismatchError)
    ):
        return HTTPException(status_code=422, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


@router.get("/calibration/info", summary="Get camera calibration capabilities and requirements")
def get_calibration_info() -> dict[str, Any]:
    return {
        "status": "ready",
        "supported_methods": ["intrinsic_chessboard", "planar_homography_ransac"],
        "coordinate_frame": "robot_base",
        "units": "metres",
        "min_intrinsic_views": 3,
        "min_planar_correspondences": 4,
    }


@router.get("/calibration/status", summary="Get active calibration bundle status and metrics")
def get_calibration_status() -> dict[str, Any]:
    return shared_calibration_manager.bundle.to_dict()


@router.post("/calibration/intrinsic", summary="Run OpenCV intrinsic camera calibration")
def calibrate_intrinsic_endpoint(request: IntrinsicCalibrationRequest) -> dict[str, Any]:
    try:
        obj_pts = [np.asarray(v, dtype=np.float32) for v in request.object_points]
        img_pts = [np.asarray(v, dtype=np.float32) for v in request.image_points]
        bundle = shared_calibration_manager.calibrate_intrinsic(
            obj_pts,
            img_pts,
            (request.image_width, request.image_height),
            pattern_cols=request.pattern_cols,
            pattern_rows=request.pattern_rows,
            square_size_m=request.square_size_m,
        )
        return bundle.to_dict()
    except CalibrationError as exc:
        raise _handle_cal_error(exc) from exc


@router.post("/calibration/planar", summary="Calibrate planar workspace homography")
def calibrate_planar_endpoint(request: PlanarCalibrationRequest) -> dict[str, Any]:
    try:
        bundle = shared_calibration_manager.calibrate_planar(
            request.pixel_points,
            request.world_points,
            image_width=request.image_width,
            image_height=request.image_height,
            workspace_z_m=request.workspace_z_m,
            operates_on_undistorted=request.operates_on_undistorted,
        )
        return bundle.to_dict()
    except CalibrationError as exc:
        raise _handle_cal_error(exc) from exc


@router.post("/calibration/validate", summary="Validate the active calibration bundle")
def validate_calibration_endpoint() -> dict[str, Any]:
    return shared_calibration_manager.validate()


@router.post("/calibration/reset", summary="Explicitly reset active calibration state")
def reset_calibration_endpoint() -> dict[str, Any]:
    return shared_calibration_manager.reset().to_dict()


@router.post("/coordinates/pixel-to-world", summary="Convert pixel (u, v) to robot_base (X, Y, Z)")
def pixel_to_world_endpoint(request: PixelToWorldRequest) -> dict[str, Any]:
    try:
        return shared_calibration_manager.pixel_to_world(
            request.u, request.v, on_workspace_plane=request.on_workspace_plane
        ).to_dict()
    except CalibrationError as exc:
        raise _handle_cal_error(exc) from exc


@router.post("/coordinates/world-to-pixel", summary="Project robot_base (X, Y) to pixel (u, v)")
def world_to_pixel_endpoint(request: WorldToPixelRequest) -> dict[str, Any]:
    try:
        u, v = shared_calibration_manager.world_to_pixel(request.x, request.y)
        return {"workspace": {"x": request.x, "y": request.y}, "pixel": {"u": u, "v": v}}
    except CalibrationError as exc:
        raise _handle_cal_error(exc) from exc


@router.post("/coordinates/detections", summary="Transform latest Part 8 detections into robot_base coordinates")
def transform_latest_detections(request: TransformDetectionsRequest = TransformDetectionsRequest()) -> dict[str, Any]:
    latest = shared_detection_engine.get_detection_results()
    if latest is None:
        raise HTTPException(status_code=404, detail="No Part 8 detection results available.")
    try:
        transformed = shared_calibration_manager.transform_detections(
            latest, on_workspace_plane=request.on_workspace_plane
        )
        return {
            "count": len(transformed),
            "coordinate_frame": "robot_base",
            "objects": transformed,
        }
    except CalibrationError as exc:
        raise _handle_cal_error(exc) from exc
