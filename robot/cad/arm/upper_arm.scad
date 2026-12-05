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
        // Two compact Ø8mm cable-routing ports near ends (preserves closed-tube torsional section & 1 connected shell)
        for (pz = [JOINT_CLEVIS_MARGIN + 14, UPPER_ARM_LEN - JOINT_CLEVIS_MARGIN - 14]) {
            translate([-UPPER_ARM_W / 2 - 1, 0, pz])
                rotate([0, 90, 0])
                    cylinder(d = 8.0, h = WALL_STRUCTURAL + 2);
        }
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
