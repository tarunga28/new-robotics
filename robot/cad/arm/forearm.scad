// VISION-X Forearm Structural Link (VX-3DP-007) — Provisional Template
include <../config/print_dimensions.scad>

module forearm() {
    difference() {
        translate([-FOREARM_W / 2, -FOREARM_D / 2, 0])
            cube([FOREARM_W, FOREARM_D, FOREARM_LEN]);
        // Hollow internal channel (cable routing & optional metal reinforcement)
        translate([-(FOREARM_W - 2 * WALL_STRUCTURAL) / 2, -(FOREARM_D - 2 * WALL_STRUCTURAL) / 2, 16])
            cube([FOREARM_W - 2 * WALL_STRUCTURAL, FOREARM_D - 2 * WALL_STRUCTURAL, FOREARM_LEN - 32]);
        // Elbow pivot bore (Y axis)
        translate([0, FOREARM_D / 2 + 1, 10])
            rotate([90, 0, 0])
                cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = FOREARM_D + 2);
        // Gripper mounting holes at wrist end (z = FOREARM_LEN)
        for (sx = [-1, 1], sy = [-1, 1]) {
            translate([sx * 9, sy * 9, FOREARM_LEN - 12])
                cylinder(d = M3_INSERT_D, h = 13);
        }
    }
}

forearm();
