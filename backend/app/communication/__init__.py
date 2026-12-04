"""VISION-X Raspberry Pi <-> ESP32 Communication Protocol package (Part 10)."""

from app.communication.acknowledgement import send_and_await_response
from app.communication.cobs import cobs_decode, cobs_encode
from app.communication.communication_config import CommunicationConfig
from app.communication.communication_errors import (
    COBSError,
    CRCError,
    CommunicationError,
    CommunicationTimeoutError,
    MessageValidationError,
    NotConnectedError,
    PacketFormatError,
    SequenceError,
    TransportError,
)
from app.communication.communication_types import (
    CommandDeliveryState,
    CommandResult,
    CommunicationDiagnostics,
    ConnectionState,
    HandshakeInfo,
)
from app.communication.connection_manager import ConnectionManager
from app.communication.crc import crc16_ccitt_false
from app.communication.message_types import (
    ACTUATOR_COUNT,
    CRC_SIZE,
    FRAME_DELIMITER,
    HEADER_SIZE,
    MAX_COBS_FRAME_SIZE,
    MAX_PACKET_SIZE,
    MAX_PAYLOAD_SIZE,
    MIN_PACKET_SIZE,
    MessageType,
    PROTOCOL_VERSION,
    ProtocolErrorCode,
)
from app.communication.message_validation import (
    decode_joint_targets,
    encode_joint_targets,
    millidegrees_to_radians,
    radians_to_millidegrees,
    validate_message_payload,
)
from app.communication.packet import Packet
from app.communication.packet_decoder import decode_frame, decode_packet_raw
from app.communication.packet_encoder import encode_frame, encode_packet_raw
from app.communication.protocol import shared_connection_manager
from app.communication.sequence_manager import SequenceManager
from app.communication.serial_transport import BaseTransport, SerialTransport
from app.communication.simulator_transport import SimulatorTransport
from app.communication.stream_parser import StreamParser

__all__ = [
    "ACTUATOR_COUNT",
    "BaseTransport",
    "COBSError",
    "CRCError",
    "CRC_SIZE",
    "CommandDeliveryState",
    "CommandResult",
    "CommunicationConfig",
    "CommunicationDiagnostics",
    "CommunicationError",
    "CommunicationTimeoutError",
    "ConnectionManager",
    "ConnectionState",
    "FRAME_DELIMITER",
    "HEADER_SIZE",
    "HandshakeInfo",
    "MAX_COBS_FRAME_SIZE",
    "MAX_PACKET_SIZE",
    "MAX_PAYLOAD_SIZE",
    "MIN_PACKET_SIZE",
    "MessageType",
    "MessageValidationError",
    "NotConnectedError",
    "PROTOCOL_VERSION",
    "Packet",
    "PacketFormatError",
    "ProtocolErrorCode",
    "SequenceError",
    "SequenceManager",
    "SerialTransport",
    "SimulatorTransport",
    "StreamParser",
    "TransportError",
    "cobs_decode",
    "cobs_encode",
    "crc16_ccitt_false",
    "decode_frame",
    "decode_joint_targets",
    "decode_packet_raw",
    "encode_frame",
    "encode_joint_targets",
    "encode_packet_raw",
    "millidegrees_to_radians",
    "radians_to_millidegrees",
    "send_and_await_response",
    "shared_connection_manager",
    "validate_message_payload",
]
