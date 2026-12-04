// VISION-X Shoulder Joint Housing / Turret for M2 (VX-3DP-004) — Provisional Template
include <../config/print_dimensions.scad>

module shoulder_housing() {
    difference() {
        cylinder(r = TURRET_RADIUS, h = TURRET_HEIGHT);
        // Bottom servo horn / shaft bore
        translate([0, 0, -0.5])
            cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = 16.0);
        // Internal weight-reduction and M2 servo pocket
        translate([-(SERVO_STD_L + TOL_XY) / 2, -(SERVO_STD_W + TOL_XY) / 2, WALL_STRUCTURAL + 6])
            cube([SERVO_STD_L + TOL_XY, SERVO_STD_W + TOL_XY, TURRET_HEIGHT]);
        // Horizontal shoulder shaft bore along Y axis at z = TURRET_HEIGHT - 12
        translate([0, TURRET_RADIUS + 1, TURRET_HEIGHT - 12])
            rotate([90, 0, 0])
                cylinder(d = BEARING_OD + TOL_BEARING_SEAT, h = 2 * TURRET_RADIUS + 2);
    }
}

shoulder_housing();
