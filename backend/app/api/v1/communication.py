"""FastAPI endpoints for VISION-X Raspberry Pi <-> ESP32 communication (Part 10)."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.communication import (
    ACTUATOR_COUNT,
    MAX_COBS_FRAME_SIZE,
    MAX_PACKET_SIZE,
    MAX_PAYLOAD_SIZE,
    MessageType,
    MessageValidationError,
    NotConnectedError,
    PROTOCOL_VERSION,
    TransportError,
    CommunicationTimeoutError,
    shared_connection_manager,
)

router = APIRouter(prefix="/communication", tags=["communication"])


class ConnectRequest(BaseModel):
    use_simulator: bool = False
    device_path: str | None = None


class TestMessageRequest(BaseModel):
    action: str = Field(default="status", pattern="^(status|ping|joint_targets|emergency_stop)$")
    joint_targets_rad: list[float] | None = None


@router.get("/info", summary="Get protocol specification and supported message types")
def get_communication_info() -> dict[str, Any]:
    return {
        "protocol_version": PROTOCOL_VERSION,
        "framing": "COBS (0x00 delimiter)",
        "checksum": "CRC-16/CCITT-FALSE (poly=0x1021, init=0xFFFF)",
        "endianness": "little-endian",
        "actuator_count": ACTUATOR_COUNT,
        "max_payload_size": MAX_PAYLOAD_SIZE,
        "max_packet_size": MAX_PACKET_SIZE,
        "max_cobs_frame_size": MAX_COBS_FRAME_SIZE,
        "motor_control_enabled": False,
        "message_types": {m.name: int(m) for m in MessageType},
    }


@router.get("/status", summary="Get actual transport and connection status")
def get_communication_status() -> dict[str, Any]:
    return shared_connection_manager.get_status_dict()


@router.post("/connect", summary="Connect transport and perform HELLO handshake")
def connect_transport(request: ConnectRequest = ConnectRequest()) -> dict[str, Any]:
    try:
        hs = shared_connection_manager.connect(
            use_simulator=request.use_simulator,
            device_path=request.device_path,
        )
        return {
            **shared_connection_manager.get_status_dict(),
            "handshake": hs.to_dict(),
        }
    except (TransportError, CommunicationTimeoutError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/disconnect", summary="Safely disconnect active transport")
def disconnect_transport() -> dict[str, Any]:
    shared_connection_manager.disconnect()
    return shared_connection_manager.get_status_dict()


@router.post("/ping", summary="Send PING and measure acknowledged round trip")
def ping_transport() -> dict[str, Any]:
    try:
        return shared_connection_manager.ping().to_dict()
    except NotConnectedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except TransportError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/diagnostics", summary="Get communication counters and error metrics")
def get_communication_diagnostics() -> dict[str, Any]:
    return {
        "is_simulated": shared_connection_manager.is_simulated,
        "diagnostics": shared_connection_manager.diagnostics.to_dict(),
    }


@router.post("/test-message", summary="Send a safe diagnostic protocol message")
def send_test_message(request: TestMessageRequest = TestMessageRequest()) -> dict[str, Any]:
    try:
        if request.action == "ping":
            return shared_connection_manager.ping().to_dict()
        if request.action == "status":
            return shared_connection_manager.request_status().to_dict()
        if request.action == "emergency_stop":
            return shared_connection_manager.send_emergency_stop().to_dict()
        if request.action == "joint_targets":
            if request.joint_targets_rad is None:
                raise HTTPException(status_code=422, detail="joint_targets_rad is required.")
            return shared_connection_manager.send_joint_targets(request.joint_targets_rad).to_dict()
        raise HTTPException(status_code=422, detail=f"Unsupported action: {request.action}")
    except NotConnectedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except MessageValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except TransportError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
