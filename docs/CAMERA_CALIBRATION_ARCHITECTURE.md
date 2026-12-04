# VISION-X Camera Calibration & Pixel-to-World Architecture (Part 9)

## 1. Overview
Part 9 introduces a hardware-independent camera calibration and pixel-to-world coordinate transformation subsystem in `backend/app/vision/calibration/`. It bridges Part 8 OpenCV object detections (top-left pixel coordinates `(u, v)`) into the Part 2/3/4 `robot_base` coordinate frame in metres.

## 2. Module Layout
| Module | Responsibility |
|---|---|
| `calibration_errors.py` | Structured calibration exception hierarchy (`NotCalibratedError`, `InvalidCalibrationDataError`, `CalibrationValidationError`, `ResolutionMismatchError`, `WorkspaceBoundaryError`) |
| `calibration_config.py` | Configurable thresholds (minimum views/points, max reprojection error, max homography RMSE, max condition number, RANSAC threshold) |
| `calibration_types.py` | Typed dataclasses (`IntrinsicCalibrationData`, `PlanarCalibrationData`, `CalibrationBundle`, `WorldCoordinateResult`) |
| `intrinsic_calibration.py` | Chessboard object-point generation and OpenCV `cv2.calibrateCamera` intrinsic calibration |
| `distortion_correction.py` | Non-destructive image undistortion (`cv2.undistort`) and point undistortion (`cv2.undistortPoints`) |
| `reprojection.py` | Planar homography reprojection error and RMSE computation |
| `homography.py` | RANSAC homography estimation with collinearity, singularity, and condition-number validation |
| `planar_calibration.py` | Planar workspace calibration (`pixel -> robot_base XY` at `workspace_z_m`) |
| `pixel_to_world.py` | Pixel↔World conversion and Part 8 `DetectedObject` / `DetectionResult` batch transformation |
| `calibration_validator.py` | Bundle validation against configured quality thresholds |
| `calibration_storage.py` | Versioned JSON persistence (`save_calibration_bundle` / `load_calibration_bundle`) |
| `camera_calibration.py` | Thread-safe `CalibrationManager` and `shared_calibration_manager` |

## 3. Monocular 3D Depth Limitation
A single monocular camera with planar homography can only determine exact 3D `(X, Y, Z)` coordinates for objects resting on the calibrated workspace plane (`z = workspace_z_m`, `depth_known = true`). For off-plane objects (`on_workspace_plane = false`), the system returns `z: null`, `depth_known: false`, and an explicit `depth_note` rather than fabricating 3D depth.

## 4. API Endpoints
- `GET /api/v1/vision/calibration/info`
- `GET /api/v1/vision/calibration/status`
- `POST /api/v1/vision/calibration/intrinsic`
- `POST /api/v1/vision/calibration/planar`
- `POST /api/v1/vision/calibration/validate`
- `POST /api/v1/vision/calibration/reset`
- `POST /api/v1/vision/coordinates/pixel-to-world`
- `POST /api/v1/vision/coordinates/world-to-pixel`
- `POST /api/v1/vision/coordinates/detections`
