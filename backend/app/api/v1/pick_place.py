"""FastAPI endpoints for VISION-X automatic pick-and-place (Part 13)."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.pick_place import (
    ConcurrentTaskError,
    PickPlaceError,
    PickPlaceState,
    shared_pick_place_manager,
)

router = APIRouter(prefix="/pick-place", tags=["pick-place"])


class PickPlaceRequest(BaseModel):
    world_objects: list[dict[str, Any]]
    destination_id: str | None = None
    destination_position_m: tuple[float, float, float] | None = None
    object_id: str | None = None
    colour: str | None = None
    shape: str | None = None
    object_height_m: float | None = None


@router.get("/info", summary="Get pick-and-place capabilities and state list")
def get_pick_place_info() -> dict[str, Any]:
    return {
        "execution_mode_default": "simulation",
        "physical_execution_enabled": False,
        "actuator_count": 4,
        "states": [s.value for s in PickPlaceState],
    }


@router.get("/status", summary="Get active pick-and-place execution status")
def get_pick_place_status() -> dict[str, Any]:
    return shared_pick_place_manager.get_status()


@router.post("/validate", summary="Validate an object, destination, and pick-and-place plan")
def validate_pick_place(request: PickPlaceRequest) -> dict[str, Any]:
    try:
        rec = shared_pick_place_manager.plan_task(
            world_objects=request.world_objects,
            destination_id=request.destination_id,
            destination_position_m=request.destination_position_m,
            object_id=request.object_id,
            colour=request.colour,
            shape=request.shape,
            object_height_m=request.object_height_m,
        )
        return {"valid": True, "plan": rec.to_dict()}
    except PickPlaceError as exc:
        return {"valid": False, "error": str(exc)}


@router.post("/plan", summary="Generate and validate a complete pick-and-place plan")
def plan_pick_place(request: PickPlaceRequest) -> dict[str, Any]:
    try:
        return shared_pick_place_manager.plan_task(
            world_objects=request.world_objects,
            destination_id=request.destination_id,
            destination_position_m=request.destination_position_m,
            object_id=request.object_id,
            colour=request.colour,
            shape=request.shape,
            object_height_m=request.object_height_m,
        ).to_dict()
    except PickPlaceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/execute", summary="Execute a validated pick-and-place task in MuJoCo simulation")
def execute_pick_place(request: PickPlaceRequest) -> dict[str, Any]:
    try:
        return shared_pick_place_manager.execute_in_simulation(
            world_objects=request.world_objects,
            destination_id=request.destination_id,
            destination_position_m=request.destination_position_m,
            object_id=request.object_id,
            colour=request.colour,
            shape=request.shape,
            object_height_m=request.object_height_m,
        ).to_dict()
    except ConcurrentTaskError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except PickPlaceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/cancel", summary="Safely cancel an active pick-and-place task")
def cancel_pick_place() -> dict[str, Any]:
    return shared_pick_place_manager.cancel_active()


@router.get("/tasks", summary="List recorded pick-and-place tasks")
def list_pick_place_tasks() -> dict[str, Any]:
    tasks = shared_pick_place_manager.list_tasks()
    return {"count": len(tasks), "tasks": tasks}


@router.get("/tasks/{task_id}", summary="Get details and result for a specific task")
def get_pick_place_task(task_id: str) -> dict[str, Any]:
    rec = shared_pick_place_manager.get_task(task_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
    return rec


@router.get("/diagnostics", summary="Get pick-and-place workflow diagnostics")
def get_pick_place_diagnostics() -> dict[str, Any]:
    tasks = shared_pick_place_manager.list_tasks()
    failed = [t for t in tasks if t["state"] in ("FAILED", "EMERGENCY_STOPPED", "CANCELLED")]
    return {
        "status": shared_pick_place_manager.get_status(),
        "total_tasks": len(tasks),
        "failed_tasks": len(failed),
        "recent_tasks": tasks[:10],
    }
