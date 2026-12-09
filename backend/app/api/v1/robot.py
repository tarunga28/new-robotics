"""Robot model inspection and validation endpoints for VISION-X."""

from typing import Any
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.robot import ModelValidator, RobotConfig, RobotModel, URDFLoadError, load_urdf
from app.robot.hardware_interfaces import load_hardware_interfaces

router = APIRouter(prefix="/robot", tags=["robot"])
COLLISION_BASELINE_PATH = Path(__file__).resolve().parents[4] / "docs" / "engineering" / "vision-x-collision-study" / "current_collision_baseline.json"


def _load_active_robot_model() -> RobotModel:
    """Load the configured URDF robot model from disk."""
    config = RobotConfig.from_env()
    try:
        return load_urdf(config.urdf_path)
    except URDFLoadError as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load robot URDF: {exc}") from exc


@router.get(
    "/info",
    summary="Get VISION-X robot model summary",
    description="Returns parsed robot metadata derived directly from the active URDF model.",
)
def get_robot_info() -> dict[str, Any]:
    model = _load_active_robot_model()
    validation = ModelValidator().validate(model)
    return model.get_info(status="valid" if validation.valid else "invalid")


@router.get(
    "/joints",
    summary="List all robot joints",
    description="Returns joint names, types, axes, limits, and independent actuation status.",
)
def get_robot_joints() -> dict[str, Any]:
    model = _load_active_robot_model()
    joints = [joint.to_dict() for joint in model.joints.values()]
    return {
        "robot": model.name,
        "joint_count": len(joints),
        "actuator_count": len(model.actuated_joints),
        "joints": joints,
    }


@router.get(
    "/validate",
    summary="Validate the active URDF robot model",
    description="Runs structural, kinematic, and 4-actuator validation on the loaded URDF.",
)
def validate_robot_model() -> dict[str, Any]:
    model = _load_active_robot_model()
    result = ModelValidator().validate(model)
    return result.to_dict()


@router.get(
    "/hardware-interfaces",
    summary="Read configurable nominal hardware interface parameters",
    description="Returns CAD/config values separately from physical measurement status; never implies fit verification.",
)
def get_hardware_interfaces() -> dict[str, Any]:
    try:
        return load_hardware_interfaces()
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=f"Invalid hardware interface configuration: {exc}") from exc


@router.get(
    "/collision-baseline",
    summary="Read the preserved unresolved mechanical collision baseline",
    description="Returns known sampled CAD collision findings; this is not a live run or clearance certification.",
)
def get_collision_baseline() -> dict[str, Any]:
    try:
        payload = json.loads(COLLISION_BASELINE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail=f"Collision baseline report is unavailable: {exc}") from exc
    return payload
