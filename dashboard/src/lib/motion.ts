/**
 * Minimal TypeScript interfaces for VISION-X Motion & Trajectory Planning API.
 * Prepared in Part 5 for future dashboard movement controls (no fake live movement).
 */

export type TrajectoryProfile = "cubic" | "quintic" | "trapezoidal" | "scurve";

export interface TrajectoryPoint {
  time: number;
  positions: Record<string, number>;
  velocities: Record<string, number>;
  accelerations: Record<string, number>;
  jerks?: Record<string, number>;
}

export interface Trajectory {
  trajectory_id: string;
  duration: number;
  joint_names: string[];
  start_positions: Record<string, number>;
  target_positions: Record<string, number>;
  profile: string;
  speed_scale: number;
  status: string;
  points: TrajectoryPoint[];
}

export interface PlanTrajectoryRequest {
  start_positions: Record<string, number>;
  target_positions: Record<string, number>;
  profile?: TrajectoryProfile;
  duration?: number | null;
  speed_scale?: number;
  sample_rate_hz?: number | null;
}

export interface MotionInfo {
  status: string;
  engine_version: string;
  supported_interpolation_methods: string[];
  supported_velocity_profiles: string[];
  configured_constraints: {
    default_max_velocity: number;
    default_max_acceleration: number;
    default_max_jerk: number;
    default_sample_rate_hz: number;
  };
  available_joints: string[];
  actuated_joints: string[];
}
