# VISION-X Final System Architecture (`v1.0.0-software`)

## 1. End-to-End Software Stack
- **Robot Model & Kinematics (Parts 2–4)**: Canonical 4-actuator URDF (`robot/urdf/vision_x.urdf`), analytical FK, adaptive damped-least-squares IK.
- **Motion & MuJoCo Simulation (Parts 5–6)**: Cubic, quintic, trapezoidal, and S-curve synchronized 4-joint trajectories; native MJCF MuJoCo simulation (`robot/mujoco/vision_x.xml`).
- **Vision, Detection & Calibration (Parts 7–9)**: Multi-source camera manager, OpenCV HSV/contour/shape detection, intrinsic calibration, undistortion, RANSAC planar homography (`robot_base` metres), and honest monocular 3D depth handling.
- **Pi–ESP32 Protocol & 4-Servo Firmware (Parts 10–12)**: COBS + CRC-16/CCITT-FALSE binary protocol shared 1:1 between Python (`backend/app/communication/`) and C++17 (`firmware/esp32/`), 4-servo rate-limited PWM controller, direction-aware calibration, latched E-stop, and communication watchdog.
- **Pick-and-Place, Dashboard & System Integration (Parts 13–15)**: 24-state deterministic pick-and-place engine, 13-section Next.js 15 dark-graphite dashboard (`dashboard/`), and unified `SystemManager` (`/api/v1/system/*`).
- **3D-Printable Mechanical Design Update (Non-Part-16 Repository Update)**: Parametric OpenSCAD source (`robot/cad/`, 16 printable components + full assembly), `robot/config/3d_printing.yaml`, `robot/config/manufacturing_bom.yaml`, automated validator (`scripts/validate_3d_print_design.py`), and reproducible STL export script (`scripts/export_cad_stl.py`). `fabrication_ready: false` until physical hardware dimensions and structural inputs are verified.
