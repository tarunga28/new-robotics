// VISION-X Shoulder Joint Housing / Turret for M2 (VX-3DP-004) — Provisional Template
// Coaxial shoulder pivot bore centered at local Z = TURRET_HEIGHT (60mm -> assembly Z = 110mm).
include <../config/print_dimensions.scad>

module shoulder_housing() {
    difference() {
        union() {
            cylinder(r = TURRET_RADIUS, h = TURRET_HEIGHT);
            // Taller clevis ears preserve >=2.4 mm bearing-seat ligament around
            // the coaxial shoulder axis (nominal ligament: (32 - 22.15)/2=4.925 mm).
            translate([-UPPER_ARM_W / 2 - WALL_STRUCTURAL,
                       -TURRET_RADIUS * 0.75,
                       TURRET_HEIGHT - SHOULDER_CLEVIS_HEIGHT / 2])
                cube([UPPER_ARM_W + 2 * WALL_STRUCTURAL,
                      TURRET_RADIUS * 1.5, SHOULDER_CLEVIS_HEIGHT]);
        }
        // Bottom servo horn / shaft bore
        translate([0, 0, -0.5])
            cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = 16.0);
        // Internal weight-reduction and M2 servo pocket
        translate([-(SERVO_STD_L + TOL_XY) / 2, -(SERVO_STD_W + TOL_XY) / 2, WALL_STRUCTURAL + 6])
            cube([SERVO_STD_L + TOL_XY, SERVO_STD_W + TOL_XY, TURRET_HEIGHT]);
        // Clearance slot for upper_arm link between clevis ears
        // The pivoting upper arm sweeps across the turret radius at the joint.
        // Keep a through-slot between the +/-Y clevis ears for the full swept
        // XZ envelope, with a small radial and vertical clearance.
        translate([-(TURRET_RADIUS + TOL_XY),
                   -UPPER_ARM_D / 2 - TOL_XY,
                   TURRET_HEIGHT - JOINT_CLEVIS_MARGIN - 9.5])
            cube([2 * (TURRET_RADIUS + TOL_XY), UPPER_ARM_D + 2 * TOL_XY,
                  SHOULDER_CLEVIS_HEIGHT + 11.0]);
        // Coaxial horizontal shoulder bearing bore along Y axis at z = TURRET_HEIGHT (60mm)
        translate([0, TURRET_RADIUS + 1, TURRET_HEIGHT])
            rotate([90, 0, 0])
                cylinder(d = BEARING_OD + TOL_BEARING_SEAT, h = 2 * TURRET_RADIUS + 2);
    }
}

shoulder_housing();
