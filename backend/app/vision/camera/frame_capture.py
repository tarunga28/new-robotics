"""Bounded frame capture and continuous background acquisition worker."""

from __future__ import annotations

import threading
import time
from collections import deque

from app.vision.camera.camera_errors import CameraDisconnectedError, CaptureTimeoutError
from app.vision.camera.camera_interface import CameraInterface
from app.vision.camera.camera_metadata import CapturedFrame


class FrameCaptureService:
    """Manages single-frame capture and bounded continuous background acquisition."""

    def __init__(self, source: CameraInterface, *, buffer_size: int = 4, fps: float = 30.0) -> None:
        self._source = source
        self._buffer: deque[CapturedFrame] = deque(maxlen=max(1, buffer_size))
        self._interval = 1.0 / max(1.0, fps)
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_error: str | None = None

    @property
    def buffer_length(self) -> int:
        with self._lock:
            return len(self._buffer)

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def last_error(self) -> str | None:
        return self._last_error

    def start_continuous(self) -> None:
        with self._lock:
            if self.is_running:
                return
            self._stop_event.clear()
            self._last_error = None
            self._source.start()
            self._thread = threading.Thread(
                target=self._capture_loop, name="vision-x-frame-capture", daemon=True
            )
            self._thread.start()

    def _capture_loop(self) -> None:
        while not self._stop_event.is_set():
            t0 = time.perf_counter()
            try:
                captured = self._source.read_frame()
                with self._lock:
                    self._buffer.append(captured)
            except CameraDisconnectedError as exc:
                self._last_error = str(exc)
                break
            except Exception as exc:
                self._last_error = str(exc)
                break
            elapsed = time.perf_counter() - t0
            sleep_time = max(0.0, self._interval - elapsed)
            if sleep_time > 0.0:
                self._stop_event.wait(sleep_time)

    def get_latest_frame(self, timeout_s: float = 1.0) -> CapturedFrame:
        deadline = time.perf_counter() + max(0.01, timeout_s)
        while time.perf_counter() <= deadline:
            with self._lock:
                if self._buffer:
                    return self._buffer[-1]
            if not self.is_running and self._last_error:
                raise CameraDisconnectedError(self._last_error)
            time.sleep(0.005)
        raise CaptureTimeoutError(f"No frame received within {timeout_s:.2f}s.")

    def capture_single(self) -> CapturedFrame:
        captured = self._source.capture_image()
        with self._lock:
            self._buffer.append(captured)
        return captured

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
        self._source.stop()
