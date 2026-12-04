# VISION-X MuJoCo Simulation Architecture (Part 6)

## 1. Overview

The VISION-X simulation engine runs headlessly on **MuJoCo 3.x** (`backend/app/simulation/`) using `robot/mujoco/vision_x.xml`, which is aligned 1-to-1 with the canonical URDF (`robot/urdf/vision_x.urdf`).

## 2. URDF-to-MJCF Mapping

- **Links (7)**: `base_link` → `turret_link` → `upper_arm_link` → `forearm_link` → `gripper_base_link` (with `end_effector_site`) → `gripper_left_finger_link` & `gripper_right_finger_link`.
- **Actuators (4 independent)**:
  - `M1_base` → `base_joint` (`[-1.5708, 1.5708]` rad)
  - `M2_shoulder` → `shoulder_joint` (`[-1.2217, 1.2217]` rad)
  - `M3_elbow` → `elbow_joint` (`[-1.5708, 1.5708]` rad)
  - `M4_gripper` → `gripper_joint` (`[0.0, 0.7854]` rad)
- **Mimic Coupling**: `gripper_mimic_joint = -1.0 * gripper_joint` via `<equality><joint .../></equality>` (not a 5th actuator).
- **Virtual Test Object**: `pick_target_cube` (`0.04 m` cube at `(0.22, 0.0, 0.02)` m) on `ground_plane`.

## 3. Physics & Coordinate Conventions

- **Timestep**: `0.002 s` (`500 Hz`), `implicitfast` integrator, gravity `[0, 0, -9.81] m/s²`.
- **Units**: Metres, radians, seconds.
- **Quaternion Convention**: `[x, y, z, w]` (scalar-last, matching Part 3 FK).
- **Provisional Parameters**: Actuator `kp`, `kv`, and `forcerange` values are simulation-only and not calibrated physical servo specs.

## 4. FastAPI Endpoints

- `GET /api/v1/simulation/info`
- `POST /api/v1/simulation/initialize`
- `POST /api/v1/simulation/reset`
- `POST /api/v1/simulation/step`
- `POST /api/v1/simulation/control`
- `GET /api/v1/simulation/state`
- `POST /api/v1/simulation/trajectory/execute`
- `POST /api/v1/simulation/stop`
- `GET /api/v1/simulation/collisions`

## 5. Known Limitations

- Headless physics only; optional interactive viewer is not enabled in this server environment.
- Software-only simulation; no physical ESP32/servo communication.
