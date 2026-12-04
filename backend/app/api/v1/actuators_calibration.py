"""FastAPI endpoints for Part 12 servo calibration, movement limits, and safety."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.actuators import ActuatorConfigError, ActuatorSafetyError, shared_actuator_manager
from app.actuators.calibration import (
    CalibrationStatus,
    SERVO_CALIBRATION_VERSION,
    ServoCalibrationBundle,
    ServoProfile,
    shared_servo_calibration_manager,
)
from app.actuators.safety import shared_safety_coordinator, validate_movement_request

router = APIRouter(prefix="/actuators", tags=["actuator-calibration-safety"])


class ServoProfilePayload(BaseModel):
    motor_id: str
    joint_name: str
    servo_model: str = "unconfigured"
    min_rad: float
    max_rad: float
    neutral_rad: float = 0.0
    direction: int = 1
    min_pulse_us: int | None = None
    max_pulse_us: int | None = None
    neutral_pulse_us: int | None = None
    max_velocity_rad_s: float = 1.0
    max_acceleration_rad_s2: float = 2.0
    status: str = "uncalibrated"


class CalibrationBundleRequest(BaseModel):
    version: str = SERVO_CALIBRATION_VERSION
    verification_notes: str = ""
    profiles: list[ServoProfilePayload]


class MovementValidateRequest(BaseModel):
    current_positions: dict[str, float] = {}
    target_positions: dict[str, float]
    duration_s: float
    require_calibrated: bool = True


class SafetyResetRequest(BaseModel):
    estop_released: bool = True


def _to_bundle(req: CalibrationBundleRequest) -> ServoCalibrationBundle:
    if len(req.profiles) != 4:
        raise HTTPException(status_code=422, detail="Exactly 4 servo profiles (M1..M4) are required.")
    profiles = []
    for p in req.profiles:
        try:
            st = CalibrationStatus(p.status)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Invalid calibration status: {p.status}") from exc
        profiles.append(
            ServoProfile(
                motor_id=p.motor_id,
                joint_name=p.joint_name,
                servo_model=p.servo_model,
                min_rad=p.min_rad,
                max_rad=p.max_rad,
                neutral_rad=p.neutral_rad,
                direction=p.direction,
                min_pulse_us=p.min_pulse_us,
                max_pulse_us=p.max_pulse_us,
                neutral_pulse_us=p.neutral_pulse_us,
                max_velocity_rad_s=p.max_velocity_rad_s,
                max_acceleration_rad_s2=p.max_acceleration_rad_s2,
                status=st,
                version=req.version,
            )
        )
    return ServoCalibrationBundle(
        profiles=(profiles[0], profiles[1], profiles[2], profiles[3]),
        version=req.version,
        verification_notes=req.verification_notes,
    )


@router.get("/calibration/info", summary="Get servo calibration system information")
def get_servo_cal_info() -> dict[str, Any]:
    return {
        "version": SERVO_CALIBRATION_VERSION,
        "actuator_count": 4,
        "motor_ids": ["M1", "M2", "M3", "M4"],
        "internal_units": "radians",
        "protocol_units": "millidegrees",
        "pulse_units": "microseconds",
        "physical_calibration_verified": False,
    }


@router.get("/calibration/status", summary="Get actual calibration status of all 4 actuators")
def get_servo_cal_status() -> dict[str, Any]:
    bundle = shared_servo_calibration_manager.bundle
    return {
        "version": bundle.version,
        "all_calibrated": bundle.all_calibrated,
        "motors": {p.motor_id: p.status.value for p in bundle.profiles},
    }


@router.get("/calibration/profiles", summary="Get all 4 actuator calibration profiles")
def get_servo_cal_profiles() -> dict[str, Any]:
    return shared_servo_calibration_manager.bundle.to_dict()


@router.post("/calibration/validate", summary="Validate supplied 4-servo calibration parameters")
def validate_servo_cal(request: CalibrationBundleRequest) -> dict[str, Any]:
    bundle = _to_bundle(request)
    return shared_servo_calibration_manager.validate(bundle)


@router.post("/calibration/save", summary="Validate and save a 4-servo calibration profile")
def save_servo_cal(request: CalibrationBundleRequest) -> dict[str, Any]:
    bundle = _to_bundle(request)
    try:
        return shared_servo_calibration_manager.apply_and_save(bundle)
    except ActuatorConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/calibration/restore", summary="Explicitly restore saved calibration profile")
def restore_servo_cal() -> dict[str, Any]:
    try:
        return shared_servo_calibration_manager.restore()
    except ActuatorConfigError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/movement/validate", summary="Validate a requested joint movement against limits")
def validate_movement_endpoint(request: MovementValidateRequest) -> dict[str, Any]:
    return validate_movement_request(
        request.current_positions,
        request.target_positions,
        request.duration_s,
        shared_servo_calibration_manager.bundle,
        shared_actuator_manager.safety_state,
        require_calibrated=request.require_calibrated,
    )


@router.get("/safety/status", summary="Get current actuator safety & E-stop status")
def get_safety_status() -> dict[str, Any]:
    return shared_safety_coordinator.get_status()


@router.post("/safety/emergency-stop", summary="Trigger latched emergency stop")
def trigger_safety_estop() -> dict[str, Any]:
    return shared_safety_coordinator.trigger_emergency_stop()


@router.post("/safety/reset", summary="Controlled fault reset after E-stop release")
def reset_safety_fault(request: SafetyResetRequest = SafetyResetRequest()) -> dict[str, Any]:
    try:
        return shared_safety_coordinator.reset_fault(estop_released=request.estop_released)
    except ActuatorSafetyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/safety/diagnostics", summary="Get safety events and fault diagnostics")
def get_safety_diagnostics() -> dict[str, Any]:
    return shared_safety_coordinator.get_diagnostics()
