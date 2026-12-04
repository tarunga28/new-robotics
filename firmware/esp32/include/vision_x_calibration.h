#pragma once

// VISION-X ESP32 Direction-Aware Servo Calibration Mapping (Part 12)
// Matches Python backend/app/actuators/calibration/pulse_mapper.py.

#include <cmath>
#include <cstdint>
#include "vision_x_config.h"

namespace vision_x {

inline uint16_t map_mdeg_to_pulse_with_direction(
    int32_t mdeg,
    int32_t min_mdeg,
    int32_t max_mdeg,
    uint16_t min_pulse_us,
    uint16_t max_pulse_us,
    int8_t direction) {
  if (min_mdeg >= max_mdeg || min_pulse_us >= max_pulse_us) return 0;
  if (direction != 1 && direction != -1) return 0;
  if (mdeg < min_mdeg || mdeg > max_mdeg) return 0;
  double ratio = static_cast<double>(mdeg - min_mdeg) /
                 static_cast<double>(max_mdeg - min_mdeg);
  if (direction == -1) {
    ratio = 1.0 - ratio;
  }
  double pulse = static_cast<double>(min_pulse_us) +
                 ratio * static_cast<double>(max_pulse_us - min_pulse_us);
  return static_cast<uint16_t>(std::lround(pulse));
}

}  // namespace vision_x
