// VISION-X Gripper Body for M4 (VX-3DP-008) — Provisional Template
include <../config/print_dimensions.scad>

module gripper_body() {
    difference() {
        translate([-GRIPPER_BASE_X / 2, -GRIPPER_BASE_Y / 2, 0])
            cube([GRIPPER_BASE_X, GRIPPER_BASE_Y, GRIPPER_BASE_Z]);
        // M4 gripper servo pocket
        translate([-(SERVO_GRP_L + TOL_XY) / 2, -(SERVO_GRP_W + TOL_XY) / 2, WALL_ENCLOSURE])
            cube([SERVO_GRP_L + TOL_XY, SERVO_GRP_W + TOL_XY, GRIPPER_BASE_Z]);
        // Left & right finger pivot bores along X axis (coupled to M4, no 5th motor)
        for (sy = [-1, 1]) {
            translate([-GRIPPER_BASE_X / 2 - 1, sy * GRIPPER_FINGER_Y_OFFSET, GRIPPER_BASE_Z - 6])
                rotate([0, 90, 0])
                    cylinder(d = M3_CLEARANCE_D, h = GRIPPER_BASE_X + 2);
        }
    }
}

gripper_body();
