// VISION-X Gripper Right Finger — Coupled Mimic (VX-3DP-010) — Provisional Template
include <../config/print_dimensions.scad>

module gripper_right_finger() {
    difference() {
        translate([-GRIPPER_FINGER_X / 2, -GRIPPER_FINGER_Y / 2, 0])
            cube([GRIPPER_FINGER_X, GRIPPER_FINGER_Y, GRIPPER_FINGER_Z]);
        // Pivot bore along X axis
        translate([-GRIPPER_FINGER_X / 2 - 1, 0, 5])
            rotate([0, 90, 0])
                cylinder(d = M3_CLEARANCE_D, h = GRIPPER_FINGER_X + 2);
    }
}

gripper_right_finger();
