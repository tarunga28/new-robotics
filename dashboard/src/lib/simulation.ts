/**
 * Minimal TypeScript interfaces for VISION-X MuJoCo Simulation API.
 * Prepared in Part 6 for future dashboard visualization (no fake simulation data).
 */

export interface SimJointState {
  position: number;
  velocity: number;
  acceleration: number;
}

export interface SimEndEffectorState {
  position: { x: number; y: number; z: number };
  orientation: { x: number; y: number; z: number; w: number };
  quaternion_convention: "xyzw";
}

export interface SimCollisionEvent {
  geom1: string;
  geom2: string;
  distance: number;
}

export interface SimulationState {
  simulation_status: string;
  simulation_time: number;
  joint_states: Record<string, SimJointState>;
  actuator_controls: Record<string, number>;
  end_effector: SimEndEffectorState;
  collision_count: number;
  collisions: SimCollisionEvent[];
}

export interface SimulationInfo {
  mujoco_version: string;
  loaded_model: string | null;
  simulation_status: string;
  link_count: number;
  joint_count: number;
  independent_actuator_count: number;
  timestep: number | null;
}
