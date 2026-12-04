"""FastAPI endpoints for VISION-X forward kinematics."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.kinematics import (
    DisconnectedChainError,
    ForwardKinematicsEngine,
    InvalidJointNameError,
    InvalidJointPositionError,
    InvalidLinkNameError,
    InvalidTransformError,
    InvalidURDFModelError,
    InverseKinematicsSolver,
    JointLimitViolationError,
    KinematicsError,
    MimicCycleError,
    MissingJointPositionError,
    UnsupportedJointTypeError,
)
from app.robot import RobotConfig, URDFLoadError, load_urdf

router = APIRouter(prefix="/kinematics", tags=["kinematics"])


class ForwardKinematicsRequest(BaseModel):
    """Request payload for forward kinematics pose calculation."""

    joint_positions: dict[str, float] = Field(
        ...,
        description="Mapping of URDF joint names to joint positions (radians or metres).",
    )
    target_link: str | None = Field(
        default=None,
        description="Optional target link name. Defaults to the robot end-effector link.",
    )
    default_missing_to_zero: bool = Field(
        default=False,
        description="If true, omitted actuated joints default to 0.0 instead of raising an error.",
    )
    check_limits: bool = Field(
        default=True,
        description="If true, enforce URDF joint limits.",
    )


class AllLinksRequest(BaseModel):
    """Request payload for calculating transforms of all robot links."""

    joint_positions: dict[str, float] = Field(
        ...,
        description="Mapping of URDF joint names to joint positions (radians or metres).",
    )
    default_missing_to_zero: bool = Field(
        default=False,
        description="If true, omitted actuated joints default to 0.0 instead of raising an error.",
    )
    check_limits: bool = Field(
        default=True,
        description="If true, enforce URDF joint limits.",
    )


def _build_engine() -> ForwardKinematicsEngine:
    config = RobotConfig.from_env()
    try:
        model = load_urdf(config.urdf_path)
        return ForwardKinematicsEngine(model)
    except (URDFLoadError, InvalidURDFModelError) as exc:
        raise HTTPException(
            status_code=500, detail=f"Failed to initialize kinematics engine: {exc}"
        ) from exc


def _handle_kinematics_error(exc: KinematicsError) -> HTTPException:
    if isinstance(
        exc,
        (
            InvalidJointNameError,
            InvalidLinkNameError,
            MissingJointPositionError,
            InvalidJointPositionError,
            JointLimitViolationError,
        ),
    ):
        return HTTPException(status_code=422, detail=str(exc))
    if isinstance(
        exc,
        (
            DisconnectedChainError,
            UnsupportedJointTypeError,
            InvalidTransformError,
            MimicCycleError,
            InvalidURDFModelError,
        ),
    ):
        return HTTPException(status_code=500, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


@router.get(
    "/info",
    summary="Forward kinematics engine metadata",
    description="Returns kinematics engine status and active URDF model details.",
)
def get_kinematics_info() -> dict[str, Any]:
    engine = _build_engine()
    model = engine.model
    return {
        "status": "ready",
        "robot_model": model.name,
        "root_link": engine.root_link,
        "default_end_effector_link": engine.default_end_effector_link,
        "available_links": model.link_names,
        "available_joints": model.joint_names,
        "actuated_joints": [j.name for j in model.actuated_joints],
        "independent_actuator_count": len(model.actuated_joints),
        "supported_joint_types": engine.supported_joint_types,
        "quaternion_convention": "xyzw",
    }


@router.post(
    "/forward",
    summary="Calculate forward kinematics for a target link",
    description="Computes the 4x4 transform, XYZ position, [x,y,z,w] quaternion, and RPY for the target link.",
)
def calculate_forward_kinematics(request: ForwardKinematicsRequest) -> dict[str, Any]:
    engine = _build_engine()
    try:
        result = engine.calculate_forward_kinematics(
            request.joint_positions,
            target_link=request.target_link,
            default_missing_to_zero=request.default_missing_to_zero,
            check_limits=request.check_limits,
        )
    except KinematicsError as exc:
        raise _handle_kinematics_error(exc) from exc

    return {
        "robot_model": result.robot_name,
        "root_link": result.root_link,
        "target_link": result.target_link,
        "resolved_joint_positions": result.resolved_joint_positions,
        "pose": result.end_effector_pose.to_dict(),
    }


@router.post(
    "/forward/all-links",
    summary="Calculate forward kinematics for all links",
    description="Computes poses for every link in the active URDF model.",
)
def calculate_all_links(request: AllLinksRequest) -> dict[str, Any]:
    engine = _build_engine()
    try:
        result = engine.calculate_forward_kinematics(
            request.joint_positions,
            default_missing_to_zero=request.default_missing_to_zero,
            check_limits=request.check_limits,
        )
    except KinematicsError as exc:
        raise _handle_kinematics_error(exc) from exc

    return {
        "robot_model": result.robot_name,
        "root_link": result.root_link,
        "default_end_effector_link": result.target_link,
        "resolved_joint_positions": result.resolved_joint_positions,
        "end_effector_pose": result.end_effector_pose.to_dict(),
        "links": {name: pose.to_dict() for name, pose in result.link_poses.items()},
    }


class InverseKinematicsRequest(BaseModel):
    """Request payload for position-level inverse kinematics."""

    target_xyz: tuple[float, float, float]
    initial_positions: dict[str, float] | None = None
    target_link: str = "gripper_base_link"
    max_iterations: int = Field(default=200, ge=1, le=2000)
    tolerance: float = Field(default=1e-4, gt=0.0)


class InverseKinematicsMultipleRequest(BaseModel):
    """Request payload for solving multiple Cartesian targets."""

    targets: list[tuple[float, float, float]]
    initial_positions: dict[str, float] | None = None
    target_link: str = "gripper_base_link"
    tolerance: float = Field(default=1e-4, gt=0.0)


@router.get("/inverse/info", summary="Inverse kinematics solver metadata")
def get_inverse_kinematics_info() -> dict[str, Any]:
    engine = _build_engine()
    return {
        "status": "ready",
        "solver": "damped_least_squares",
        "robot_model": engine.model.name,
        "default_target_link": "gripper_base_link",
        "positioning_joints": [
            j.name for j in engine.model.actuated_joints if j.name != "gripper_joint"
        ],
        "preserved_joints": ["gripper_joint"],
    }


@router.post("/inverse", summary="Solve inverse kinematics for a target XYZ position")
def solve_inverse_kinematics(request: InverseKinematicsRequest) -> dict[str, Any]:
    engine = _build_engine()
    solver = InverseKinematicsSolver(engine)
    try:
        res = solver.solve_position(
            request.target_xyz,
            initial_positions=request.initial_positions,
            target_link=request.target_link,
            max_iterations=request.max_iterations,
            tolerance=request.tolerance,
        )
    except KinematicsError as exc:
        raise _handle_kinematics_error(exc) from exc

    return {
        "converged": res.converged,
        "target_link": res.target_link,
        "position_error": res.position_error,
        "iterations": res.iterations,
        "joint_positions": res.joint_positions,
    }


@router.post("/inverse/check", summary="Check whether a target XYZ position is reachable")
def check_inverse_kinematics(request: InverseKinematicsRequest) -> dict[str, Any]:
    engine = _build_engine()
    solver = InverseKinematicsSolver(engine)
    try:
        res = solver.solve_position(
            request.target_xyz,
            initial_positions=request.initial_positions,
            target_link=request.target_link,
            max_iterations=request.max_iterations,
            tolerance=request.tolerance,
        )
    except KinematicsError as exc:
        raise _handle_kinematics_error(exc) from exc

    return {
        "reachable": res.converged,
        "target_link": res.target_link,
        "position_error": res.position_error,
    }


@router.post("/inverse/solve-multiple", summary="Solve IK for a sequence of Cartesian targets")
def solve_multiple_inverse_kinematics(
    request: InverseKinematicsMultipleRequest,
) -> dict[str, Any]:
    engine = _build_engine()
    solver = InverseKinematicsSolver(engine)
    solutions: list[dict[str, Any]] = []
    seed = request.initial_positions

    for target_xyz in request.targets:
        try:
            res = solver.solve_position(
                target_xyz,
                initial_positions=seed,
                target_link=request.target_link,
                tolerance=request.tolerance,
            )
        except KinematicsError as exc:
            raise _handle_kinematics_error(exc) from exc
        solutions.append(
            {
                "target_xyz": list(target_xyz),
                "converged": res.converged,
                "position_error": res.position_error,
                "iterations": res.iterations,
                "joint_positions": res.joint_positions,
            }
        )
        if res.converged:
            seed = res.joint_positions

    return {
        "count": len(solutions),
        "all_converged": all(s["converged"] for s in solutions),
        "solutions": solutions,
    }
