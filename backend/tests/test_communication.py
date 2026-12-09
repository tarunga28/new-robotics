"""Comprehensive hardware-independent tests for Part 10 communication protocol."""

import math
import random
import struct
import subprocess
from pathlib import Path

import pytest

from app.communication import (
    COBSError,
    CRCError,
    CommandDeliveryState,
    CommunicationConfig,
    CommunicationDiagnostics,
    CommunicationTimeoutError,
    ConnectionManager,
    ConnectionState,
    MAX_COBS_FRAME_SIZE,
    MAX_PAYLOAD_SIZE,
    MessageType,
    MessageValidationError,
    Packet,
    PacketFormatError,
    SequenceManager,
    SimulatorTransport,
    StreamParser,
    TransportError,
    cobs_decode,
    cobs_encode,
    crc16_ccitt_false,
    decode_frame,
    decode_joint_targets,
    decode_packet_raw,
    encode_frame,
    encode_joint_targets,
    encode_packet_raw,
    radians_to_millidegrees,
)
from tests.cpp_tools import cpp_compiler


def test_cobs_encoding_decoding_and_errors() -> None:
    # Empty, single zero, consecutive zeros, long nonzero (>254), random binary
    vectors = [
        b"",
        b"\x00",
        b"\x00\x00\x00",
        b"\x11\x22\x00\x33",
        bytes(range(1, 255)) + b"\xAA\xBB",
        bytes([random.Random(42).randrange(0, 256) for _ in range(248)]),
    ]
    for data in vectors:
        enc = cobs_encode(data)
        assert 0 not in enc
        assert cobs_decode(enc) == data

    with pytest.raises(COBSError):
        cobs_decode(b"")
    with pytest.raises(COBSError):
        cobs_decode(b"\x05\x01\x02")  # truncated
    with pytest.raises(COBSError):
        cobs_decode(b"\x02\x00")  # embedded zero


def test_crc16_ccitt_false_vectors() -> None:
    assert crc16_ccitt_false(b"123456789") == 0x29B1
    assert crc16_ccitt_false(b"") == 0xFFFF
    assert crc16_ccitt_false(b"\x00") != 0xFFFF
    assert crc16_ccitt_false(b"VISION-X") != crc16_ccitt_false(b"VISION-Y")


def test_packet_encoding_decoding_and_validation() -> None:
    pkt = Packet(msg_type=MessageType.PING, seq_id=42, payload=struct.pack("<I", 123456))
    raw = encode_packet_raw(pkt)
    assert decode_packet_raw(raw) == pkt

    # Corrupted CRC
    bad_crc = raw[:-1] + bytes([raw[-1] ^ 0xFF])
    with pytest.raises(CRCError):
        decode_packet_raw(bad_crc)

    # Wrong version
    bad_ver = bytes([99]) + raw[1:]
    with pytest.raises(PacketFormatError):
        decode_packet_raw(bad_ver)

    # Unknown message type
    unk_body = struct.pack("<BBHH", 1, 0xFE, 1, 0)
    unk_raw = unk_body + struct.pack("<H", crc16_ccitt_false(unk_body))
    with pytest.raises(MessageValidationError):
        decode_packet_raw(unk_raw)

    # Oversized payload rejected
    with pytest.raises(PacketFormatError):
        encode_packet_raw(Packet(msg_type=MessageType.HELLO, seq_id=1, payload=b"A" * (MAX_PAYLOAD_SIZE + 1)))

    # 4-joint target encoding & out-of-range rejection (no silent clamping)
    payload = encode_joint_targets([0.0, math.pi / 2, -math.pi / 4, 0.5])
    mdegs = decode_joint_targets(payload)
    assert mdegs == (0, 90000, -45000, 28648)

    with pytest.raises(MessageValidationError):
        encode_joint_targets([0.0, 0.0, 0.0])  # only 3 joints
    with pytest.raises(MessageValidationError):
        radians_to_millidegrees(10.0)  # > pi rad
    with pytest.raises(MessageValidationError):
        radians_to_millidegrees(float("nan"))


def test_stream_parser_partial_multi_corruption_and_overflow() -> None:
    diag = CommunicationDiagnostics()
    parser = StreamParser(diagnostics=diag)

    p1 = Packet(msg_type=MessageType.HELLO, seq_id=1)
    p2 = Packet(msg_type=MessageType.PING, seq_id=2, payload=struct.pack("<I", 999))
    f1 = encode_frame(p1)
    f2 = encode_frame(p2)

    # Split frame across reads
    assert parser.feed(f1[:4]) == []
    assert parser.feed(f1[4:]) == [p1]

    # Multiple frames + garbage + oversized frame + recovery
    garbage = b"\x05\x01\x00"  # malformed COBS
    oversized = b"\x02" * (MAX_COBS_FRAME_SIZE + 20) + b"\x00"
    recovered = parser.feed(garbage + oversized + f1 + f2)
    assert recovered == [p1, p2]
    assert diag.cobs_failures >= 1
    assert diag.invalid_packets_rx >= 2
    assert diag.valid_packets_rx == 3


def test_sequence_manager_rollover_and_duplicates() -> None:
    sm = SequenceManager(window_size=4, initial_seq=0xFFFE)
    assert sm.next_seq() == 0xFFFE
    assert sm.next_seq() == 0xFFFF
    assert sm.next_seq() == 0x0000

    assert sm.record_rx(10) is True
    assert sm.record_rx(10) is False  # duplicate
    for s in (11, 12, 13, 14):
        assert sm.record_rx(s) is True
    # 10 was evicted from bounded window of 4
    assert sm.is_duplicate_rx(10) is False


def test_connection_manager_simulator_retries_and_errors() -> None:
    cfg = CommunicationConfig(ack_timeout_s=0.05, handshake_timeout_s=0.1, max_retries=2)
    sim = SimulatorTransport(drop_next_responses=1)  # force 1 retry during HELLO
    mgr = ConnectionManager(cfg)

    hs = mgr.connect(transport=sim)
    assert mgr.state == ConnectionState.CONNECTED
    assert mgr.is_simulated is True
    assert hs.actuator_count == 4
    assert hs.motor_control_enabled is False
    assert mgr.diagnostics.retries == 1

    # PING/PONG
    ping_res = mgr.ping()
    assert ping_res.delivery_state == CommandDeliveryState.ACKNOWLEDGED
    assert ping_res.rtt_ms is not None

    # STATUS
    st_res = mgr.request_status()
    assert st_res.delivery_state == CommandDeliveryState.ACKNOWLEDGED
    assert st_res.extra["actuator_count"] == 4
    assert st_res.extra["motor_control_enabled"] is False

    # 4-joint target accepted (not executed)
    jt_res = mgr.send_joint_targets([0.1, -0.2, 0.3, 0.0])
    assert jt_res.delivery_state == CommandDeliveryState.ACCEPTED

    # Emergency stop blocks subsequent joint targets
    es_res = mgr.send_emergency_stop()
    assert es_res.delivery_state == CommandDeliveryState.ACCEPTED
    rej_res = mgr.send_joint_targets([0.0, 0.0, 0.0, 0.0])
    assert rej_res.delivery_state == CommandDeliveryState.REJECTED

    # Simulated write failure
    sim.fail_writes = True
    with pytest.raises(TransportError):
        mgr.ping()

    mgr.disconnect()
    assert mgr.state == ConnectionState.DISCONNECTED

    # Timeout when all responses dropped
    sim_dead = SimulatorTransport(drop_next_responses=10)
    with pytest.raises(CommunicationTimeoutError):
        mgr.connect(transport=sim_dead)


def test_python_cpp_cross_language_protocol_compatibility(tmp_path: Path) -> None:
    """Compile firmware/esp32/include/vision_x_protocol.h with g++ and verify byte-exact parity."""
    header_dir = Path(__file__).resolve().parents[2] / "firmware" / "esp32" / "include"
    cpp_src = tmp_path / "cross_test.cpp"
    cpp_bin = tmp_path / "cross_test"

    # Generate Python-encoded PING and SET_JOINT_TARGET frames
    ping_pkt = Packet(msg_type=MessageType.PING, seq_id=7, payload=struct.pack("<I", 0x11223344))
    ping_frame = encode_frame(ping_pkt)
    jt_pkt = Packet(
        msg_type=MessageType.SET_JOINT_TARGET,
        seq_id=8,
        payload=encode_joint_targets([0.0, math.pi / 2, -math.pi / 4, 0.5]),
    )
    jt_frame = encode_frame(jt_pkt)

    ping_hex = ", ".join(f"0x{b:02X}" for b in ping_frame[:-1])
    jt_hex = ", ".join(f"0x{b:02X}" for b in jt_frame[:-1])

    cpp_src.write_text(
        f"""
#include <cassert>
#include <iostream>
#include "vision_x_protocol.h"

int main() {{
  const uint8_t vec[] = {{'1','2','3','4','5','6','7','8','9'}};
  assert(vision_x::crc16_ccitt_false(vec, 9) == 0x29B1);

  vision_x::ProtocolReceiver rx;
  vision_x::Packet pkt, resp;

  const uint8_t ping_frame[] = {{{ping_hex}}};
  assert(vision_x::decode_packet_frame(ping_frame, sizeof(ping_frame), pkt) == vision_x::ProtocolErrorCode::NONE);
  assert(pkt.seq_id == 7);
  assert(rx.handle_packet(pkt, resp));
  assert(resp.msg_type == static_cast<uint8_t>(vision_x::MessageType::PONG));
  uint8_t tx_buf[vision_x::MAX_COBS_FRAME_SIZE + 1];
  size_t tx_len = vision_x::encode_packet_frame(resp, tx_buf, sizeof(tx_buf));
  assert(tx_len > 0);
  for (size_t i = 0; i < tx_len; ++i) {{
    printf("%02X", tx_buf[i]);
  }}
  printf("\\n");

  const uint8_t jt_frame[] = {{{jt_hex}}};
  assert(vision_x::decode_packet_frame(jt_frame, sizeof(jt_frame), pkt) == vision_x::ProtocolErrorCode::NONE);
  assert(pkt.seq_id == 8);
  assert(rx.handle_packet(pkt, resp));
  assert(resp.msg_type == static_cast<uint8_t>(vision_x::MessageType::COMMAND_ACK));
  return 0;
}}
""",
        encoding="utf-8",
    )

    compile_res = subprocess.run(
        [cpp_compiler(), "-std=c++17", "-Wall", "-Wextra", f"-I{header_dir}", str(cpp_src), "-o", str(cpp_bin)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert compile_res.returncode == 0

    run_res = subprocess.run([str(cpp_bin)], capture_output=True, text=True, check=True)
    cpp_pong_frame = bytes.fromhex(run_res.stdout.strip())
    assert cpp_pong_frame[-1] == 0x00
    decoded_pong = decode_frame(cpp_pong_frame[:-1])
    assert decoded_pong.msg_type == MessageType.PONG
    assert decoded_pong.seq_id == 7
    assert decoded_pong.payload == struct.pack("<I", 0x11223344)
