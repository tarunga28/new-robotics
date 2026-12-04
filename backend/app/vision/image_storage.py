"""Safe, bounded local image storage for VISION-X captures."""

from __future__ import annotations

import uuid
from pathlib import Path

import numpy as np

from app.vision.camera.camera_config import SUPPORTED_IMAGE_FORMATS
from app.vision.camera.camera_errors import CaptureError, UnsupportedFormatError
from app.vision.image_utils import encode_image


class ImageStorage:
    """Manages saving and retaining captured images inside a permitted directory."""

    def __init__(self, output_dir: Path | str, max_stored_images: int = 50) -> None:
        self._output_dir = Path(output_dir).resolve()
        self._max_stored_images = max(1, int(max_stored_images))

    @property
    def output_dir(self) -> Path:
        return self._output_dir

    def save_frame(self, frame: np.ndarray, image_format: str = "jpg", prefix: str = "capture") -> Path:
        """Save a validated frame with a unique safe filename and enforce retention."""
        fmt = image_format.strip().lower().lstrip(".")
        if fmt not in SUPPORTED_IMAGE_FORMATS:
            raise UnsupportedFormatError(f"Unsupported image format '{image_format}'.")

        encoded = encode_image(frame, fmt)
        safe_prefix = "".join(c for c in prefix if c.isalnum() or c in ("-", "_")) or "capture"
        filename = f"{safe_prefix}_{uuid.uuid4().hex[:12]}.{fmt}"

        try:
            self._output_dir.mkdir(parents=True, exist_ok=True)
            dest = (self._output_dir / filename).resolve()
            if dest.parent != self._output_dir:
                raise CaptureError("Refusing to write outside configured storage directory.")
            dest.write_bytes(encoded)
        except OSError as exc:
            raise CaptureError(f"Failed to write captured image: {exc}") from exc

        self._enforce_retention()
        return dest

    def resolve_safe_path(self, filename: str) -> Path:
        """Resolve a filename strictly inside output_dir (prevents path traversal)."""
        candidate = (self._output_dir / Path(filename).name).resolve()
        if candidate.parent != self._output_dir or Path(filename).name != filename:
            raise CaptureError("Invalid filename: path traversal is not permitted.")
        if not candidate.is_file():
            raise CaptureError(f"Stored image '{filename}' not found.")
        return candidate

    def _enforce_retention(self) -> None:
        files = sorted(
            (p for p in self._output_dir.iterdir() if p.is_file()),
            key=lambda p: p.stat().st_mtime,
        )
        excess = len(files) - self._max_stored_images
        for old_file in files[: max(0, excess)]:
            try:
                old_file.unlink()
            except OSError:
                pass
