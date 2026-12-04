#pragma once

// VISION-X Servo Controller integrating SafetyManager, ActuatorBank, and Part 10 Protocol.

#include <cstdint>
#include "vision_x_actuators.h"
#include "vision_x_config.h"
#include "vision_x_protocol.h"
#include "vision_x_safety.h"

namespace vision_x {

using PwmWriteCallback = void (*)(int actuator_idx, uint16_t pulse_us);

class ServoController {
 public:
  ServoController(const FirmwareConfig& config, PwmWriteCallback pwm_cb = nullptr);

  void init();
  void tick(uint32_t now_ms);
  bool handle_protocol_packet(const Packet& req, Packet& resp, uint32_t now_ms);

  bool enable(uint32_t now_ms);
  void disable();
  void trigger_estop();
  bool reset_fault();

  const SafetyManager& safety() const { return safety_; }
  const ActuatorBank& actuators() const { return actuators_; }

 private:
  FirmwareConfig config_;
  SafetyManager safety_;
  ActuatorBank actuators_;
  ProtocolReceiver proto_;
  PwmWriteCallback pwm_cb_;
  uint32_t last_tick_ms_ = 0;
  uint16_t last_seq_id_ = 0;
  bool has_last_seq_ = false;
};

}  // namespace vision_x
