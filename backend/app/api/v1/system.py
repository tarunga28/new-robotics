"""FastAPI endpoints for VISION-X whole-system status and readiness (Part 15)."""

from typing import Any

from fastapi import APIRouter

from app.system import shared_system_manager

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/info", summary="Get VISION-X release and architecture info")
def get_system_info() -> dict[str, Any]:
    return shared_system_manager.get_info()


@router.get("/status", summary="Get combined system info and readiness")
def get_system_status() -> dict[str, Any]:
    return shared_system_manager.get_status()


@router.get("/health", summary="Get system-level health and readiness")
def get_system_health() -> dict[str, Any]:
    r = shared_system_manager.get_readiness()
    return {"status": "ok" if r["application_running"] else "degraded", "readiness": r}


@router.get("/diagnostics", summary="Get full cross-subsystem diagnostics")
def get_system_diagnostics() -> dict[str, Any]:
    return shared_system_manager.get_diagnostics()


@router.get("/components", summary="Get status of all registered subsystems")
def get_system_components() -> dict[str, Any]:
    return shared_system_manager.get_components()


@router.get("/readiness", summary="Distinguish backend, simulation, camera, and hardware readiness")
def get_system_readiness() -> dict[str, Any]:
    return shared_system_manager.get_readiness()
