// VISION-X Upper Arm Structural Link (VX-3DP-005) — Provisional Template
// Coaxial pivot bores at local Z = 0 (shoulder, assembly Z = 110mm) and Z = UPPER_ARM_LEN (150mm, assembly Z = 260mm).
include <../config/print_dimensions.scad>

module upper_arm() {
    difference() {
        translate([-UPPER_ARM_W / 2, -UPPER_ARM_D / 2, -JOINT_CLEVIS_MARGIN])
            cube([UPPER_ARM_W, UPPER_ARM_D, UPPER_ARM_LEN + 2 * JOINT_CLEVIS_MARGIN]);
        // Hollow internal channel (cable routing & optional metal reinforcement rod)
        translate([-(UPPER_ARM_W - 2 * WALL_STRUCTURAL) / 2, -(UPPER_ARM_D - 2 * WALL_STRUCTURAL) / 2, JOINT_CLEVIS_MARGIN + 4])
            cube([UPPER_ARM_W - 2 * WALL_STRUCTURAL, UPPER_ARM_D - 2 * WALL_STRUCTURAL, UPPER_ARM_LEN - 2 * (JOINT_CLEVIS_MARGIN + 4)]);
        // Side cable-routing access slot connecting internal channel to exterior (1 connected shell)
        translate([-UPPER_ARM_W / 2 - 1, -6, JOINT_CLEVIS_MARGIN + 10])
            cube([WALL_STRUCTURAL + 2, 12, UPPER_ARM_LEN - 2 * (JOINT_CLEVIS_MARGIN + 10)]);
        // Coaxial shoulder pivot bore (Y axis at local z = 0)
        translate([0, UPPER_ARM_D / 2 + 1, 0])
            rotate([90, 0, 0])
                cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = UPPER_ARM_D + 2);
        // Coaxial elbow pivot bore (Y axis at local z = UPPER_ARM_LEN = 150mm)
        translate([0, UPPER_ARM_D / 2 + 1, UPPER_ARM_LEN])
            rotate([90, 0, 0])
                cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = UPPER_ARM_D + 2);
    }
}

upper_arm();
