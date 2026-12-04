# VISION-X 3D-Printable Mechanical Design

## Overview
This design update adapts the VISION-X 4-actuator robotic arm (`M1` Base, `M2` Shoulder, `M3` Elbow, `M4` Gripper; no 5th motor, no PCA9685) for predominantly 3D-printed fabrication while retaining metal bearings, shafts, fasteners, and electrical safety components.

## Parametric CAD Architecture (`robot/cad/`)
- **Single Source of Truth**: `robot/cad/config/print_dimensions.scad` aligned 1:1 with `robot/config/3d_printing.yaml` and `robot/urdf/vision_x.urdf`.
- **16 Modular Printable Parts**:
  - `base/`: `base_housing.scad`, `base_mount.scad`, `base_servo_holder.scad`
  - `arm/`: `shoulder_housing.scad`, `upper_arm.scad`, `elbow_housing.scad`, `forearm.scad`
  - `gripper/`: `gripper_body.scad`, `gripper_left_finger.scad`, `gripper_right_finger.scad` (coupled mimic, not a 5th motor)
  - `electronics/`: `raspberry_pi_case.scad`, `esp32_case.scad`, `camera_mount.scad`
  - `accessories/`: `cable_holder.scad`, `protective_cover.scad`, `spacer.scad`
- **Full Kinematic Assembly**: `robot/cad/assembly/vision_x_assembly.scad`.

## Manufacturing Readiness
`fabrication_ready: false` — Physical servo, bearing, shaft, fastener, and electronics PCB dimensions are provisional (`UNVERIFIED`) templates. Measure actual components, update `robot/config/3d_printing.yaml`, and rerun `python3 scripts/validate_3d_print_design.py` before printing.
