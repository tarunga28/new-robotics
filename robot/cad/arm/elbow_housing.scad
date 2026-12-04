// VISION-X Elbow Joint Housing for M3 (VX-3DP-006) — Provisional Parametric Template
// UNVERIFIED M3 measurements required before fabrication:
//   - SERVO_STD_L, SERVO_STD_W, SERVO_STD_H (actual M3 body dimensions)
//   - SERVO_STD_FLANGE, SERVO_STD_HOLE_X, SERVO_STD_HOLE_Y, SERVO_STD_HOLE_D (flange & holes)
//   - SERVO_M3_HORN_OFFSET_Y (servo horn plane offset)
//   - SERVO_M3_SHAFT_CENTER_Z (output spline centerline relative to housing base)
include <../config/print_dimensions.scad>

module elbow_housing() {
    outer_x = max(UPPER_ARM_W, SERVO_STD_W + 2 * WALL_STRUCTURAL);
    outer_y = SERVO_STD_W + 2 * WALL_STRUCTURAL + 6;
    outer_z = SERVO_STD_FLANGE + 2 * WALL_STRUCTURAL;
    difference() {
        translate([-outer_x / 2, -outer_y / 2, 0])
            cube([outer_x, outer_y, outer_z]);
        // M3 servo body pocket (parametric, UNVERIFIED)
        translate([-(SERVO_STD_W + TOL_XY) / 2, -(SERVO_STD_W + TOL_XY) / 2 + SERVO_M3_HORN_OFFSET_Y, WALL_STRUCTURAL])
            cube([SERVO_STD_W + TOL_XY, SERVO_STD_W + TOL_XY, SERVO_STD_L + TOL_XY]);
        // M3 flange mounting holes (parametric, UNVERIFIED)
        for (sz = [-1, 1], sy = [-1, 1]) {
            translate([-outer_x / 2 - 1, sy * SERVO_STD_HOLE_Y / 2, outer_z / 2 + sz * SERVO_STD_HOLE_X / 2])
                rotate([0, 90, 0])
                    cylinder(d = SERVO_STD_HOLE_D + TOL_FASTENER, h = outer_x + 2);
        }
        // Bearing seat along Y axis at SERVO_M3_SHAFT_CENTER_Z (UNVERIFIED)
        translate([0, outer_y / 2 + 1, WALL_STRUCTURAL + SERVO_M3_SHAFT_CENTER_Z])
            rotate([90, 0, 0])
                cylinder(d = BEARING_OD + TOL_BEARING_SEAT, h = outer_y + 2);
    }
}

elbow_housing();
