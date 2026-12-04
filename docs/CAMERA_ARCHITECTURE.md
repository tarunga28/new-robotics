# VISION-X Camera Integration & Image Capture Architecture (Part 7)

## 1. Overview

The VISION-X camera subsystem (`backend/app/vision/`) provides a hardware-independent camera abstraction, bounded continuous frame acquisition, frame validation, OpenCV image utilities, safe local image storage, and FastAPI endpoints.

## 2. Supported Camera Sources

- `test` (`TestCameraSource`): Deterministic synthetic BGR generator explicitly flagged `is_simulated=True` for headless development and automated testing.
- `image_file` (`ImageFileSource`): Local image loader (`cv2.imread`) serving immutable copies.
- `video_file` (`VideoFileSource`): Local video reader (`cv2.VideoCapture`) with EOF detection.
- `usb` (`OpenCVCameraSource`): USB/V4L2 camera adapter via OpenCV `VideoCapture` (implemented; requires physical USB camera for hardware verification).
- `picamera` (`PiCameraAdapter`): Optional Raspberry Pi 5 `Picamera2` adapter with lazy import so non-Pi hosts run without `picamera2` installed (implemented; requires Raspberry Pi 5 camera hardware for physical verification).

## 3. Colour-Space & Format Conventions

- Captured colour frames default to OpenCV **BGR** (`color_space="BGR"`).
- Explicit conversion helpers (`bgr_to_rgb`, `rgb_to_bgr`, `bgr_to_gray`, `resize_frame`, `encode_image`, `decode_image`) never mutate input frames in-place.
- Supported formats: `jpg`, `jpeg`, `png`, `bmp`.

## 4. Resource Management & Storage

- Continuous capture uses a daemon worker thread writing into a bounded `collections.deque(maxlen=buffer_size)`.
- `ImageStorage` saves captures inside the configured `captures/` directory (gitignored) with unique filenames, retention limits (`max_stored_images`), and strict path-traversal rejection.

## 5. FastAPI Endpoints

- `GET /api/v1/vision/camera/info`
- `GET /api/v1/vision/camera/status`
- `POST /api/v1/vision/camera/initialize`
- `POST /api/v1/vision/camera/capture`
- `GET /api/v1/vision/camera/frame`
- `POST /api/v1/vision/camera/stop`
- `POST /api/v1/vision/image/validate`
