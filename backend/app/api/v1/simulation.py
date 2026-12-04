"""FastAPI endpoints for the VISION-X MuJoCo simulation engine."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.api.v1.motion import TrajectoryPayload, _payload_to_trajectory
from app.simulation import (
    InvalidCommandError,
    ModelLoadError,
    SimulationError,
    SimulationNotInitializedError,
    TrajectoryExecutionError,
    shared_simulation_engine,
)

router = APIRouter(prefix="/simulation", tags=["simulation"])


class StepRequest(BaseModel):
    steps: int = Field(default=1, ge=1, le=5000)


class ControlRequest(BaseModel):
    joint_targets: dict[str, float]


def _handle_sim_error(exc: SimulationError) -> HTTPException:
    if isinstance(exc, SimulationNotInitializedError):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, (InvalidCommandError, TrajectoryExecutionError)):
        return HTTPException(status_code=422, detail=str(exc))
    if isinstance(exc, ModelLoadError):
        return HTTPException(status_code=500, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


@router.get("/info", summary="Get MuJoCo simulation metadata")
def get_simulation_info() -> dict[str, Any]:
    return shared_simulation_engine.get_info()


@router.post("/initialize", summary="Initialize MuJoCo simulation and load VISION-X model")
def initialize_simulation() -> dict[str, Any]:
    try:
        return shared_simulation_engine.initialize()
    except SimulationError as exc:
        raise _handle_sim_error(exc) from exc


@router.post("/reset", summary="Reset MuJoCo simulation state")
def reset_simulation() -> dict[str, Any]:
    try:
        return shared_simulation_engine.reset().to_dict()
    except SimulationError as exc:
        raise _handle_sim_error(exc) from exc


@router.post("/step", summary="Advance MuJoCo simulation by N steps")
def step_simulation(request: StepRequest) -> dict[str, Any]:
    try:
        return shared_simulation_engine.step_multiple(request.steps).to_dict()
    except SimulationError as exc:
        raise _handle_sim_error(exc) from exc


@router.post("/control", summary="Apply simulated joint position targets")
def control_simulation(request: ControlRequest) -> dict[str, Any]:
    try:
        applied = shared_simulation_engine.set_joint_targets(request.joint_targets)
        snapshot = shared_simulation_engine.get_simulation_status().to_dict()
        return {"applied_targets": applied, "state": snapshot}
    except SimulationError as exc:
        raise _handle_sim_error(exc) from exc


@router.get("/state", summary="Get current live MuJoCo simulation state")
def get_simulation_state() -> dict[str, Any]:
    try:
        return shared_simulation_engine.get_simulation_status().to_dict()
    except SimulationError as exc:
        raise _handle_sim_error(exc) from exc


@router.post("/trajectory/execute", summary="Execute a Part 5 trajectory inside MuJoCo")
def execute_simulation_trajectory(payload: TrajectoryPayload) -> dict[str, Any]:
    traj = _payload_to_trajectory(payload)
    try:
        return shared_simulation_engine.execute_trajectory(traj).to_dict()
    except SimulationError as exc:
        raise _handle_sim_error(exc) from exc


@router.post("/stop", summary="Simulation-only emergency stop")
def stop_simulation() -> dict[str, Any]:
    try:
        return shared_simulation_engine.stop().to_dict()
    except SimulationError as exc:
        raise _handle_sim_error(exc) from exc


@router.get("/collisions", summary="Get active collision events in MuJoCo")
def get_simulation_collisions() -> dict[str, Any]:
    try:
        events = shared_simulation_engine.get_collisions()
        return {
            "collision_count": len(events),
            "collisions": [e.to_dict() for e in events],
        }
    except SimulationError as exc:
        raise _handle_sim_error(exc) from exc
