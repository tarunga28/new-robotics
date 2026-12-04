/**
 * Typed Next.js API interfaces for VISION-X Camera Calibration & Coordinates (Part 9).
 */

export interface IntrinsicCalibration {
  camera_matrix: number[][];
  dist_coeffs: number[];
  image_width: number;
  image_height: number;
  pattern_size: [number, number];
  square_size_m: number;
  view_count: number;
  reprojection_error_px: number;
  timestamp: string;
}

export interface PlanarCalibration {
  homography: number[][];
  inverse_homography: number[][];
  image_width: number;
  image_height: number;
  workspace_z_m: number;
  point_count: number;
  inlier_count: number;
  inlier_ratio: number;
  mean_reprojection_error_m: number;
  rmse_m: number;
  condition_number: number;
  operates_on_undistorted: boolean;
  timestamp: string;
}

export interface CalibrationStatus {
  version: string;
  coordinate_frame: string;
  units: string;
  is_calibrated: boolean;
  intrinsic: IntrinsicCalibration | null;
  planar: PlanarCalibration | null;
}

export interface WorldCoordinateResult {
  pixel: { u: number; v: number };
  robot_base_position: { x: number; y: number; z: number | null };
  coordinate_frame: string;
  units: string;
  calibration_status: string;
  depth_known: boolean;
  depth_note: string;
}
