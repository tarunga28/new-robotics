# VISION-X Raspberry Pi–ESP32 Communication Protocol (Part 10)

## 1. Architecture
Binary, versioned, bounded-buffer USB serial protocol shared 1:1 between:
- **Python (Raspberry Pi 5)**: `backend/app/communication/`
- **C++17 (ESP32 DevKit)**: `firmware/esp32/include/vision_x_protocol.h` & `firmware/esp32/src/main.cpp`

Motor actuation remains **disabled** in Part 10 (`motor_control_enabled = false`); `SET_JOINT_TARGET` packets are validated and acknowledged (`COMMAND_ACK`, state=`accepted`), never executed on physical servos until Part 11.

## 2. Binary Packet Format (Little-Endian)
| Field | Size | Type | Description |
|---|---:|---|---|
| `version` | 1 B | `uint8` | Protocol version (`0x01`) |
| `msg_type` | 1 B | `uint8` | Message type ID |
| `seq_id` | 2 B | `uint16 LE` | Sequence ID (`0..65535`, wraps mod 65536) |
| `payload_len` | 2 B | `uint16 LE` | Payload size (`0..240`) |
| `payload` | `0..240 B` | bytes | Message payload |
| `crc16` | 2 B | `uint16 LE` | CRC-16/CCITT-FALSE over header + payload |

- **COBS Framing**: Zero-free encoded body terminated by `0x00` delimiter (`MAX_COBS_FRAME_SIZE = 250` bytes + 1 delimiter).
- **CRC-16/CCITT-FALSE**: Poly `0x1021`, Init `0xFFFF`, RefIn/RefOut `false`, XorOut `0x0000` (`crc16(b"123456789") == 0x29B1`).

## 3. Message Registry
| ID | Name | Payload |
|---:|---|---|
| `0x01` | `HELLO` | Empty |
| `0x02` | `HELLO_ACK` | 6 B (`proto_ver`, `actuator_count=4`, `motor_enabled=0`, `fw_maj`, `fw_min`, `fw_pat`) |
| `0x03` | `PING` | 4 B (`uint32 LE` timestamp_ms) |
| `0x04` | `PONG` | 4 B (echoed timestamp_ms) |
| `0x05` | `STATUS_REQUEST` | Empty |
| `0x06` | `STATUS_RESPONSE` | 12 B (`state`, `actuators`, `motor_en`, `last_err`, `rx_valid`, `rx_crc_err`) |
| `0x10` | `SET_JOINT_TARGET` | 16 B (`4 × int32 LE` millidegrees for `M1..M4`, range `[-180000, +180000]`) |
| `0x20` | `COMMAND_ACK` | 4 B (`uint16 LE` acked_seq, `uint8` msg_type, `uint8` exec_state) |
| `0x21` | `COMMAND_REJECTED` | 4 B (`uint16 LE` seq, `uint8` msg_type, `uint8` error_code) |
| `0x22` | `ERROR_RESPONSE` | 3 B (`uint16 LE` ref_seq, `uint8` error_code) |
| `0x30` | `EMERGENCY_STOP` | 1 B (`uint8` reason_code; highest priority) |

## 4. FastAPI Endpoints
- `GET /api/v1/communication/info`
- `GET /api/v1/communication/status`
- `POST /api/v1/communication/connect`
- `POST /api/v1/communication/disconnect`
- `POST /api/v1/communication/ping`
- `GET /api/v1/communication/diagnostics`
- `POST /api/v1/communication/test-message`
