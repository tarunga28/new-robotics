#pragma once

// VISION-X ESP32 Safety Manager (Part 11)
// Safe startup (DISABLED), latched E-stop, communication watchdog, explicit enable/reset.

#include <cstdint>

namespace vision_x {

enum class SafetyState : uint8_t {
  DISARMED = 0,
  ENABLED = 1,
  ESTOPPED = 2,
  FAULTED = 3,
};

enum class SafetyFault : uint8_t {
  NONE = 0,
  UNCONFIGURED_ACTUATORS = 1,
  ESTOP_TRIGGERED = 2,
  COMM_WATCHDOG_TIMEOUT = 3,
  INVALID_COMMAND = 4,
};

class SafetyManager {
 public:
  SafetyManager() = default;

  SafetyState state() const { return state_; }
  SafetyFault last_fault() const { return last_fault_; }
  bool is_enabled() const { return state_ == SafetyState::ENABLED; }
  bool is_estopped() const { return state_ == SafetyState::ESTOPPED; }

  void set_handshake_complete(bool ok) { handshake_ok_ = ok; }
  void set_config_valid(bool ok) { config_valid_ = ok; }
  void set_hardware_estop_released(bool released) {
    hw_estop_released_ = released;
    if (!released) {
      trigger_estop();
    }
  }

  void feed_watchdog(uint32_t now_ms) { last_comm_ms_ = now_ms; }

  bool check_watchdog(uint32_t now_ms, uint32_t timeout_ms) {
    if (state_ != SafetyState::ENABLED) return true;
    if (timeout_ms > 0 && (now_ms - last_comm_ms_) > timeout_ms) {
      state_ = SafetyState::FAULTED;
      last_fault_ = SafetyFault::COMM_WATCHDOG_TIMEOUT;
      return false;
    }
    return true;
  }

  bool request_enable(uint32_t now_ms) {
    if (!config_valid_) {
      last_fault_ = SafetyFault::UNCONFIGURED_ACTUATORS;
      return false;
    }
    if (!handshake_ok_ || !hw_estop_released_) return false;
    if (state_ == SafetyState::ESTOPPED || state_ == SafetyState::FAULTED) return false;
    last_comm_ms_ = now_ms;
    state_ = SafetyState::ENABLED;
    return true;
  }

  void disable() {
    if (state_ == SafetyState::ENABLED) {
      state_ = SafetyState::DISARMED;
    }
  }

  void trigger_estop() {
    state_ = SafetyState::ESTOPPED;
    last_fault_ = SafetyFault::ESTOP_TRIGGERED;
  }

  bool reset_fault() {
    if (!hw_estop_released_) return false;
    state_ = SafetyState::DISARMED;
    last_fault_ = SafetyFault::NONE;
    return true;
  }

 private:
  SafetyState state_ = SafetyState::DISARMED;
  SafetyFault last_fault_ = SafetyFault::NONE;
  bool handshake_ok_ = false;
  bool config_valid_ = false;
  bool hw_estop_released_ = true;
  uint32_t last_comm_ms_ = 0;
};

}  // namespace vision_x
