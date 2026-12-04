/**
 * Minimal TypeScript interfaces for VISION-X Forward Kinematics API.
 * Prepared in Part 3 for future dashboard integration (no fake live values).
 */

export interface LinkPose {
  link_name: string;
  transformation_matrix: number[][];
  x: number;
  y: number;
  z: number;
  quaternion: [number, number, number, number];
  quaternion_convention: "xyzw";
  roll: number;
  pitch: number;
  yaw: number;
}

export interface KinematicsInfo {
  status: string;
  robot_model: string;
  root_link: string;
  default_end_effector_link: string;
  available_links: string[];
  available_joints: string[];
  actuated_joints: string[];
  independent_actuator_count: number;
  supported_joint_types: string[];
  quaternion_convention: "xyzw";
}

export interface ForwardKinematicsRequest {
  joint_positions: Record<string, number>;
  target_link?: string | null;
  default_missing_to_zero?: boolean;
  check_limits?: boolean;
}

export interface ForwardKinematicsResponse {
  robot_model: string;
  root_link: string;
  target_link: string;
  resolved_joint_positions: Record<string, number>;
  pose: LinkPose;
}

export interface AllLinksKinematicsResponse {
  robot_model: string;
  root_link: string;
  default_end_effector_link: string;
  resolved_joint_positions: Record<string, number>;
  end_effector_pose: LinkPose;
  links: Record<string, LinkPose>;
}
