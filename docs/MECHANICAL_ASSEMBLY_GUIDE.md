# VISION-X Mechanical Assembly Guide

## Critical Hardware Principles
- Use **metal ball bearings** (provisional `608ZZ`) and **metal shafts** (provisional 8mm stainless) at rotating joints (`M1`, `M2`, `M3`).
- Use **brass heat-set inserts** or **through-bolts with locknuts and washers** at all load-bearing joints.
- Never replace the physical power-disconnect E-stop switch, fuses, or electrical connectors with 3D-printed parts.

## Assembly Order
1. Install M1 servo into `base_servo_holder` and mount inside `base_housing` on `base_mount`.
2. Press-fit base bearing into `base_housing`, mount `shoulder_housing` (turret), and install M2 servo.
3. Assemble `upper_arm` onto shoulder shaft/bearing, mount `elbow_housing` and M3 servo, and attach `forearm`.
4. Mount `gripper_body` to forearm wrist, install M4 servo, and attach mechanically coupled `gripper_left_finger` and `gripper_right_finger`.
5. Mount Raspberry Pi 5, ESP32 DevKit, and camera in their enclosures/brackets and route cables through `cable_holder` clips.
