# VISION-X 3D-Printed Meshes (`robot/meshes/printed/`)

This directory is the designated output location for CAD-exported `.stl` meshes generated from `robot/cad/` via `scripts/export_cad_stl.py`.

**Current Status**: No `.stl` files are committed yet because:
1. OpenSCAD is not installed in the automated software build environment.
2. Physical servo, bearing, shaft, and hardware interface dimensions in `robot/config/3d_printing.yaml` are currently marked `UNVERIFIED` (`fabrication_ready: false`).

Once physical measurements are verified and OpenSCAD is available, run `python3 scripts/export_cad_stl.py` to generate individual `.stl` meshes here and update `robot/urdf/vision_x.urdf` and `robot/mujoco/vision_x.xml` mesh references.
