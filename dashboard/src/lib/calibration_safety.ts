/**
 * Typed Next.js API interfaces for VISION-X Servo Calibration & Safety (Part 12).
 */

export interface ServoCalibrationProfile {
  motor_id: string;
  joint_name: string;
  servo_model: string;
  min_rad: number;
  max_rad: number;
  neutral_rad: number;
  direction: 1 | -1;
  min_pulse_us: number | null;
  max_pulse_us: number | null;
  neutral_pulse_us: number | null;
  max_velocity_rad_s: number;
  max_acceleration_rad_s2: number;
  status: "uncalibrated" | "calibration_ready" | "calibrated";
  version: string;
}

export interface SafetyStatus {
  safety_state: "disabled" | "enabled" | "estopped" | "faulted";
  estop_latched: boolean;
  watchdog_fault: boolean;
  hardware_connected: boolean;
  physical_estop_verified: boolean;
}
