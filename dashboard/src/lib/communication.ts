/**
 * Typed Next.js API interfaces for VISION-X Pi-ESP32 Communication (Part 10).
 */

export interface HandshakeInfo {
  protocol_version: number;
  actuator_count: number;
  motor_control_enabled: boolean;
  firmware_version: string;
}

export interface CommunicationStatus {
  connection_state: "disconnected" | "connecting" | "connected" | "error";
  transport: string;
  is_simulated: boolean;
  hardware_connected: boolean;
  handshake: HandshakeInfo | null;
}

export interface CommunicationDiagnostics {
  bytes_tx: number;
  bytes_rx: number;
  valid_packets_rx: number;
  invalid_packets_rx: number;
  crc_failures: number;
  cobs_failures: number;
  timeouts: number;
  retries: number;
  sequence_errors: number;
  duplicate_packets: number;
  last_error: string | null;
  last_rtt_ms: number | null;
  last_handshake_iso: string | null;
}
