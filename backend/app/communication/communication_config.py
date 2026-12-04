"""Configurable parameters for VISION-X USB serial communication."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CommunicationConfig:
    """Serial and protocol configuration with safe, bounded defaults."""

    device_path: str | None = None
    baud_rate: int = 115200
    read_timeout_s: float = 0.05
    write_timeout_s: float = 0.2
    ack_timeout_s: float = 0.5
    handshake_timeout_s: float = 1.0
    reconnect_delay_s: float = 0.5
    max_retries: int = 3
    max_payload_size: int = 240
    max_rx_buffer_size: int = 1024
    max_tracked_sequences: int = 64
    use_simulator: bool = False
