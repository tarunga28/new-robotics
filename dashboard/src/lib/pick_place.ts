/**
 * Typed Next.js API interfaces for VISION-X Automatic Pick-and-Place (Part 13).
 */

export interface PickPlaceTaskRecord {
  task_id: string;
  state: string;
  execution_mode: "plan_only" | "simulation";
  object_id: string | null;
  destination_id: string | null;
  segment_count: number;
  simulated_grasp_verified: boolean;
  physical_grasp_verified: boolean;
  error: string | null;
  metrics_ms: Record<string, number>;
  transition_count: number;
  created_at: string;
}

export interface PickPlaceStatus {
  active_task_id: string | null;
  execution_mode_default: "simulation";
  physical_execution_enabled: boolean;
  total_recorded_tasks: number;
}
