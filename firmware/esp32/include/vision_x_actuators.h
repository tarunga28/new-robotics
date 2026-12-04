#pragma once

// VISION-X Four-Servo Actuator Bank (M1..M4) with velocity/acceleration limiting.

#include <cstdint>
#include "vision_x_config.h"

namespace vision_x {

class ActuatorBank {
 public:
  explicit ActuatorBank(const FirmwareConfig& config) : config_(config) {
    for (int i = 0; i < ACTUATOR_COUNT; ++i) {
      target_mdeg_[i] = 0;
      commanded_mdeg_[i] = 0;
      velocity_mdeg_s_[i] = 0.0f;
      pulse_us_[i] = 0;
    }
  }

  bool validate_targets(const int32_t targets_mdeg[ACTUATOR_COUNT]) const;
  bool set_targets(const int32_t targets_mdeg[ACTUATOR_COUNT]);
  void update(float dt_s);
  uint16_t mdeg_to_pulse_us(int idx, int32_t mdeg) const;

  int32_t target_mdeg(int idx) const { return target_mdeg_[idx]; }
  int32_t commanded_mdeg(int idx) const { return commanded_mdeg_[idx]; }
  uint16_t pulse_us(int idx) const { return pulse_us_[idx]; }

 private:
  FirmwareConfig config_;
  int32_t target_mdeg_[ACTUATOR_COUNT];
  int32_t commanded_mdeg_[ACTUATOR_COUNT];
  float velocity_mdeg_s_[ACTUATOR_COUNT];
  uint16_t pulse_us_[ACTUATOR_COUNT];
};

}  // namespace vision_x
