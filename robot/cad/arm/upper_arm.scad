// VISION-X Upper Arm Structural Link (VX-3DP-005) — Provisional Template
include <../config/print_dimensions.scad>

module upper_arm() {
    difference() {
        translate([-UPPER_ARM_W / 2, -UPPER_ARM_D / 2, 0])
            cube([UPPER_ARM_W, UPPER_ARM_D, UPPER_ARM_LEN]);
        // Hollow internal channel (also accommodates optional metal reinforcement rod)
        translate([-(UPPER_ARM_W - 2 * WALL_STRUCTURAL) / 2, -(UPPER_ARM_D - 2 * WALL_STRUCTURAL) / 2, 18])
            cube([UPPER_ARM_W - 2 * WALL_STRUCTURAL, UPPER_ARM_D - 2 * WALL_STRUCTURAL, UPPER_ARM_LEN - 36]);
        // Shoulder pivot bore (Y axis at z = 0)
        translate([0, UPPER_ARM_D / 2 + 1, 10])
            rotate([90, 0, 0])
                cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = UPPER_ARM_D + 2);
        // Elbow pivot bore (Y axis at z = UPPER_ARM_LEN - 10)
        translate([0, UPPER_ARM_D / 2 + 1, UPPER_ARM_LEN - 10])
            rotate([90, 0, 0])
                cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = UPPER_ARM_D + 2);
    }
}

upper_arm();
