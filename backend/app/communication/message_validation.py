"""Payload encoding, decoding, and validation (including 4-joint rad->mdeg)."""

import math
import struct

from app.communication.communication_errors import MessageValidationError
from app.communication.message_types import (
    ACTUATOR_COUNT,
    MAX_JOINT_MILLIDEG,
    MIN_JOINT_MILLIDEG,
    MessageType,
)


def radians_to_millidegrees(angle_rad: float) -> int:
    """Convert radians to signed int32 millidegrees without silent clamping."""
    if not math.isfinite(angle_rad):
        raise MessageValidationError(f"Joint angle must be finite, got {angle_rad}.")
    mdeg = int(round(math.degrees(angle_rad) * 1000.0))
    if mdeg < MIN_JOINT_MILLIDEG or mdeg > MAX_JOINT_MILLIDEG:
        raise MessageValidationError(
            f"Joint angle {angle_rad} rad ({mdeg} mdeg) exceeds allowed range "
            f"[{MIN_JOINT_MILLIDEG}, {MAX_JOINT_MILLIDEG}] mdeg."
        )
    return mdeg


def millidegrees_to_radians(mdeg: int) -> float:
    return math.radians(mdeg / 1000.0)


def encode_joint_targets(targets_rad: list[float] | tuple[float, ...]) -> bytes:
    """Encode exactly 4 actuator targets (M1..M4) as 4x int32 LE millidegrees."""
    if len(targets_rad) != ACTUATOR_COUNT:
        raise MessageValidationError(
            f"Expected exactly {ACTUATOR_COUNT} joint targets (M1..M4), got {len(targets_rad)}."
        )
    mdegs = [radians_to_millidegrees(a) for a in targets_rad]
    return struct.pack("<4i", *mdegs)


def decode_joint_targets(payload: bytes) -> tuple[int, int, int, int]:
    """Decode 16-byte SET_JOINT_TARGET payload into 4 signed millidegree ints."""
    if len(payload) != 16:
        raise MessageValidationError(
            f"SET_JOINT_TARGET payload must be 16 bytes, got {len(payload)}."
        )
    mdegs = struct.unpack("<4i", payload)
    for m in mdegs:
        if m < MIN_JOINT_MILLIDEG or m > MAX_JOINT_MILLIDEG:
            raise MessageValidationError(f"Decoded joint target {m} mdeg out of bounds.")
    return mdegs  # type: ignore[return-value]


EXPECTED_PAYLOAD_LENGTHS: dict[MessageType, int | None] = {
    MessageType.HELLO: 0,
    MessageType.HELLO_ACK: 6,
    MessageType.PING: 4,
    MessageType.PONG: 4,
    MessageType.STATUS_REQUEST: 0,
    MessageType.STATUS_RESPONSE: 12,
    MessageType.SET_JOINT_TARGET: 16,
    MessageType.COMMAND_ACK: 4,
    MessageType.COMMAND_REJECTED: 4,
    MessageType.ERROR_RESPONSE: 3,
    MessageType.EMERGENCY_STOP: 1,
}


def validate_message_payload(msg_type: MessageType, payload: bytes) -> None:
    """Validate payload length and contents for a known MessageType."""
    expected = EXPECTED_PAYLOAD_LENGTHS.get(msg_type)
    if expected is not None and len(payload) != expected:
        raise MessageValidationError(
            f"{msg_type.name} requires {expected} payload bytes, got {len(payload)}."
        )
    if msg_type == MessageType.SET_JOINT_TARGET:
        decode_joint_targets(payload)
