"""Packet binary serialization and COBS wire-frame encoding."""

import struct

from app.communication.cobs import cobs_encode
from app.communication.communication_errors import PacketFormatError
from app.communication.crc import crc16_ccitt_false
from app.communication.message_types import (
    FRAME_DELIMITER,
    MAX_PAYLOAD_SIZE,
    PROTOCOL_VERSION,
)
from app.communication.packet import Packet


def encode_packet_raw(packet: Packet) -> bytes:
    """Serialize Packet into raw little-endian bytes including CRC-16."""
    if packet.version != PROTOCOL_VERSION:
        raise PacketFormatError(f"Unsupported protocol version: {packet.version}")
    if not (0 <= packet.seq_id <= 0xFFFF):
        raise PacketFormatError(f"seq_id out of uint16 range: {packet.seq_id}")
    if len(packet.payload) > MAX_PAYLOAD_SIZE:
        raise PacketFormatError(
            f"Payload length {len(packet.payload)} exceeds max {MAX_PAYLOAD_SIZE}."
        )
    header = struct.pack(
        "<BBHH",
        packet.version,
        int(packet.msg_type),
        packet.seq_id,
        len(packet.payload),
    )
    body = header + packet.payload
    crc = crc16_ccitt_false(body)
    return body + struct.pack("<H", crc)


def encode_frame(packet: Packet) -> bytes:
    """Serialize Packet, apply COBS framing, and append 0x00 delimiter."""
    raw = encode_packet_raw(packet)
    return cobs_encode(raw) + bytes([FRAME_DELIMITER])
