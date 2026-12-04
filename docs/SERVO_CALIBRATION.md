# VISION-X Four-Servo Calibration System (Part 12)

## 1. Overview
`backend/app/actuators/calibration/` provides per-motor calibration profiles for `M1` (Base), `M2` (Shoulder), `M3` (Elbow), and `M4` (Gripper). All profiles default to `status = "uncalibrated"` until physical measurements are supplied and validated.

## 2. Features
- Direction-aware (`+1` normal, `-1` inverted) radian↔microsecond mapping (`pulse_mapper.py`) matching `firmware/esp32/include/vision_x_calibration.h`.
- Strict validation (`calibration_validator.py`) rejecting non-finite values, inverted bounds, out-of-envelope pulse widths (`[400, 2600] µs`), and incompatible versions.
- Versioned JSON persistence (`calibration_storage.py`) with automatic `.bak` backup, explicit restore, and corruption/NaN rejection.
- **Physical Calibration Status**: **UNVERIFIED** (test-only simulated fixtures used in automated tests).
