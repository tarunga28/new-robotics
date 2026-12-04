"""Hardware-independent ESP32 protocol simulator transport for testing."""

from collections import deque
import struct
import threading

from app.communication.communication_errors import TransportError
from app.communication.message_types import (
    ACTUATOR_COUNT,
    MessageType,
    PROTOCOL_VERSION,
    ProtocolErrorCode,
)
from app.communication.packet import Packet
from app.communication.packet_encoder import encode_frame
from app.communication.sequence_manager import SequenceManager
from app.communication.serial_transport import BaseTransport
from app.communication.stream_parser import StreamParser


class SimulatorTransport(BaseTransport):
    """In-memory transport emulating the ESP32 Part 10 protocol receiver.

    Motor actuation is intentionally disabled (motor_control_enabled = False).
    Never claims to be a real hardware ESP32 connection.
    """

    def __init__(
        self,
        *,
        drop_next_responses: int = 0,
        fail_writes: bool = False,
        fail_reads: bool = False,
    ) -> None:
        self._open = False
        self._lock = threading.Lock()
        self._rx_queue: deque[int] = deque(maxlen=4096)
        self._parser = StreamParser()
        self._seq_tracker = SequenceManager(window_size=64)
        self._rx_valid = 0
        self._rx_crc_err = 0
        self._estop_active = False
        self._last_error_code = int(ProtocolErrorCode.NONE)
        self.drop_next_responses = drop_next_responses
        self.fail_writes = fail_writes
        self.fail_reads = fail_reads

    @property
    def is_open(self) -> bool:
        return self._open

    @property
    def is_simulated(self) -> bool:
        return True

    @property
    def transport_name(self) -> str:
        return "simulator"

    def open(self) -> None:
        with self._lock:
            self._open = True
            self._rx_queue.clear()
            self._parser.reset()
            self._seq_tracker.reset()

    def close(self) -> None:
        with self._lock:
            self._open = False
            self._rx_queue.clear()

    def _enqueue_response(self, pkt: Packet) -> None:
        if self.drop_next_responses > 0:
            self.drop_next_responses -= 1
            return
        frame = encode_frame(pkt)
        self._rx_queue.extend(frame)

    def _handle_packet(self, pkt: Packet) -> None:
        self._rx_valid += 1
        # Emergency stop always processed with highest priority
        if pkt.msg_type == MessageType.EMERGENCY_STOP:
            self._estop_active = True
            ack = Packet(
                msg_type=MessageType.COMMAND_ACK,
                seq_id=pkt.seq_id,
                payload=struct.pack("<HBB", pkt.seq_id, int(pkt.msg_type), 1),
            )
            self._enqueue_response(ack)
            return

        if pkt.msg_type == MessageType.HELLO:
            resp = Packet(
                msg_type=MessageType.HELLO_ACK,
                seq_id=pkt.seq_id,
                payload=struct.pack("<BBBBBB", PROTOCOL_VERSION, ACTUATOR_COUNT, 0, 0, 10, 0),
            )
            self._enqueue_response(resp)
            return

        if pkt.msg_type == MessageType.PING:
            resp = Packet(msg_type=MessageType.PONG, seq_id=pkt.seq_id, payload=pkt.payload)
            self._enqueue_response(resp)
            return

        if pkt.msg_type == MessageType.STATUS_REQUEST:
            state = 2 if self._estop_active else 1
            payload = struct.pack(
                "<BBBBII",
                state,
                ACTUATOR_COUNT,
                0,
                self._last_error_code,
                self._rx_valid,
                self._rx_crc_err,
            )
            self._enqueue_response(
                Packet(msg_type=MessageType.STATUS_RESPONSE, seq_id=pkt.seq_id, payload=payload)
            )
            return

        if pkt.msg_type == MessageType.SET_JOINT_TARGET:
            if not self._seq_tracker.record_rx(pkt.seq_id):
                self._last_error_code = int(ProtocolErrorCode.DUPLICATE_SEQUENCE)
                self._enqueue_response(
                    Packet(
                        msg_type=MessageType.COMMAND_REJECTED,
                        seq_id=pkt.seq_id,
                        payload=struct.pack(
                            "<HBB", pkt.seq_id, int(pkt.msg_type), int(ProtocolErrorCode.DUPLICATE_SEQUENCE)
                        ),
                    )
                )
                return
            if self._estop_active:
                self._last_error_code = int(ProtocolErrorCode.EMERGENCY_STOP_ACTIVE)
                self._enqueue_response(
                    Packet(
                        msg_type=MessageType.COMMAND_REJECTED,
                        seq_id=pkt.seq_id,
                        payload=struct.pack(
                            "<HBB",
                            pkt.seq_id,
                            int(pkt.msg_type),
                            int(ProtocolErrorCode.EMERGENCY_STOP_ACTIVE),
                        ),
                    )
                )
                return
            # Part 10: protocol accepts & acknowledges packet, does NOT actuate motors (state=1 accepted)
            self._enqueue_response(
                Packet(
                    msg_type=MessageType.COMMAND_ACK,
                    seq_id=pkt.seq_id,
                    payload=struct.pack("<HBB", pkt.seq_id, int(pkt.msg_type), 1),
                )
            )

    def write(self, data: bytes) -> int:
        if not self._open:
            raise TransportError("Simulator transport is not open.")
        if self.fail_writes:
            raise TransportError("Simulated serial write failure.")
        with self._lock:
            packets = self._parser.feed(data)
            for pkt in packets:
                self._handle_packet(pkt)
            return len(data)

    def read(self, max_bytes: int = 256) -> bytes:
        if not self._open:
            raise TransportError("Simulator transport is not open.")
        if self.fail_reads:
            raise TransportError("Simulated serial read failure.")
        with self._lock:
            out = bytearray()
            for _ in range(min(max_bytes, len(self._rx_queue))):
                out.append(self._rx_queue.popleft())
            return bytes(out)
