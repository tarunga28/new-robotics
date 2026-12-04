"""Typed state, diagnostics, and command lifecycle models for Part 10."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ConnectionState(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class CommandDeliveryState(str, Enum):
    """Explicitly distinguishes packet transmission from firmware execution."""

    SENT = "sent"
    RECEIVED = "received"
    CRC_VALIDATED = "crc_validated"
    ACKNOWLEDGED = "acknowledged"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    TIMED_OUT = "timed_out"
    EXECUTED = "executed"


@dataclass
class CommunicationDiagnostics:
    """Event-driven diagnostic counters (resettable, never fabricated)."""

    bytes_tx: int = 0
    bytes_rx: int = 0
    valid_packets_rx: int = 0
    invalid_packets_rx: int = 0
    crc_failures: int = 0
    cobs_failures: int = 0
    timeouts: int = 0
    retries: int = 0
    sequence_errors: int = 0
    duplicate_packets: int = 0
    last_error: str | None = None
    last_rtt_ms: float | None = None
    last_handshake_iso: str | None = None

    def reset(self) -> None:
        self.bytes_tx = 0
        self.bytes_rx = 0
        self.valid_packets_rx = 0
        self.invalid_packets_rx = 0
        self.crc_failures = 0
        self.cobs_failures = 0
        self.timeouts = 0
        self.retries = 0
        self.sequence_errors = 0
        self.duplicate_packets = 0
        self.last_error = None
        self.last_rtt_ms = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "bytes_tx": self.bytes_tx,
            "bytes_rx": self.bytes_rx,
            "valid_packets_rx": self.valid_packets_rx,
            "invalid_packets_rx": self.invalid_packets_rx,
            "crc_failures": self.crc_failures,
            "cobs_failures": self.cobs_failures,
            "timeouts": self.timeouts,
            "retries": self.retries,
            "sequence_errors": self.sequence_errors,
            "duplicate_packets": self.duplicate_packets,
            "last_error": self.last_error,
            "last_rtt_ms": self.last_rtt_ms,
            "last_handshake_iso": self.last_handshake_iso,
        }


@dataclass(frozen=True)
class HandshakeInfo:
    protocol_version: int
    actuator_count: int
    motor_control_enabled: bool
    firmware_version: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "protocol_version": self.protocol_version,
            "actuator_count": self.actuator_count,
            "motor_control_enabled": self.motor_control_enabled,
            "firmware_version": self.firmware_version,
        }


@dataclass(frozen=True)
class CommandResult:
    seq_id: int
    delivery_state: CommandDeliveryState
    rtt_ms: float | None = None
    attempts: int = 1
    error_code: int | None = None
    response_payload: bytes = b""
    detail: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq_id": self.seq_id,
            "delivery_state": self.delivery_state.value,
            "rtt_ms": self.rtt_ms,
            "attempts": self.attempts,
            "error_code": self.error_code,
            "detail": self.detail,
            **self.extra,
        }
