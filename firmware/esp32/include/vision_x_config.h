#pragma once

// VISION-X ESP32 Four-Servo Configuration (Part 11)
// Provisional ESP32 DevKit GPIO assignments avoid flash pins (6-11),
// input-only pins (34-39) for outputs, and boot-strapping pins (0, 2, 12, 15).
// All actuator profiles default to calibrated=false until real hardware
// calibration is supplied.

#include <cstdint>
#include "vision_x_protocol.h"

namespace vision_x {

static constexpr uint16_t DEFAULT_PWM_FREQ_HZ = 50;
static constexpr uint32_t DEFAULT_CONTROL_PERIOD_MS = 20;
static constexpr uint32_t DEFAULT_WATCHDOG_TIMEOUT_MS = 1000;

// Provisional ESP32 DevKit-compatible GPIO defaults (configurable, not proof of wiring)
static constexpr int8_t DEFAULT_SERVO_PINS[ACTUATOR_COUNT] = {18, 19, 21, 22};
static constexpr int8_t DEFAULT_ESTOP_INPUT_PIN = 34;  // Input-only pin suitable for NC E-stop
static constexpr int8_t DEFAULT_SERVO_PWR_EN_PIN = -1; // Optional (-1 = unused)

inline bool is_valid_esp32_servo_output_pin(int8_t pin) {
  if (pin < 0 || pin > 33) return false;          // 34-39 are input-only
  if (pin >= 6 && pin <= 11) return false;        // SPI flash pins
  if (pin == 0 || pin == 2 || pin == 12 || pin == 15) return false;  // Boot-strapping
  if (pin == 1 || pin == 3) return false;         // UART0 TX/RX
  return true;
}

struct ActuatorProfile {
  int8_t gpio_pin = -1;
  bool calibrated = false;
  int32_t min_mdeg = 0;
  int32_t max_mdeg = 0;
  uint16_t min_pulse_us = 0;
  uint16_t max_pulse_us = 0;
  int32_t max_vel_mdeg_per_s = 60000;   // 60 deg/s software default
  int32_t max_accel_mdeg_per_s2 = 120000; // 120 deg/s^2 software default

  bool is_valid() const {
    if (!is_valid_esp32_servo_output_pin(gpio_pin)) return false;
    if (!calibrated) return false;
    if (min_mdeg >= max_mdeg) return false;
    if (min_mdeg < MIN_JOINT_MILLIDEG || max_mdeg > MAX_JOINT_MILLIDEG) return false;
    if (min_pulse_us < 400 || max_pulse_us > 2600 || min_pulse_us >= max_pulse_us) return false;
    if (max_vel_mdeg_per_s <= 0 || max_accel_mdeg_per_s2 <= 0) return false;
    return true;
  }
};

struct FirmwareConfig {
  ActuatorProfile actuators[ACTUATOR_COUNT];
  int8_t estop_pin = DEFAULT_ESTOP_INPUT_PIN;
  int8_t servo_power_en_pin = DEFAULT_SERVO_PWR_EN_PIN;
  uint16_t pwm_freq_hz = DEFAULT_PWM_FREQ_HZ;
  uint32_t control_period_ms = DEFAULT_CONTROL_PERIOD_MS;
  uint32_t watchdog_timeout_ms = DEFAULT_WATCHDOG_TIMEOUT_MS;

  FirmwareConfig() {
    for (int i = 0; i < ACTUATOR_COUNT; ++i) {
      actuators[i].gpio_pin = DEFAULT_SERVO_PINS[i];
      actuators[i].calibrated = false;
    }
  }

  bool has_unique_valid_pins() const {
    for (int i = 0; i < ACTUATOR_COUNT; ++i) {
      if (!is_valid_esp32_servo_output_pin(actuators[i].gpio_pin)) return false;
      for (int j = i + 1; j < ACTUATOR_COUNT; ++j) {
        if (actuators[i].gpio_pin == actuators[j].gpio_pin) return false;
      }
    }
    return true;
  }

  bool is_fully_calibrated_and_valid() const {
    if (!has_unique_valid_pins()) return false;
    for (int i = 0; i < ACTUATOR_COUNT; ++i) {
      if (!actuators[i].is_valid()) return false;
    }
    return true;
  }
};

}  // namespace vision_x
