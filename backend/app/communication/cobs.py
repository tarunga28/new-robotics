"""Consistent Overhead Byte Stuffing (COBS) encoder and decoder."""

from app.communication.communication_errors import COBSError
from app.communication.message_types import FRAME_DELIMITER


def cobs_encode(data: bytes) -> bytes:
    """Encode arbitrary bytes into a zero-free COBS frame (without trailing 0x00)."""
    out = bytearray()
    idx = 0
    length = len(data)
    while idx < length:
        code_idx = len(out)
        out.append(0)
        code = 1
        while idx < length and data[idx] != 0 and code < 0xFF:
            out.append(data[idx])
            idx += 1
            code += 1
        out[code_idx] = code
        if idx < length and data[idx] == 0:
            idx += 1
            if idx == length:
                out.append(1)
    if length == 0:
        out.append(1)
    return bytes(out)


def cobs_decode(frame: bytes) -> bytes:
    """Decode a zero-free COBS frame (without trailing 0x00)."""
    if not frame:
        raise COBSError("COBS frame is empty.")
    if FRAME_DELIMITER in frame:
        raise COBSError("COBS frame must not contain a 0x00 delimiter byte.")

    out = bytearray()
    idx = 0
    length = len(frame)
    while idx < length:
        code = frame[idx]
        if code == 0:
            raise COBSError("Unexpected zero code byte in COBS frame.")
        idx += 1
        copy_len = code - 1
        if idx + copy_len > length:
            raise COBSError("Truncated COBS block exceeds frame length.")
        out.extend(frame[idx : idx + copy_len])
        idx += copy_len
        if code < 0xFF and idx < length:
            out.append(0)
    return bytes(out)
