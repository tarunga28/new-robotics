// VISION-X ESP32 DevKit Firmware — Part 11 Four-Servo Control System
//
// Safe startup: actuator control defaults to DISABLED until valid calibration,
// handshake, released E-stop, and explicit enable occur.
// Non-blocking main loop runs Part 10 serial protocol + rate-limited PWM updates.

#include <Arduino.h>
#include "vision_x_config.h"
#include "vision_x_protocol.h"
#include "vision_x_servo_controller.h"

static constexpr unsigned long SERIAL_BAUD_RATE = 115200;
static constexpr uint8_t PWM_RESOLUTION_BITS = 16;

static vision_x::FirmwareConfig fw_config;
static uint8_t rx_frame_buf[vision_x::MAX_COBS_FRAME_SIZE];
static size_t rx_frame_len = 0;
static bool rx_overflowed = false;
static uint8_t tx_frame_buf[vision_x::MAX_COBS_FRAME_SIZE + 1];
static bool pwm_channel_ready[vision_x::ACTUATOR_COUNT] = {};

static void esp32_pwm_write(int idx, uint16_t pulse_us) {
  if (idx < 0 || idx >= vision_x::ACTUATOR_COUNT || !pwm_channel_ready[idx] || pulse_us == 0) return;
  uint32_t period_us = 1000000UL / fw_config.pwm_freq_hz;
  uint32_t duty = (static_cast<uint32_t>(pulse_us) * 65535UL) / period_us;
  ledcWrite(static_cast<uint8_t>(fw_config.actuators[idx].gpio_pin), duty);
}

static vision_x::ServoController controller(fw_config, esp32_pwm_write);

void setup() {
  Serial.begin(SERIAL_BAUD_RATE);
  if (fw_config.estop_pin >= 0) {
    pinMode(fw_config.estop_pin, INPUT_PULLUP);
  }
  for (int i = 0; i < vision_x::ACTUATOR_COUNT; ++i) {
    const uint8_t pin = static_cast<uint8_t>(fw_config.actuators[i].gpio_pin);
    if (vision_x::is_valid_esp32_servo_output_pin(fw_config.actuators[i].gpio_pin) &&
        ledcAttach(pin, fw_config.pwm_freq_hz, PWM_RESOLUTION_BITS)) {
      ledcWrite(pin, 0);  // Safe startup: no PWM pulse
      pwm_channel_ready[i] = true;
    }
  }
  controller.init();
}

void loop() {
  uint32_t now_ms = millis();
  while (Serial.available() > 0) {
    uint8_t b = static_cast<uint8_t>(Serial.read());
    if (b == vision_x::FRAME_DELIMITER) {
      if (rx_overflowed) {
        rx_frame_len = 0;
        rx_overflowed = false;
        continue;
      }
      if (rx_frame_len == 0) continue;
      vision_x::Packet req;
      if (vision_x::decode_packet_frame(rx_frame_buf, rx_frame_len, req) ==
          vision_x::ProtocolErrorCode::NONE) {
        vision_x::Packet resp;
        if (controller.handle_protocol_packet(req, resp, now_ms)) {
          size_t tx_len = vision_x::encode_packet_frame(resp, tx_frame_buf, sizeof(tx_frame_buf));
          if (tx_len > 0) Serial.write(tx_frame_buf, tx_len);
        }
      }
      rx_frame_len = 0;
    } else if (!rx_overflowed) {
      if (rx_frame_len >= vision_x::MAX_COBS_FRAME_SIZE) {
        rx_overflowed = true;
        rx_frame_len = 0;
      } else {
        rx_frame_buf[rx_frame_len++] = b;
      }
    }
  }
  controller.tick(now_ms);
}
