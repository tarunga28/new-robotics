// VISION-X Shoulder Joint Housing / Turret for M2 (VX-3DP-004) — Provisional Template
// Coaxial shoulder pivot bore centered at local Z = TURRET_HEIGHT (60mm -> assembly Z = 110mm).
include <../config/print_dimensions.scad>

module shoulder_housing() {
    difference() {
        union() {
            cylinder(r = TURRET_RADIUS, h = TURRET_HEIGHT);
            // Clevis ears extending around coaxial shoulder axis at z = TURRET_HEIGHT
            translate([-UPPER_ARM_W / 2 - WALL_STRUCTURAL, -TURRET_RADIUS * 0.75, TURRET_HEIGHT - JOINT_CLEVIS_MARGIN])
                cube([UPPER_ARM_W + 2 * WALL_STRUCTURAL, TURRET_RADIUS * 1.5, 2 * JOINT_CLEVIS_MARGIN]);
        }
        // Bottom servo horn / shaft bore
        translate([0, 0, -0.5])
            cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = 16.0);
        // Internal weight-reduction and M2 servo pocket
        translate([-(SERVO_STD_L + TOL_XY) / 2, -(SERVO_STD_W + TOL_XY) / 2, WALL_STRUCTURAL + 6])
            cube([SERVO_STD_L + TOL_XY, SERVO_STD_W + TOL_XY, TURRET_HEIGHT]);
        // Clearance slot for upper_arm link between clevis ears
        translate([-UPPER_ARM_W / 2 - TOL_XY, -UPPER_ARM_D / 2 - TOL_XY, TURRET_HEIGHT - JOINT_CLEVIS_MARGIN - 0.5])
            cube([UPPER_ARM_W + 2 * TOL_XY, UPPER_ARM_D + 2 * TOL_XY, 2 * JOINT_CLEVIS_MARGIN + 2]);
        // Coaxial horizontal shoulder bearing bore along Y axis at z = TURRET_HEIGHT (60mm)
        translate([0, TURRET_RADIUS + 1, TURRET_HEIGHT])
            rotate([90, 0, 0])
                cylinder(d = BEARING_OD + TOL_BEARING_SEAT, h = 2 * TURRET_RADIUS + 2);
    }
}

shoulder_housing();
