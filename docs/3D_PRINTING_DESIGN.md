# VISION-X 3D-Printable Mechanical Design

## Overview
This design update adapts the VISION-X 4-actuator robotic arm (`M1` Base, `M2` Shoulder, `M3` Elbow, `M4` Gripper; no 5th motor, no PCA9685) for predominantly 3D-printed fabrication while retaining metal bearings, shafts, fasteners, and electrical safety components.

## Parametric CAD Architecture (`robot/cad/`)
- **Single Source of Truth**: `robot/cad/config/print_dimensions.scad` aligned 1:1 with `robot/config/3d_printing.yaml` and `robot/urdf/vision_x.urdf`.
- **16 Modular Printable Parts**:
  - `base/`: `base_housing.scad`, `base_mount.scad`, `base_servo_holder.scad`
  - `arm/`: `shoulder_housing.scad`, `upper_arm.scad`, `elbow_housing.scad`, `forearm.scad`
  - `gripper/`: `gripper_body.scad`, `gripper_left_finger.scad`, `gripper_right_finger.scad` (coupled mimic, not a 5th motor)
  - `electronics/`: `electronics_tray.scad` (consolidated enclosure base and lid), `camera_mast.scad`, `camera_mount.scad`

The production assembly now uses one base-mounted, ventilated electronics enclosure. The prior separate Pi and ESP32 case STL targets and their individual lids were consolidated into `electronics_tray` (enclosure base) and `electronics_enclosure_lid` (one lid). This changes the CAD verification export inventory from 22 to 19 targets. Eighteen are printable components; `camera_mast` is a separate composite preview/collision mesh, not a print part. The base configuration uses the known Pi 5 outline and hole spacing; ESP32 edge guides remain adjustable until the exact DevKit revision is measured.

The camera support is an independent purchased square post with a compact printed foot socket, short 100 mm adjustable bracket, printed clamp and configurable camera plate. Profile dimensions, anchoring, camera mass, optical field of view and physical clearance remain unverified.
  - `accessories/`: `cable_holder.scad`, `protective_cover.scad`, `spacer.scad`
- **Full Kinematic Assembly**: `robot/cad/assembly/vision_x_assembly.scad`.

## Manufacturing Readiness
`fabrication_ready: false` — Physical servo, bearing, shaft, fastener, and electronics PCB dimensions are provisional (`UNVERIFIED`) templates. Measure actual components, update `robot/config/3d_printing.yaml`, and rerun `python3 scripts/validate_3d_print_design.py` before printing.
