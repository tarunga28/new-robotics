#include "vision_x_actuators.h"
#include <cmath>

namespace vision_x {

bool ActuatorBank::validate_targets(const int32_t targets_mdeg[ACTUATOR_COUNT]) const {
  if (!config_.is_fully_calibrated_and_valid()) return false;
  for (int i = 0; i < ACTUATOR_COUNT; ++i) {
    if (targets_mdeg[i] < config_.actuators[i].min_mdeg ||
        targets_mdeg[i] > config_.actuators[i].max_mdeg) {
      return false;
    }
  }
  return true;
}

bool ActuatorBank::set_targets(const int32_t targets_mdeg[ACTUATOR_COUNT]) {
  if (!validate_targets(targets_mdeg)) return false;
  for (int i = 0; i < ACTUATOR_COUNT; ++i) {
    target_mdeg_[i] = targets_mdeg[i];
  }
  return true;
}

uint16_t ActuatorBank::mdeg_to_pulse_us(int idx, int32_t mdeg) const {
  const ActuatorProfile& p = config_.actuators[idx];
  if (!p.is_valid()) return 0;
  double ratio = static_cast<double>(mdeg - p.min_mdeg) /
                 static_cast<double>(p.max_mdeg - p.min_mdeg);
  double pulse = static_cast<double>(p.min_pulse_us) +
                 ratio * static_cast<double>(p.max_pulse_us - p.min_pulse_us);
  return static_cast<uint16_t>(std::lround(pulse));
}

void ActuatorBank::update(float dt_s) {
  if (dt_s <= 0.0f || !config_.is_fully_calibrated_and_valid()) return;
  for (int i = 0; i < ACTUATOR_COUNT; ++i) {
    const ActuatorProfile& p = config_.actuators[i];
    float err = static_cast<float>(target_mdeg_[i] - commanded_mdeg_[i]);
    if (std::fabs(err) < 1.0f) {
      commanded_mdeg_[i] = target_mdeg_[i];
      velocity_mdeg_s_[i] = 0.0f;
    } else {
      float max_v = static_cast<float>(p.max_vel_mdeg_per_s);
      float max_a = static_cast<float>(p.max_accel_mdeg_per_s2);
      float desired_v = (err > 0.0f) ? max_v : -max_v;
      // Limit velocity so we don't overshoot target in dt_s
      if (std::fabs(err / dt_s) < max_v) {
        desired_v = err / dt_s;
      }
      float dv = desired_v - velocity_mdeg_s_[i];
      float max_dv = max_a * dt_s;
      if (dv > max_dv) dv = max_dv;
      if (dv < -max_dv) dv = -max_dv;
      velocity_mdeg_s_[i] += dv;
      float step = velocity_mdeg_s_[i] * dt_s;
      if (std::fabs(step) >= std::fabs(err)) {
        commanded_mdeg_[i] = target_mdeg_[i];
        velocity_mdeg_s_[i] = 0.0f;
      } else {
        commanded_mdeg_[i] += static_cast<int32_t>(std::lround(step));
      }
    }
    pulse_us_[i] = mdeg_to_pulse_us(i, commanded_mdeg_[i]);
  }
}

}  // namespace vision_x
