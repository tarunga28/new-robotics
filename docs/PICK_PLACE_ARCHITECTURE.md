# VISION-X Automatic Pick-and-Place Architecture (Part 13)

## 1. Overview
`backend/app/pick_place/` integrates Parts 3–12 into a single deterministic, simulation-first automatic pick-and-place pipeline:
- **Part 8** (`DetectionEngine`) → **Part 9** (`CalibrationManager` pixel-to-world) → **Part 13** (`object_selector`, `destination_manager`, `grasp_planner`) → **Part 4** (`InverseKinematicsSolver`) → **Part 5** (`TrajectoryPlanner`) → **Part 12** (`validate_trajectory_against_limits` & E-stop safety) → **Part 6** (`SimulationEngine` MuJoCo execution).

## 2. Execution Safety
- Default execution mode is **simulation-only** (`physical_execution_enabled: false`).
- Strictly distinguishes `simulated_grasp_verified` from `physical_grasp_verified` (always `false` in simulation).
- Enforces monocular 3D depth honesty: rejects off-plane objects (`z: null`) unless an explicit `object_height_m` assumption is supplied.
- Respects latched Part 11/12 emergency stop and blocks concurrent duplicate tasks.

## 3. FastAPI Endpoints (`/api/v1/pick-place/*`)
- `GET /api/v1/pick-place/info`
- `GET /api/v1/pick-place/status`
- `POST /api/v1/pick-place/validate`
- `POST /api/v1/pick-place/plan`
- `POST /api/v1/pick-place/execute`
- `POST /api/v1/pick-place/cancel`
- `GET /api/v1/pick-place/tasks`
- `GET /api/v1/pick-place/tasks/{task_id}`
- `GET /api/v1/pick-place/diagnostics`
