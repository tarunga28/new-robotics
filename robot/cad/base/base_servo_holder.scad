// VISION-X Base Servo Holder for M1 (VX-3DP-003) — Provisional Parametric Template
include <../config/print_dimensions.scad>

module base_servo_holder() {
    outer_l = SERVO_STD_FLANGE + 2 * WALL_STRUCTURAL;
    outer_w = SERVO_STD_W + 2 * WALL_STRUCTURAL;
    holder_h = 14.0;
    difference() {
        translate([-outer_l / 2, -outer_w / 2, 0])
            cube([outer_l, outer_w, holder_h]);
        // Servo body pocket (with XY clearance)
        translate([-(SERVO_STD_L + TOL_XY) / 2, -(SERVO_STD_W + TOL_XY) / 2, -0.5])
            cube([SERVO_STD_L + TOL_XY, SERVO_STD_W + TOL_XY, holder_h + 1.0]);
        // 4x Servo flange mounting holes
        for (sx = [-1, 1], sy = [-1, 1]) {
            translate([sx * SERVO_STD_HOLE_X / 2, sy * SERVO_STD_HOLE_Y / 2, -0.5])
                cylinder(d = SERVO_STD_HOLE_D + TOL_FASTENER, h = holder_h + 1.0);
        }
    }
}

base_servo_holder();
