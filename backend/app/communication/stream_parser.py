"""Bounded streaming COBS frame parser with corruption recovery."""

from app.communication.communication_errors import COBSError, CRCError, CommunicationError
from app.communication.communication_types import CommunicationDiagnostics
from app.communication.message_types import FRAME_DELIMITER, MAX_COBS_FRAME_SIZE
from app.communication.packet import Packet
from app.communication.packet_decoder import decode_frame


class StreamParser:
    """Accumulates arbitrary serial chunks and yields validated Packets."""

    def __init__(
        self,
        *,
        max_frame_size: int = MAX_COBS_FRAME_SIZE,
        diagnostics: CommunicationDiagnostics | None = None,
    ) -> None:
        self._max_frame_size = max_frame_size
        self._buf = bytearray()
        self._overflowed = False
        self._diagnostics = diagnostics

    def reset(self) -> None:
        self._buf.clear()
        self._overflowed = False

    def feed(self, chunk: bytes) -> list[Packet]:
        """Feed incoming bytes and return all complete, valid Packets."""
        if self._diagnostics is not None:
            self._diagnostics.bytes_rx += len(chunk)

        packets: list[Packet] = []
        for byte in chunk:
            if byte == FRAME_DELIMITER:
                if self._overflowed:
                    self._buf.clear()
                    self._overflowed = False
                    if self._diagnostics is not None:
                        self._diagnostics.invalid_packets_rx += 1
                        self._diagnostics.last_error = "Oversized frame discarded."
                    continue
                if not self._buf:
                    # Empty delimiter / inter-frame zero byte: ignore gracefully
                    continue
                frame = bytes(self._buf)
                self._buf.clear()
                try:
                    pkt = decode_frame(frame)
                    if self._diagnostics is not None:
                        self._diagnostics.valid_packets_rx += 1
                    packets.append(pkt)
                except COBSError as exc:
                    if self._diagnostics is not None:
                        self._diagnostics.cobs_failures += 1
                        self._diagnostics.invalid_packets_rx += 1
                        self._diagnostics.last_error = str(exc)
                except CRCError as exc:
                    if self._diagnostics is not None:
                        self._diagnostics.crc_failures += 1
                        self._diagnostics.invalid_packets_rx += 1
                        self._diagnostics.last_error = str(exc)
                except CommunicationError as exc:
                    if self._diagnostics is not None:
                        self._diagnostics.invalid_packets_rx += 1
                        self._diagnostics.last_error = str(exc)
            else:
                if self._overflowed:
                    continue
                if len(self._buf) >= self._max_frame_size:
                    self._overflowed = True
                    self._buf.clear()
                else:
                    self._buf.append(byte)
        return packets
