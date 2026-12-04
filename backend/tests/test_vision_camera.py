"""Hardware-independent unit and integration tests for Part 7 camera & image utilities."""

import time
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.vision import (
    ImageStorage,
    bgr_to_gray,
    bgr_to_rgb,
    decode_image,
    encode_image,
    get_image_dimensions,
    resize_frame,
    rgb_to_bgr,
)
from app.vision.camera import (
    CameraConfig,
    CameraDisconnectedError,
    CameraInitError,
    CameraManager,
    CameraNotFoundError,
    CaptureError,
    InvalidFrameError,
    UnsupportedFormatError,
    validate_frame,
)


def test_camera_manager_lifecycle_and_bounded_buffer(tmp_path: Path) -> None:
    cfg = CameraConfig(
        source_type="test",
        width=160,
        height=120,
        fps=60.0,
        buffer_size=3,
        output_dir=tmp_path / "captures",
        max_stored_images=2,
    )
    mgr = CameraManager(cfg)
    status = mgr.initialize(start_continuous=True)
    assert status["initialized"] is True
    assert status["is_simulated"] is True
    assert status["running"] is True

    time.sleep(0.1)
    latest = mgr.get_latest_frame(timeout_s=1.0)
    assert latest.metadata.width == 160
    assert latest.metadata.height == 120
    assert latest.metadata.color_space == "BGR"
    assert latest.metadata.frame_number >= 1
    assert mgr.get_status()["buffer_length"] <= 3

    # Save 3 images -> retention keeps max 2
    for _ in range(3):
        _, saved = mgr.capture_image(save=True)
        assert saved is not None and saved.is_file()
        time.sleep(0.01)
    stored_files = list((tmp_path / "captures").iterdir())
    assert len(stored_files) == 2

    mgr.stop()
    assert mgr.get_status()["running"] is False
    mgr.release()
    assert mgr.get_status()["initialized"] is False


def test_invalid_source_and_picamera_non_pi_handling() -> None:
    mgr = CameraManager()
    with pytest.raises(UnsupportedFormatError):
        mgr.initialize(CameraConfig(source_type="invalid_source"))
    with pytest.raises(CameraInitError):
        mgr.initialize(CameraConfig(source_type="picamera"))


def test_frame_validator_rejects_invalid_frames() -> None:
    with pytest.raises(InvalidFrameError):
        validate_frame(None)
    with pytest.raises(InvalidFrameError):
        validate_frame(np.array([], dtype=np.uint8))
    with pytest.raises(InvalidFrameError):
        validate_frame(np.zeros((10, 10, 5), dtype=np.uint8))  # bad channels
    with pytest.raises(InvalidFrameError):
        validate_frame(np.zeros((10, 10, 3), dtype=np.int64))  # bad dtype
    with pytest.raises(InvalidFrameError):
        bad_float = np.zeros((10, 10, 3), dtype=np.float32)
        bad_float[0, 0, 0] = float("nan")
        validate_frame(bad_float)
    with pytest.raises(InvalidFrameError):
        validate_frame(np.zeros((10, 20, 3), dtype=np.uint8), expected_width=99)


def test_opencv_image_utilities_and_immutability() -> None:
    bgr = np.zeros((40, 60, 3), dtype=np.uint8)
    bgr[:, :, 0] = 10   # B
    bgr[:, :, 1] = 100  # G
    bgr[:, :, 2] = 200  # R
    orig_copy = bgr.copy()

    rgb = bgr_to_rgb(bgr)
    assert np.array_equal(bgr, orig_copy)  # original not mutated
    assert int(rgb[0, 0, 0]) == 200 and int(rgb[0, 0, 2]) == 10

    back_bgr = rgb_to_bgr(rgb)
    assert np.array_equal(back_bgr, bgr)

    gray = bgr_to_gray(bgr)
    assert gray.shape == (40, 60)

    resized = resize_frame(bgr, 30, 20)
    assert get_image_dimensions(resized) == {"width": 30, "height": 20, "channels": 3}

    for fmt in ("jpg", "png", "bmp"):
        encoded = encode_image(bgr, fmt)
        decoded = decode_image(encoded)
        assert decoded.shape == (40, 60, 3)

    with pytest.raises(UnsupportedFormatError):
        encode_image(bgr, "tiff")


def test_image_and_video_file_sources_and_storage_security(tmp_path: Path) -> None:
    # 1. Valid image file
    img = np.full((64, 80, 3), 128, dtype=np.uint8)
    img_path = tmp_path / "sample.png"
    cv2.imwrite(str(img_path), img)

    mgr = CameraManager()
    mgr.initialize(CameraConfig(source_type="image_file", source_path=str(img_path)))
    cap, _ = mgr.capture_image()
    assert cap.metadata.width == 80 and cap.metadata.height == 64
    mgr.release()

    # Missing & corrupted image
    with pytest.raises(CameraNotFoundError):
        mgr.initialize(CameraConfig(source_type="image_file", source_path=str(tmp_path / "nope.png")))
    corrupt_path = tmp_path / "corrupt.png"
    corrupt_path.write_bytes(b"not-a-real-png")
    with pytest.raises(InvalidFrameError):
        mgr.initialize(CameraConfig(source_type="image_file", source_path=str(corrupt_path)))

    # 2. Valid video file & EOF detection
    vid_path = tmp_path / "clip.avi"
    writer = cv2.VideoWriter(str(vid_path), cv2.VideoWriter_fourcc(*"MJPG"), 10.0, (64, 48))
    for i in range(3):
        writer.write(np.full((48, 64, 3), i * 50, dtype=np.uint8))
    writer.release()

    mgr.initialize(CameraConfig(source_type="video_file", source_path=str(vid_path)))
    for expected_idx in (1, 2, 3):
        c, _ = mgr.capture_image()
        assert c.metadata.frame_number == expected_idx
    with pytest.raises(CameraDisconnectedError):
        mgr.capture_image()  # EOF
    mgr.release()

    # 3. Path traversal rejection in ImageStorage
    storage = ImageStorage(tmp_path / "safe_dir")
    with pytest.raises(CaptureError):
        storage.resolve_safe_path("../sample.png")
