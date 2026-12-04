"""COBS frame decoding, CRC-16 verification, and Packet parsing."""

import struct

from app.communication.cobs import cobs_decode
from app.communication.communication_errors import (
    CRCError,
    MessageValidationError,
    PacketFormatError,
)
from app.communication.crc import crc16_ccitt_false
from app.communication.message_types import (
    CRC_SIZE,
    HEADER_SIZE,
    MAX_PACKET_SIZE,
    MIN_PACKET_SIZE,
    MessageType,
    PROTOCOL_VERSION,
)
from app.communication.message_validation import validate_message_payload
from app.communication.packet import Packet


def decode_packet_raw(raw: bytes, *, validate_payload: bool = True) -> Packet:
    """Parse and CRC-verify raw decoded packet bytes."""
    if len(raw) < MIN_PACKET_SIZE or len(raw) > MAX_PACKET_SIZE:
        raise PacketFormatError(
            f"Packet length {len(raw)} outside valid range [{MIN_PACKET_SIZE}, {MAX_PACKET_SIZE}]."
        )
    version, msg_type_id, seq_id, payload_len = struct.unpack("<BBHH", raw[:HEADER_SIZE])
    if version != PROTOCOL_VERSION:
        raise PacketFormatError(f"Unsupported protocol version: {version}")
    expected_total = HEADER_SIZE + payload_len + CRC_SIZE
    if len(raw) != expected_total:
        raise PacketFormatError(
            f"Packet length mismatch: header declares {expected_total} bytes, got {len(raw)}."
        )

    body = raw[:-CRC_SIZE]
    (received_crc,) = struct.unpack("<H", raw[-CRC_SIZE:])
    computed_crc = crc16_ccitt_false(body)
    if received_crc != computed_crc:
        raise CRCError(
            f"CRC mismatch: received 0x{received_crc:04X}, computed 0x{computed_crc:04X}."
        )

    try:
        msg_type = MessageType(msg_type_id)
    except ValueError as exc:
        raise MessageValidationError(f"Unknown message type ID: 0x{msg_type_id:02X}") from exc

    payload = raw[HEADER_SIZE:-CRC_SIZE]
    if validate_payload:
        validate_message_payload(msg_type, payload)

    return Packet(msg_type=msg_type, seq_id=seq_id, payload=payload, version=version)


def decode_frame(cobs_frame: bytes, *, validate_payload: bool = True) -> Packet:
    """Decode a zero-free COBS frame (without trailing 0x00) into a verified Packet."""
    raw = cobs_decode(cobs_frame)
    return decode_packet_raw(raw, validate_payload=validate_payload)
