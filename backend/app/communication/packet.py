"""Binary packet data structure for VISION-X protocol v1."""

from dataclasses import dataclass

from app.communication.message_types import MessageType, PROTOCOL_VERSION


@dataclass(frozen=True)
class Packet:
    """Decoded protocol packet."""

    msg_type: MessageType
    seq_id: int
    payload: bytes = b""
    version: int = PROTOCOL_VERSION
