// VISION-X Joint Protective Cover (VX-3DP-015) — Provisional Template
include <../config/print_dimensions.scad>

module protective_cover() {
    difference() {
        cylinder(r = TURRET_RADIUS + WALL_ENCLOSURE, h = 12);
        translate([0, 0, -0.5])
            cylinder(r = TURRET_RADIUS + TOL_XY, h = 12 - WALL_ENCLOSURE + 0.5);
    }
}

protective_cover();
