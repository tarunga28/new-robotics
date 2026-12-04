"""FastAPI endpoints for VISION-X joint movement and trajectory planning."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.motion import (
    MotionError,
    Trajectory,
    TrajectoryPlanner,
    TrajectoryPoint,
)
from app.robot import RobotConfig, URDFLoadError, load_urdf

router = APIRouter(prefix="/motion", tags=["motion"])


class TrajectoryPointPayload(BaseModel):
    time: float
    positions: dict[str, float]
    velocities: dict[str, float]
    accelerations: dict[str, float]
    jerks: dict[str, float] | None = None


class TrajectoryPayload(BaseModel):
    trajectory_id: str = "external"
    duration: float
    joint_names: list[str]
    start_positions: dict[str, float]
    target_positions: dict[str, float]
    profile: str = "quintic"
    speed_scale: float = 1.0
    status: str = "unvalidated"
    points: list[TrajectoryPointPayload]


class PlanTrajectoryRequest(BaseModel):
    start_positions: dict[str, float]
    target_positions: dict[str, float]
    profile: str = Field(default="quintic", description="cubic | quintic | trapezoidal | scurve")
    duration: float | None = Field(default=None, description="Optional explicit duration in seconds")
    speed_scale: float = Field(default=1.0, description="Speed scaling factor in (0, 1]")
    sample_rate_hz: float | None = Field(default=None, description="Sampling rate in Hz")


class SampleTrajectoryRequest(BaseModel):
    trajectory: TrajectoryPayload
    time: float


class RetimeTrajectoryRequest(BaseModel):
    trajectory: TrajectoryPayload
    new_duration: float | None = None
    speed_scale: float | None = None


class BlendWaypointsRequest(BaseModel):
    waypoints: list[dict[str, float]]
    blend_radius: float = Field(default=0.2, description="Blend ratio in [0.0, 0.45]")
    speed_scale: float = Field(default=1.0, description="Speed scaling factor in (0, 1]")
    sample_rate_hz: float | None = None


def _build_planner() -> TrajectoryPlanner:
    config = RobotConfig.from_env()
    try:
        model = load_urdf(config.urdf_path)
        return TrajectoryPlanner(model)
    except URDFLoadError as exc:
        raise HTTPException(
            status_code=500, detail=f"Failed to load robot URDF for motion planner: {exc}"
        ) from exc


def _payload_to_trajectory(payload: TrajectoryPayload) -> Trajectory:
    return Trajectory(
        trajectory_id=payload.trajectory_id,
        duration=payload.duration,
        joint_names=tuple(payload.joint_names),
        start_positions=dict(payload.start_positions),
        target_positions=dict(payload.target_positions),
        points=tuple(
            TrajectoryPoint(
                time=pt.time,
                positions=dict(pt.positions),
                velocities=dict(pt.velocities),
                accelerations=dict(pt.accelerations),
                jerks=dict(pt.jerks) if pt.jerks is not None else None,
            )
            for pt in payload.points
        ),
        profile=payload.profile,
        speed_scale=payload.speed_scale,
        status=payload.status,
    )


@router.get("/info", summary="Motion planning engine metadata")
def get_motion_info() -> dict[str, Any]:
    planner = _build_planner()
    cfg = planner.config
    return {
        "status": "ready",
        "engine_version": cfg.engine_version,
        "supported_interpolation_methods": list(cfg.supported_interpolation_methods),
        "supported_velocity_profiles": list(cfg.supported_velocity_profiles),
        "configured_constraints": {
            "default_max_velocity": cfg.default_max_velocity,
            "default_max_acceleration": cfg.default_max_acceleration,
            "default_max_jerk": cfg.default_max_jerk,
            "default_sample_rate_hz": cfg.default_sample_rate_hz,
        },
        "available_joints": planner.model.joint_names,
        "actuated_joints": [j.name for j in planner.model.actuated_joints],
    }


@router.post("/trajectory/plan", summary="Plan a synchronized joint-space trajectory")
def plan_trajectory(request: PlanTrajectoryRequest) -> dict[str, Any]:
    planner = _build_planner()
    try:
        traj = planner.plan(
            request.start_positions,
            request.target_positions,
            profile=request.profile,
            duration=request.duration,
            speed_scale=request.speed_scale,
            sample_rate_hz=request.sample_rate_hz,
        )
    except MotionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return traj.to_dict()


@router.post("/trajectory/validate", summary="Validate a joint-space trajectory")
def validate_trajectory(payload: TrajectoryPayload) -> dict[str, Any]:
    planner = _build_planner()
    traj = _payload_to_trajectory(payload)
    return planner.validate(traj).to_dict()


@router.post("/trajectory/sample", summary="Sample a trajectory at a requested timestamp")
def sample_trajectory_endpoint(request: SampleTrajectoryRequest) -> dict[str, Any]:
    planner = _build_planner()
    traj = _payload_to_trajectory(request.trajectory)
    try:
        point = planner.sample(traj, request.time)
    except MotionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return point.to_dict()


@router.post("/trajectory/retime", summary="Retime a trajectory by duration or speed scale")
def retime_trajectory_endpoint(request: RetimeTrajectoryRequest) -> dict[str, Any]:
    planner = _build_planner()
    traj = _payload_to_trajectory(request.trajectory)
    try:
        retimed = planner.retime(
            traj,
            new_duration=request.new_duration,
            speed_scale=request.speed_scale,
        )
    except MotionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return retimed.to_dict()


@router.post("/trajectory/blend", summary="Plan and blend a multi-waypoint trajectory")
def blend_trajectory_endpoint(request: BlendWaypointsRequest) -> dict[str, Any]:
    planner = _build_planner()
    try:
        blended = planner.blend(
            request.waypoints,
            blend_radius=request.blend_radius,
            speed_scale=request.speed_scale,
            sample_rate_hz=request.sample_rate_hz,
        )
    except MotionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return blended.to_dict()
