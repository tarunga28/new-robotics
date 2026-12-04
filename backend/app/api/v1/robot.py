"""Robot model inspection and validation endpoints for VISION-X."""

from typing import Any

from fastapi import APIRouter, HTTPException

from app.robot import ModelValidator, RobotConfig, RobotModel, URDFLoadError, load_urdf

router = APIRouter(prefix="/robot", tags=["robot"])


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
