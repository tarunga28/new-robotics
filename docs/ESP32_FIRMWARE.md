# VISION-X ESP32 Firmware Architecture (Part 11)

## 1. File Layout (`firmware/esp32/`)
- `include/vision_x_protocol.h`: Part 10 COBS + CRC-16/CCITT-FALSE binary protocol.
- `include/vision_x_config.h`: Provisional ESP32 DevKit GPIO defaults (`18, 19, 21, 22`, E-stop input `34`), pin validation (rejects flash `6–11`, input-only `34–39` for outputs, boot-strapping `0, 2, 12, 15`, UART0 `1, 3`, and duplicates), and `ActuatorProfile` (`calibrated=false` by default).
- `include/vision_x_safety.h`: `SafetyManager` (safe startup `DISABLED`, latched E-stop, communication watchdog, explicit enable/reset).
- `include/vision_x_actuators.h` & `src/vision_x_actuators.cpp`: 4-servo millidegrees↔microsecond linear interpolation and velocity/acceleration rate limiting.
- `include/vision_x_servo_controller.h` & `src/vision_x_servo_controller.cpp`: Non-blocking time-based `tick(now_ms)` and Part 10 packet handler.
- `src/main.cpp`: ESP32 Arduino LEDC 50 Hz 16-bit PWM setup (safe 0-duty startup) and non-blocking serial + controller loop.

## 2. Compilation Status
- **Native C++17 (`g++ -std=c++17 -Wall -Wextra`)**: Compiled and unit-tested in `backend/tests/test_actuators.py`.
- **ESP32 Target (`pio` / `arduino-cli`)**: Not executed in this sandbox (neither PlatformIO nor Arduino CLI is installed).
