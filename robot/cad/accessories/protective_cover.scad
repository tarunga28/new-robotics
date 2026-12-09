// VISION-X Joint Protective Cover (VX-3DP-015) — Provisional Template
include <../config/print_dimensions.scad>

module protective_cover() {
    difference() {
        cylinder(r = TURRET_RADIUS + WALL_ENCLOSURE, h = 12);
        // Keep the turret opening clear through the full cover height. A blind
        // cut left a solid cap that penetrated the shoulder housing at the seam.
        translate([0, 0, -0.5])
            cylinder(r = TURRET_RADIUS + TOL_XY, h = 13.0);
    }
}

protective_cover();
