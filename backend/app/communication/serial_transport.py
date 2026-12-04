"""Abstract transport interface and PySerial USB serial transport."""

from abc import ABC, abstractmethod
import threading

import serial

from app.communication.communication_config import CommunicationConfig
from app.communication.communication_errors import TransportError


class BaseTransport(ABC):
    """Abstract byte-stream transport for dependency injection."""

    @property
    @abstractmethod
    def is_open(self) -> bool:
        ...

    @property
    @abstractmethod
    def is_simulated(self) -> bool:
        ...

    @property
    @abstractmethod
    def transport_name(self) -> str:
        ...

    @abstractmethod
    def open(self) -> None:
        ...

    @abstractmethod
    def close(self) -> None:
        ...

    @abstractmethod
    def write(self, data: bytes) -> int:
        ...

    @abstractmethod
    def read(self, max_bytes: int = 256) -> bytes:
        ...


class SerialTransport(BaseTransport):
    """Thread-safe USB serial transport backed by PySerial."""

    def __init__(self, config: CommunicationConfig) -> None:
        self._config = config
        self._serial: serial.Serial | None = None
        self._write_lock = threading.Lock()

    @property
    def is_open(self) -> bool:
        return self._serial is not None and self._serial.is_open

    @property
    def is_simulated(self) -> bool:
        return False

    @property
    def transport_name(self) -> str:
        return f"serial:{self._config.device_path or 'unconfigured'}"

    def open(self) -> None:
        if not self._config.device_path:
            raise TransportError("Serial device_path is not configured.")
        try:
            self._serial = serial.Serial(
                port=self._config.device_path,
                baudrate=self._config.baud_rate,
                timeout=self._config.read_timeout_s,
                write_timeout=self._config.write_timeout_s,
            )
        except (serial.SerialException, OSError) as exc:
            self._serial = None
            raise TransportError(f"Failed to open serial port {self._config.device_path}: {exc}") from exc

    def close(self) -> None:
        if self._serial is not None:
            try:
                if self._serial.is_open:
                    self._serial.close()
            finally:
                self._serial = None

    def write(self, data: bytes) -> int:
        if not self.is_open or self._serial is None:
            raise TransportError("Serial port is not open.")
        with self._write_lock:
            try:
                written = self._serial.write(data)
                self._serial.flush()
                return int(written or 0)
            except (serial.SerialException, OSError) as exc:
                raise TransportError(f"Serial write failed: {exc}") from exc

    def read(self, max_bytes: int = 256) -> bytes:
        if not self.is_open or self._serial is None:
            raise TransportError("Serial port is not open.")
        try:
            return bytes(self._serial.read(max_bytes))
        except (serial.SerialException, OSError) as exc:
            raise TransportError(f"Serial read failed: {exc}") from exc
