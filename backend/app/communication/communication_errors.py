"""Structured exception hierarchy for VISION-X communication protocol (Part 10)."""


class CommunicationError(Exception):
    """Base exception for all VISION-X communication errors."""


class COBSError(CommunicationError):
    """Raised when COBS encoding or decoding encounters malformed data."""


class CRCError(CommunicationError):
    """Raised when packet CRC-16 verification fails."""


class PacketFormatError(CommunicationError):
    """Raised when a packet violates version, length, or structural rules."""


class MessageValidationError(CommunicationError):
    """Raised when a message type or payload fails validation."""


class SequenceError(CommunicationError):
    """Raised on invalid or unexpected sequence number handling."""


class CommunicationTimeoutError(CommunicationError):
    """Raised when an expected acknowledgement or handshake times out."""


class TransportError(CommunicationError):
    """Raised when the underlying serial or simulated transport fails."""


class NotConnectedError(CommunicationError):
    """Raised when an operation requires an active connection."""
