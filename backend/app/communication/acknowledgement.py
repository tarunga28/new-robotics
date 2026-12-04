"""Acknowledgement matching, timeout detection, and bounded retry logic."""

import struct
import time

from app.communication.communication_config import CommunicationConfig
from app.communication.communication_types import (
    CommandDeliveryState,
    CommandResult,
    CommunicationDiagnostics,
)
from app.communication.message_types import MessageType
from app.communication.packet import Packet
from app.communication.packet_encoder import encode_frame
from app.communication.serial_transport import BaseTransport
from app.communication.stream_parser import StreamParser


def send_and_await_response(
    transport: BaseTransport,
    parser: StreamParser,
    packet: Packet,
    expected_types: set[MessageType],
    *,
    config: CommunicationConfig,
    diagnostics: CommunicationDiagnostics,
    timeout_s: float | None = None,
    max_retries: int | None = None,
) -> CommandResult:
    """Send a packet with bounded retries and wait for a matching sequence response."""
    timeout = timeout_s if timeout_s is not None else config.ack_timeout_s
    retries = max_retries if max_retries is not None else config.max_retries
    frame = encode_frame(packet)

    for attempt in range(1, retries + 2):
        start = time.monotonic()
        written = transport.write(frame)
        diagnostics.bytes_tx += written

        deadline = start + timeout
        while time.monotonic() < deadline:
            chunk = transport.read(256)
            if not chunk:
                time.sleep(0.005)
                continue
            for resp in parser.feed(chunk):
                if resp.seq_id != packet.seq_id:
                    diagnostics.sequence_errors += 1
                    continue
                rtt_ms = (time.monotonic() - start) * 1000.0
                diagnostics.last_rtt_ms = rtt_ms

                if resp.msg_type == MessageType.COMMAND_REJECTED and len(resp.payload) == 4:
                    _, _, err_code = struct.unpack("<HBB", resp.payload)
                    return CommandResult(
                        seq_id=packet.seq_id,
                        delivery_state=CommandDeliveryState.REJECTED,
                        rtt_ms=rtt_ms,
                        attempts=attempt,
                        error_code=err_code,
                        response_payload=resp.payload,
                        detail=f"Command rejected by receiver (error_code={err_code}).",
                    )

                if resp.msg_type == MessageType.ERROR_RESPONSE and len(resp.payload) == 3:
                    _, err_code = struct.unpack("<HB", resp.payload)
                    return CommandResult(
                        seq_id=packet.seq_id,
                        delivery_state=CommandDeliveryState.REJECTED,
                        rtt_ms=rtt_ms,
                        attempts=attempt,
                        error_code=err_code,
                        response_payload=resp.payload,
                        detail=f"Error response from receiver (error_code={err_code}).",
                    )

                if resp.msg_type in expected_types:
                    state = CommandDeliveryState.ACKNOWLEDGED
                    if resp.msg_type == MessageType.COMMAND_ACK and len(resp.payload) == 4:
                        _, _, exec_state = struct.unpack("<HBB", resp.payload)
                        if exec_state == 1:
                            state = CommandDeliveryState.ACCEPTED
                        elif exec_state == 2:
                            state = CommandDeliveryState.EXECUTED
                    return CommandResult(
                        seq_id=packet.seq_id,
                        delivery_state=state,
                        rtt_ms=rtt_ms,
                        attempts=attempt,
                        response_payload=resp.payload,
                        detail=f"Received {resp.msg_type.name}.",
                    )

        diagnostics.timeouts += 1
        if attempt <= retries:
            diagnostics.retries += 1

    diagnostics.last_error = f"Timeout waiting for response to seq_id={packet.seq_id}."
    return CommandResult(
        seq_id=packet.seq_id,
        delivery_state=CommandDeliveryState.TIMED_OUT,
        attempts=retries + 1,
        detail=diagnostics.last_error,
    )
