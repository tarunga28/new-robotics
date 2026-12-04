/**
 * Typed Next.js API interfaces for VISION-X OpenCV Object Detection (Part 8).
 * Pixel coordinates use top-left origin and are NOT physical robot XYZ coordinates.
 */

export interface PixelBoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface PixelPoint {
  x: number;
  y: number;
}

export interface DetectedObject {
  object_id: string;
  label: string;
  shape: "circle" | "rectangle" | "square" | "triangle" | "polygon" | "unknown";
  bounding_box: PixelBoundingBox;
  center_pixel: PixelPoint;
  area_pixels: number;
  orientation_degrees: number;
  aspect_ratio: number;
  solidity: number;
  detector: string;
  score: number | null;
}

export interface DetectionResult {
  object_count: number;
  objects: DetectedObject[];
  image_width: number;
  image_height: number;
  coordinate_convention: "top_left_pixel_xy";
  detector_method: string;
  processing_time_ms: number;
  source_is_simulated: boolean;
}

export interface DetectionInfo {
  status: string;
  supported_methods: string[];
  supported_colours: string[];
  supported_shapes: string[];
  config: Record<string, unknown>;
}
