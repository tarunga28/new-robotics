# VISION-X Parametric OpenSCAD Source (`robot/cad/`)

This directory contains editable, modular OpenSCAD (`.scad`) source files for the predominantly 3D-printed VISION-X 4-actuator robotic arm (`M1` Base, `M2` Shoulder, `M3` Elbow, `M4` Gripper).

## Structure
- `config/print_dimensions.scad` — Single source of truth for all shared dimensions and tolerances (aligned with `robot/config/3d_printing.yaml` and `robot/urdf/vision_x.urdf`).
- `base/` — `base_housing.scad`, `base_mount.scad`, `base_servo_holder.scad`
- `arm/` — `shoulder_housing.scad`, `upper_arm.scad`, `elbow_housing.scad`, `forearm.scad`
- `gripper/` — `gripper_body.scad`, `gripper_left_finger.scad`, `gripper_right_finger.scad`
- `electronics/` — one ventilated base-mounted enclosure in `electronics_tray.scad`, and the compact independent camera post in `camera_mast.scad` with `camera_mount.scad`
- `accessories/` — `cable_holder.scad`, `protective_cover.scad`, `spacer.scad`
- `assembly/vision_x_assembly.scad` — Full kinematic assembly preview.

## Fabrication Readiness Notice
All servo, bearing, shaft, fastener, and electronics PCB dimensions are currently **PROVISIONAL / UNVERIFIED** templates. Do **not** export final fabrication STLs until physical components are measured and `robot/config/3d_printing.yaml` is updated and validated with `python3 scripts/validate_3d_print_design.py`.

## Exporting STL Files (Requires OpenSCAD)
```bash
python3 scripts/export_cad_stl.py --allow-provisional
```
(Remove `--allow-provisional` once `fabrication_ready: true`.)
