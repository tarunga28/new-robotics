/**
 * Typed Next.js API interfaces for VISION-X Four-Servo Actuators (Part 11).
 */

export interface SingleActuatorSpec {
  motor_id: string;
  joint_name: string;
  function: string;
  min_rad: number;
  max_rad: number;
  max_velocity_rad_s: number;
  max_acceleration_rad_s2: number;
  calibrated: boolean;
  min_pulse_us: number | null;
  max_pulse_us: number | null;
}

export interface ActuatorStatus {
  safety_state: "disabled" | "enabled" | "estopped" | "faulted";
  calibrated: boolean;
  is_simulated: boolean;
  hardware_connected: boolean;
  connection_state: string;
  last_acknowledged_targets_rad: number[] | null;
}

export interface ActuatorDiagnostics {
  command_count: number;
  accepted_commands: number;
  rejected_commands: number;
  communication_timeouts: number;
  safety_faults: number;
  last_acknowledged_targets_rad: number[] | null;
  last_error: string | null;
}
