"""Connection lifecycle, HELLO handshake, PING/PONG, and status queries."""

from datetime import datetime, timezone
import struct
import threading
import time
from typing import Any

from app.communication.acknowledgement import send_and_await_response
from app.communication.communication_config import CommunicationConfig
from app.communication.communication_errors import (
    CommunicationTimeoutError,
    NotConnectedError,
    TransportError,
)
from app.communication.communication_types import (
    CommandDeliveryState,
    CommandResult,
    CommunicationDiagnostics,
    ConnectionState,
    HandshakeInfo,
)
from app.communication.message_types import MessageType
from app.communication.message_validation import encode_joint_targets
from app.communication.packet import Packet
from app.communication.sequence_manager import SequenceManager
from app.communication.serial_transport import BaseTransport, SerialTransport
from app.communication.simulator_transport import SimulatorTransport
from app.communication.stream_parser import StreamParser


class ConnectionManager:
    """Thread-safe manager for Raspberry Pi <-> ESP32 protocol communication."""

    def __init__(
        self,
        config: CommunicationConfig = CommunicationConfig(),
        transport: BaseTransport | None = None,
    ) -> None:
        self._config = config
        self._transport = transport
        self._state = ConnectionState.DISCONNECTED
        self._diagnostics = CommunicationDiagnostics()
        self._parser = StreamParser(diagnostics=self._diagnostics)
        self._seq = SequenceManager(window_size=config.max_tracked_sequences)
        self._handshake: HandshakeInfo | None = None
        self._lock = threading.RLock()

    @property
    def state(self) -> ConnectionState:
        return self._state

    @property
    def diagnostics(self) -> CommunicationDiagnostics:
        return self._diagnostics

    @property
    def handshake_info(self) -> HandshakeInfo | None:
        return self._handshake

    @property
    def is_simulated(self) -> bool:
        return self._transport.is_simulated if self._transport is not None else self._config.use_simulator

    def _ensure_connected(self) -> BaseTransport:
        if self._state != ConnectionState.CONNECTED or self._transport is None or not self._transport.is_open:
            raise NotConnectedError("Communication transport is not connected.")
        return self._transport

    def connect(
        self,
        *,
        transport: BaseTransport | None = None,
        use_simulator: bool | None = None,
        device_path: str | None = None,
    ) -> HandshakeInfo:
        with self._lock:
            self.disconnect()
            self._state = ConnectionState.CONNECTING
            if transport is not None:
                self._transport = transport
            elif use_simulator or (use_simulator is None and self._config.use_simulator):
                self._transport = SimulatorTransport()
            else:
                cfg = CommunicationConfig(
                    device_path=device_path or self._config.device_path,
                    baud_rate=self._config.baud_rate,
                    read_timeout_s=self._config.read_timeout_s,
                    write_timeout_s=self._config.write_timeout_s,
                    ack_timeout_s=self._config.ack_timeout_s,
                    handshake_timeout_s=self._config.handshake_timeout_s,
                    max_retries=self._config.max_retries,
                )
                self._transport = SerialTransport(cfg)

            try:
                self._transport.open()
                self._parser.reset()
                seq_id = self._seq.next_seq()
                hello = Packet(msg_type=MessageType.HELLO, seq_id=seq_id, payload=b"")
                res = send_and_await_response(
                    self._transport,
                    self._parser,
                    hello,
                    {MessageType.HELLO_ACK},
                    config=self._config,
                    diagnostics=self._diagnostics,
                    timeout_s=self._config.handshake_timeout_s,
                )
                if res.delivery_state != CommandDeliveryState.ACKNOWLEDGED or len(res.response_payload) != 6:
                    self._state = ConnectionState.ERROR
                    self._transport.close()
                    raise CommunicationTimeoutError("HELLO handshake failed or timed out.")

                proto_ver, actuators, motor_en, fw_maj, fw_min, fw_pat = struct.unpack(
                    "<BBBBBB", res.response_payload
                )
                self._handshake = HandshakeInfo(
                    protocol_version=proto_ver,
                    actuator_count=actuators,
                    motor_control_enabled=bool(motor_en),
                    firmware_version=f"{fw_maj}.{fw_min}.{fw_pat}",
                )
                self._diagnostics.last_handshake_iso = datetime.now(timezone.utc).isoformat()
                self._state = ConnectionState.CONNECTED
                return self._handshake
            except (TransportError, CommunicationTimeoutError) as exc:
                self._state = ConnectionState.ERROR
                self._diagnostics.last_error = str(exc)
                if self._transport is not None:
                    self._transport.close()
                raise

    def disconnect(self) -> None:
        with self._lock:
            if self._transport is not None:
                self._transport.close()
            self._state = ConnectionState.DISCONNECTED
            self._handshake = None

    def ping(self) -> CommandResult:
        with self._lock:
            transport = self._ensure_connected()
            ts_ms = int(time.monotonic() * 1000) & 0xFFFFFFFF
            pkt = Packet(
                msg_type=MessageType.PING,
                seq_id=self._seq.next_seq(),
                payload=struct.pack("<I", ts_ms),
            )
            return send_and_await_response(
                transport,
                self._parser,
                pkt,
                {MessageType.PONG},
                config=self._config,
                diagnostics=self._diagnostics,
            )

    def request_status(self) -> CommandResult:
        with self._lock:
            transport = self._ensure_connected()
            pkt = Packet(
                msg_type=MessageType.STATUS_REQUEST,
                seq_id=self._seq.next_seq(),
                payload=b"",
            )
            res = send_and_await_response(
                transport,
                self._parser,
                pkt,
                {MessageType.STATUS_RESPONSE},
                config=self._config,
                diagnostics=self._diagnostics,
            )
            if len(res.response_payload) == 12:
                st, act, mot, err, rx_ok, rx_crc = struct.unpack("<BBBBII", res.response_payload)
                return CommandResult(
                    seq_id=res.seq_id,
                    delivery_state=res.delivery_state,
                    rtt_ms=res.rtt_ms,
                    attempts=res.attempts,
                    response_payload=res.response_payload,
                    detail=res.detail,
                    extra={
                        "firmware_state": st,
                        "actuator_count": act,
                        "motor_control_enabled": bool(mot),
                        "last_error_code": err,
                        "firmware_rx_valid_packets": rx_ok,
                        "firmware_rx_crc_errors": rx_crc,
                    },
                )
            return res

    def send_joint_targets(self, targets_rad: list[float]) -> CommandResult:
        with self._lock:
            transport = self._ensure_connected()
            payload = encode_joint_targets(targets_rad)
            pkt = Packet(
                msg_type=MessageType.SET_JOINT_TARGET,
                seq_id=self._seq.next_seq(),
                payload=payload,
            )
            return send_and_await_response(
                transport,
                self._parser,
                pkt,
                {MessageType.COMMAND_ACK},
                config=self._config,
                diagnostics=self._diagnostics,
            )

    def send_emergency_stop(self, reason_code: int = 1) -> CommandResult:
        with self._lock:
            transport = self._ensure_connected()
            pkt = Packet(
                msg_type=MessageType.EMERGENCY_STOP,
                seq_id=self._seq.next_seq(),
                payload=struct.pack("<B", reason_code & 0xFF),
            )
            return send_and_await_response(
                transport,
                self._parser,
                pkt,
                {MessageType.COMMAND_ACK},
                config=self._config,
                diagnostics=self._diagnostics,
            )

    def get_status_dict(self) -> dict[str, Any]:
        with self._lock:
            return {
                "connection_state": self._state.value,
                "transport": self._transport.transport_name if self._transport else "none",
                "is_simulated": self.is_simulated,
                "hardware_connected": (
                    self._state == ConnectionState.CONNECTED and not self.is_simulated
                ),
                "handshake": self._handshake.to_dict() if self._handshake else None,
            }
