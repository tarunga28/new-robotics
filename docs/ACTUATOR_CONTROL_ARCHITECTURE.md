# VISION-X Four-Servo Actuator Control Architecture (Part 11)

## 1. Overview
Part 11 implements independent four-servo control (`M1` Base, `M2` Shoulder, `M3` Elbow, `M4` Gripper) across both the ESP32 C++17 firmware (`firmware/esp32/`) and the Python FastAPI backend (`backend/app/actuators/`), reusing the verified Part 10 COBS + CRC-16/CCITT-FALSE serial protocol.

## 2. Backend Modules (`backend/app/actuators/`)
- `actuator_config.py`: Loads URDF limits for `M1..M4`; defaults to `calibrated=False` and `VISION_X_ALLOW_LIVE_HARDWARE=false`.
- `actuator_validation.py`: Validates finite 4-joint radian targets against configured limits (no silent clamping).
- `movement_controller.py`: Samples Part 5 `Trajectory` outputs into bounded Part 10 `SET_JOINT_TARGET` packets (`execute_trajectory_over_protocol`).
- `actuator_manager.py`: Thread-safe lifecycle, safety state (`DISABLED`, `ENABLED`, `ESTOPPED`, `FAULTED`), and diagnostics.

## 3. FastAPI Endpoints (`/api/v1/actuators/*`)
- `GET /api/v1/actuators/info`
- `GET /api/v1/actuators/status`
- `POST /api/v1/actuators/connect`
- `POST /api/v1/actuators/enable`
- `POST /api/v1/actuators/disable`
- `POST /api/v1/actuators/command`
- `POST /api/v1/actuators/stop`
- `POST /api/v1/actuators/reset-fault`
- `GET /api/v1/actuators/diagnostics`
