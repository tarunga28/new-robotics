#include "vision_x_servo_controller.h"

namespace vision_x {

ServoController::ServoController(const FirmwareConfig& config, PwmWriteCallback pwm_cb)
    : config_(config), actuators_(config), pwm_cb_(pwm_cb) {}

void ServoController::init() {
  safety_.set_config_valid(config_.is_fully_calibrated_and_valid());
  safety_.disable();
}

bool ServoController::enable(uint32_t now_ms) {
  safety_.set_config_valid(config_.is_fully_calibrated_and_valid());
  return safety_.request_enable(now_ms);
}

void ServoController::disable() {
  safety_.disable();
}

void ServoController::trigger_estop() {
  safety_.trigger_estop();
  proto_.estop_active = true;
}

bool ServoController::reset_fault() {
  if (safety_.reset_fault()) {
    proto_.estop_active = false;
    return true;
  }
  return false;
}

void ServoController::tick(uint32_t now_ms) {
  if (!safety_.check_watchdog(now_ms, config_.watchdog_timeout_ms)) {
    return;
  }
  if (!safety_.is_enabled()) {
    last_tick_ms_ = now_ms;
    return;
  }
  uint32_t elapsed = (last_tick_ms_ == 0) ? config_.control_period_ms : (now_ms - last_tick_ms_);
  if (elapsed < config_.control_period_ms) return;
  last_tick_ms_ = now_ms;

  actuators_.update(static_cast<float>(elapsed) / 1000.0f);
  if (pwm_cb_ != nullptr) {
    for (int i = 0; i < ACTUATOR_COUNT; ++i) {
      pwm_cb_(i, actuators_.pulse_us(i));
    }
  }
}

bool ServoController::handle_protocol_packet(const Packet& req, Packet& resp, uint32_t now_ms) {
  safety_.feed_watchdog(now_ms);
  MessageType mtype = static_cast<MessageType>(req.msg_type);

  if (mtype == MessageType::EMERGENCY_STOP) {
    trigger_estop();
    return proto_.handle_packet(req, resp);
  }

  if (mtype == MessageType::HELLO) {
    safety_.set_handshake_complete(true);
    bool ok = proto_.handle_packet(req, resp);
    resp.payload[2] = safety_.is_enabled() ? 1 : 0;
    return ok;
  }

  if (mtype == MessageType::STATUS_REQUEST) {
    bool ok = proto_.handle_packet(req, resp);
    resp.payload[0] = static_cast<uint8_t>(safety_.state());
    resp.payload[2] = safety_.is_enabled() ? 1 : 0;
    return ok;
  }

  if (mtype == MessageType::SET_JOINT_TARGET) {
    if (has_last_seq_ && req.seq_id == last_seq_id_) {
      resp.version = PROTOCOL_VERSION;
      resp.seq_id = req.seq_id;
      resp.msg_type = static_cast<uint8_t>(MessageType::COMMAND_REJECTED);
      resp.payload_len = 4;
      write_u16_le(&resp.payload[0], req.seq_id);
      resp.payload[2] = req.msg_type;
      resp.payload[3] = static_cast<uint8_t>(ProtocolErrorCode::DUPLICATE_SEQUENCE);
      return true;
    }
    last_seq_id_ = req.seq_id;
    has_last_seq_ = true;

    if (!safety_.is_enabled()) {
      resp.version = PROTOCOL_VERSION;
      resp.seq_id = req.seq_id;
      resp.msg_type = static_cast<uint8_t>(MessageType::COMMAND_REJECTED);
      resp.payload_len = 4;
      write_u16_le(&resp.payload[0], req.seq_id);
      resp.payload[2] = req.msg_type;
      resp.payload[3] = static_cast<uint8_t>(
          safety_.is_estopped() ? ProtocolErrorCode::EMERGENCY_STOP_ACTIVE
                                : ProtocolErrorCode::MOTOR_CONTROL_DISABLED);
      return true;
    }

    if (req.payload_len != 16) {
      resp.version = PROTOCOL_VERSION;
      resp.seq_id = req.seq_id;
      resp.msg_type = static_cast<uint8_t>(MessageType::COMMAND_REJECTED);
      resp.payload_len = 4;
      write_u16_le(&resp.payload[0], req.seq_id);
      resp.payload[2] = req.msg_type;
      resp.payload[3] = static_cast<uint8_t>(ProtocolErrorCode::INVALID_PAYLOAD_LENGTH);
      return true;
    }

    int32_t targets[ACTUATOR_COUNT];
    for (int i = 0; i < ACTUATOR_COUNT; ++i) {
      targets[i] = read_i32_le(&req.payload[i * 4]);
    }
    if (!actuators_.set_targets(targets)) {
      resp.version = PROTOCOL_VERSION;
      resp.seq_id = req.seq_id;
      resp.msg_type = static_cast<uint8_t>(MessageType::COMMAND_REJECTED);
      resp.payload_len = 4;
      write_u16_le(&resp.payload[0], req.seq_id);
      resp.payload[2] = req.msg_type;
      resp.payload[3] = static_cast<uint8_t>(ProtocolErrorCode::INVALID_JOINT_TARGET);
      return true;
    }

    // Accepted & scheduled for PWM update (exec_state = 2 = APPLIED_TO_PWM)
    resp.version = PROTOCOL_VERSION;
    resp.seq_id = req.seq_id;
    resp.msg_type = static_cast<uint8_t>(MessageType::COMMAND_ACK);
    resp.payload_len = 4;
    write_u16_le(&resp.payload[0], req.seq_id);
    resp.payload[2] = req.msg_type;
    resp.payload[3] = 2;
    return true;
  }

  return proto_.handle_packet(req, resp);
}

}  // namespace vision_x
