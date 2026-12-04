/**
 * Typed Next.js API interfaces for VISION-X Camera Integration (Part 7).
 * No fabricated live camera feeds; clearly distinguishes simulated vs real sources.
 */

export type CameraSourceType =
  | "test"
  | "usb"
  | "picamera"
  | "video_file"
  | "image_file";

export interface FrameMetadata {
  width: number;
  height: number;
  channels: number;
  color_space: "BGR" | "RGB" | "GRAY";
  source_type: CameraSourceType;
  is_simulated: boolean;
  fps: number;
  timestamp: number;
  frame_number: number;
  image_format: string;
  status: string;
}

export interface CameraStatus {
  initialized: boolean;
  running: boolean;
  source_type: CameraSourceType;
  is_simulated: boolean;
  buffer_length: number;
  frames_captured?: number;
  last_error: string | null;
}

export interface CameraInfo {
  source_type: CameraSourceType;
  resolution: { width: number; height: number };
  configured_fps: number;
  supported_formats: string[];
  initialized: boolean;
}

export interface CaptureResponse {
  metadata: FrameMetadata;
  saved_filename: string | null;
  image_base64?: string;
}
