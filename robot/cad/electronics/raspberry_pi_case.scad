// VISION-X Raspberry Pi 5 Enclosure (VX-3DP-011) — Provisional Template
include <../config/print_dimensions.scad>

module raspberry_pi_case() {
    outer_l = RPI5_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_w = RPI5_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_h = RPI5_CASE_H + WALL_ENCLOSURE;
    difference() {
        cube([outer_l, outer_w, outer_h]);
        // Inner PCB cavity
        translate([WALL_ENCLOSURE, WALL_ENCLOSURE, WALL_ENCLOSURE])
            cube([RPI5_PCB_L + 2 * TOL_XY, RPI5_PCB_W + 2 * TOL_XY, RPI5_CASE_H + 1]);
        // USB/Ethernet cutout
        translate([outer_l - WALL_ENCLOSURE - 1, WALL_ENCLOSURE + 4, WALL_ENCLOSURE + 3])
            cube([WALL_ENCLOSURE + 2, RPI5_PCB_W - 8, 16]);
        // Ventilation slots on bottom
        for (i = [0 : 4]) {
            translate([18 + i * 12, 10, -0.5])
                cube([4, outer_w - 20, WALL_ENCLOSURE + 1]);
        }
    }
}

raspberry_pi_case();
