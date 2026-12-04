"""FastAPI endpoints for VISION-X four-servo actuator control (Part 11)."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.actuators import (
    ActuatorConfigError,
    ActuatorLimitError,
    ActuatorSafetyError,
    shared_actuator_manager,
)
from app.communication import CommunicationTimeoutError, NotConnectedError, TransportError

router = APIRouter(prefix="/actuators", tags=["actuators"])


class ActuatorConnectRequest(BaseModel):
    use_simulator: bool = False
    device_path: str | None = None


class ActuatorEnableRequest(BaseModel):
    allow_uncalibrated_in_sim: bool = False


class ActuatorCommandRequest(BaseModel):
    targets_rad: list[float]


class ActuatorResetFaultRequest(BaseModel):
    estop_released: bool = True


@router.get("/info", summary="Get four-actuator configuration and safety limits")
def get_actuators_info() -> dict[str, Any]:
    return shared_actuator_manager.get_info_dict()


@router.get("/status", summary="Get actual backend and transport actuator state")
def get_actuators_status() -> dict[str, Any]:
    return shared_actuator_manager.get_status_dict()


@router.post("/connect", summary="Connect Part 10 transport and perform handshake")
def connect_actuators(request: ActuatorConnectRequest = ActuatorConnectRequest()) -> dict[str, Any]:
    try:
        return shared_actuator_manager.connect(
            use_simulator=request.use_simulator,
            device_path=request.device_path,
        )
    except (TransportError, CommunicationTimeoutError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/enable", summary="Explicitly enable actuator control after safety checks")
def enable_actuators(request: ActuatorEnableRequest = ActuatorEnableRequest()) -> dict[str, Any]:
    try:
        return shared_actuator_manager.enable(
            allow_uncalibrated_in_sim=request.allow_uncalibrated_in_sim
        )
    except NotConnectedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (ActuatorSafetyError, ActuatorConfigError) as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/disable", summary="Disable new motor commands safely")
def disable_actuators() -> dict[str, Any]:
    return shared_actuator_manager.disable()


@router.post("/command", summary="Submit four validated joint targets (M1..M4)")
def command_actuators(request: ActuatorCommandRequest) -> dict[str, Any]:
    try:
        return shared_actuator_manager.send_command(request.targets_rad).to_dict()
    except ActuatorSafetyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (ActuatorLimitError, ActuatorConfigError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (NotConnectedError, TransportError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/stop", summary="Trigger latched emergency stop")
def stop_actuators() -> dict[str, Any]:
    return shared_actuator_manager.stop()


@router.post("/reset-fault", summary="Reset latched fault after verifying E-stop released")
def reset_actuator_fault(request: ActuatorResetFaultRequest = ActuatorResetFaultRequest()) -> dict[str, Any]:
    try:
        return shared_actuator_manager.reset_fault(estop_released=request.estop_released)
    except ActuatorSafetyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/diagnostics", summary="Get actuator command and safety diagnostics")
def get_actuator_diagnostics() -> dict[str, Any]:
    return {
        "status": shared_actuator_manager.get_status_dict(),
        "diagnostics": shared_actuator_manager.diagnostics.to_dict(),
    }
