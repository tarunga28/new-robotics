#pragma once

// VISION-X ESP32 Communication Protocol v1 (Part 10)
// Shared binary specification with Python backend/app/communication/.
// Zero dynamic allocation; all buffers are statically bounded.
// Actuator control is intentionally disabled in Part 10.

#include <cstddef>
#include <cstdint>
#include <cstring>

namespace vision_x {

static constexpr uint8_t PROTOCOL_VERSION = 1;
static constexpr size_t HEADER_SIZE = 6;
static constexpr size_t CRC_SIZE = 2;
static constexpr size_t MIN_PACKET_SIZE = HEADER_SIZE + CRC_SIZE;
static constexpr size_t MAX_PAYLOAD_SIZE = 240;
static constexpr size_t MAX_PACKET_SIZE = HEADER_SIZE + MAX_PAYLOAD_SIZE + CRC_SIZE;
static constexpr size_t MAX_COBS_FRAME_SIZE = MAX_PACKET_SIZE + (MAX_PACKET_SIZE / 254) + 1;
static constexpr uint8_t FRAME_DELIMITER = 0x00;

static constexpr uint8_t ACTUATOR_COUNT = 4;
static constexpr int32_t MIN_JOINT_MILLIDEG = -180000;
static constexpr int32_t MAX_JOINT_MILLIDEG = 180000;

enum class MessageType : uint8_t {
  HELLO = 0x01,
  HELLO_ACK = 0x02,
  PING = 0x03,
  PONG = 0x04,
  STATUS_REQUEST = 0x05,
  STATUS_RESPONSE = 0x06,
  SET_JOINT_TARGET = 0x10,
  COMMAND_ACK = 0x20,
  COMMAND_REJECTED = 0x21,
  ERROR_RESPONSE = 0x22,
  EMERGENCY_STOP = 0x30,
};

enum class ProtocolErrorCode : uint8_t {
  NONE = 0x00,
  INVALID_VERSION = 0x01,
  UNKNOWN_MESSAGE_TYPE = 0x02,
  INVALID_PAYLOAD_LENGTH = 0x03,
  CRC_MISMATCH = 0x04,
  COBS_DECODE_ERROR = 0x05,
  BUFFER_OVERFLOW = 0x06,
  INVALID_JOINT_TARGET = 0x07,
  DUPLICATE_SEQUENCE = 0x08,
  MOTOR_CONTROL_DISABLED = 0x09,
  EMERGENCY_STOP_ACTIVE = 0x0A,
};

struct Packet {
  uint8_t version = PROTOCOL_VERSION;
  uint8_t msg_type = 0;
  uint16_t seq_id = 0;
  uint16_t payload_len = 0;
  uint8_t payload[MAX_PAYLOAD_SIZE] = {0};
};

inline uint16_t read_u16_le(const uint8_t* p) {
  return static_cast<uint16_t>(p[0]) | (static_cast<uint16_t>(p[1]) << 8);
}

inline void write_u16_le(uint8_t* p, uint16_t v) {
  p[0] = static_cast<uint8_t>(v & 0xFF);
  p[1] = static_cast<uint8_t>((v >> 8) & 0xFF);
}

inline void write_u32_le(uint8_t* p, uint32_t v) {
  p[0] = static_cast<uint8_t>(v & 0xFF);
  p[1] = static_cast<uint8_t>((v >> 8) & 0xFF);
  p[2] = static_cast<uint8_t>((v >> 16) & 0xFF);
  p[3] = static_cast<uint8_t>((v >> 24) & 0xFF);
}

inline int32_t read_i32_le(const uint8_t* p) {
  uint32_t u = static_cast<uint32_t>(p[0]) |
               (static_cast<uint32_t>(p[1]) << 8) |
               (static_cast<uint32_t>(p[2]) << 16) |
               (static_cast<uint32_t>(p[3]) << 24);
  return static_cast<int32_t>(u);
}

inline uint16_t crc16_ccitt_false(const uint8_t* data, size_t len) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < len; ++i) {
    crc ^= static_cast<uint16_t>(data[i]) << 8;
    for (int b = 0; b < 8; ++b) {
      if (crc & 0x8000) {
        crc = static_cast<uint16_t>((crc << 1) ^ 0x1021);
      } else {
        crc = static_cast<uint16_t>(crc << 1);
      }
    }
  }
  return crc;
}

inline size_t cobs_encode(const uint8_t* input, size_t len, uint8_t* output, size_t out_cap) {
  if (len == 0) {
    if (out_cap < 1) return 0;
    output[0] = 1;
    return 1;
  }
  size_t read_idx = 0;
  size_t write_idx = 0;
  while (read_idx < len) {
    if (write_idx >= out_cap) return 0;
    size_t code_idx = write_idx++;
    uint8_t code = 1;
    while (read_idx < len && input[read_idx] != 0 && code < 0xFF) {
      if (write_idx >= out_cap) return 0;
      output[write_idx++] = input[read_idx++];
      ++code;
    }
    output[code_idx] = code;
    if (read_idx < len && input[read_idx] == 0) {
      ++read_idx;
      if (read_idx == len) {
        if (write_idx >= out_cap) return 0;
        output[write_idx++] = 1;
      }
    }
  }
  return write_idx;
}

inline bool cobs_decode(const uint8_t* input, size_t len, uint8_t* output, size_t out_cap, size_t& out_len) {
  out_len = 0;
  if (len == 0) return false;
  size_t read_idx = 0;
  while (read_idx < len) {
    uint8_t code = input[read_idx++];
    if (code == 0) return false;
    size_t copy_len = static_cast<size_t>(code - 1);
    if (read_idx + copy_len > len) return false;
    if (out_len + copy_len > out_cap) return false;
    for (size_t i = 0; i < copy_len; ++i) {
      if (input[read_idx + i] == 0) return false;
      output[out_len++] = input[read_idx + i];
    }
    read_idx += copy_len;
    if (code < 0xFF && read_idx < len) {
      if (out_len >= out_cap) return false;
      output[out_len++] = 0;
    }
  }
  return true;
}

inline size_t encode_packet_frame(const Packet& pkt, uint8_t* frame_out, size_t frame_cap) {
  if (pkt.version != PROTOCOL_VERSION || pkt.payload_len > MAX_PAYLOAD_SIZE) return 0;
  uint8_t raw[MAX_PACKET_SIZE];
  raw[0] = pkt.version;
  raw[1] = pkt.msg_type;
  write_u16_le(&raw[2], pkt.seq_id);
  write_u16_le(&raw[4], pkt.payload_len);
  if (pkt.payload_len > 0) {
    std::memcpy(&raw[HEADER_SIZE], pkt.payload, pkt.payload_len);
  }
  size_t body_len = HEADER_SIZE + pkt.payload_len;
  uint16_t crc = crc16_ccitt_false(raw, body_len);
  write_u16_le(&raw[body_len], crc);
  size_t raw_len = body_len + CRC_SIZE;

  if (frame_cap < 2) return 0;
  size_t enc_len = cobs_encode(raw, raw_len, frame_out, frame_cap - 1);
  if (enc_len == 0) return 0;
  frame_out[enc_len] = FRAME_DELIMITER;
  return enc_len + 1;
}

inline ProtocolErrorCode decode_packet_frame(const uint8_t* cobs_frame, size_t frame_len, Packet& pkt_out) {
  uint8_t raw[MAX_PACKET_SIZE];
  size_t raw_len = 0;
  if (!cobs_decode(cobs_frame, frame_len, raw, MAX_PACKET_SIZE, raw_len)) {
    return ProtocolErrorCode::COBS_DECODE_ERROR;
  }
  if (raw_len < MIN_PACKET_SIZE || raw_len > MAX_PACKET_SIZE) {
    return ProtocolErrorCode::INVALID_PAYLOAD_LENGTH;
  }
  uint8_t version = raw[0];
  if (version != PROTOCOL_VERSION) {
    return ProtocolErrorCode::INVALID_VERSION;
  }
  uint8_t msg_type = raw[1];
  uint16_t seq_id = read_u16_le(&raw[2]);
  uint16_t payload_len = read_u16_le(&raw[4]);
  if (raw_len != HEADER_SIZE + static_cast<size_t>(payload_len) + CRC_SIZE) {
    return ProtocolErrorCode::INVALID_PAYLOAD_LENGTH;
  }
  uint16_t rx_crc = read_u16_le(&raw[HEADER_SIZE + payload_len]);
  uint16_t calc_crc = crc16_ccitt_false(raw, HEADER_SIZE + payload_len);
  if (rx_crc != calc_crc) {
    return ProtocolErrorCode::CRC_MISMATCH;
  }

  pkt_out.version = version;
  pkt_out.msg_type = msg_type;
  pkt_out.seq_id = seq_id;
  pkt_out.payload_len = payload_len;
  if (payload_len > 0) {
    std::memcpy(pkt_out.payload, &raw[HEADER_SIZE], payload_len);
  }
  return ProtocolErrorCode::NONE;
}

class ProtocolReceiver {
 public:
  uint32_t rx_valid_packets = 0;
  uint32_t rx_crc_errors = 0;
  bool estop_active = false;
  ProtocolErrorCode last_error = ProtocolErrorCode::NONE;

  bool handle_packet(const Packet& req, Packet& resp) {
    ++rx_valid_packets;
    resp.version = PROTOCOL_VERSION;
    resp.seq_id = req.seq_id;

    switch (static_cast<MessageType>(req.msg_type)) {
      case MessageType::EMERGENCY_STOP:
        estop_active = true;
        resp.msg_type = static_cast<uint8_t>(MessageType::COMMAND_ACK);
        resp.payload_len = 4;
        write_u16_le(&resp.payload[0], req.seq_id);
        resp.payload[2] = req.msg_type;
        resp.payload[3] = 1;
        return true;

      case MessageType::HELLO:
        resp.msg_type = static_cast<uint8_t>(MessageType::HELLO_ACK);
        resp.payload_len = 6;
        resp.payload[0] = PROTOCOL_VERSION;
        resp.payload[1] = ACTUATOR_COUNT;
        resp.payload[2] = 0;  // Motor control disabled in Part 10
        resp.payload[3] = 0;
        resp.payload[4] = 10;
        resp.payload[5] = 0;
        return true;

      case MessageType::PING:
        if (req.payload_len != 4) return make_error(req, ProtocolErrorCode::INVALID_PAYLOAD_LENGTH, resp);
        resp.msg_type = static_cast<uint8_t>(MessageType::PONG);
        resp.payload_len = 4;
        std::memcpy(resp.payload, req.payload, 4);
        return true;

      case MessageType::STATUS_REQUEST:
        resp.msg_type = static_cast<uint8_t>(MessageType::STATUS_RESPONSE);
        resp.payload_len = 12;
        resp.payload[0] = estop_active ? 2 : 1;
        resp.payload[1] = ACTUATOR_COUNT;
        resp.payload[2] = 0;
        resp.payload[3] = static_cast<uint8_t>(last_error);
        write_u32_le(&resp.payload[4], rx_valid_packets);
        write_u32_le(&resp.payload[8], rx_crc_errors);
        return true;

      case MessageType::SET_JOINT_TARGET:
        if (req.payload_len != 16) return make_error(req, ProtocolErrorCode::INVALID_PAYLOAD_LENGTH, resp);
        if (estop_active) return make_rejected(req, ProtocolErrorCode::EMERGENCY_STOP_ACTIVE, resp);
        for (int i = 0; i < ACTUATOR_COUNT; ++i) {
          int32_t mdeg = read_i32_le(&req.payload[i * 4]);
          if (mdeg < MIN_JOINT_MILLIDEG || mdeg > MAX_JOINT_MILLIDEG) {
            return make_rejected(req, ProtocolErrorCode::INVALID_JOINT_TARGET, resp);
          }
        }
        // Part 10: acknowledge protocol acceptance only (no motor actuation)
        resp.msg_type = static_cast<uint8_t>(MessageType::COMMAND_ACK);
        resp.payload_len = 4;
        write_u16_le(&resp.payload[0], req.seq_id);
        resp.payload[2] = req.msg_type;
        resp.payload[3] = 1;
        return true;

      default:
        return make_error(req, ProtocolErrorCode::UNKNOWN_MESSAGE_TYPE, resp);
    }
  }

 private:
  bool make_rejected(const Packet& req, ProtocolErrorCode code, Packet& resp) {
    last_error = code;
    resp.msg_type = static_cast<uint8_t>(MessageType::COMMAND_REJECTED);
    resp.payload_len = 4;
    write_u16_le(&resp.payload[0], req.seq_id);
    resp.payload[2] = req.msg_type;
    resp.payload[3] = static_cast<uint8_t>(code);
    return true;
  }

  bool make_error(const Packet& req, ProtocolErrorCode code, Packet& resp) {
    last_error = code;
    resp.msg_type = static_cast<uint8_t>(MessageType::ERROR_RESPONSE);
    resp.payload_len = 3;
    write_u16_le(&resp.payload[0], req.seq_id);
    resp.payload[2] = static_cast<uint8_t>(code);
    return true;
  }
};

}  // namespace vision_x
