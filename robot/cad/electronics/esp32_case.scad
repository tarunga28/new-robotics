// VISION-X ESP32 DevKit Enclosure (VX-3DP-012) — Provisional Template
include <../config/print_dimensions.scad>

module esp32_case() {
    outer_l = ESP32_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_w = ESP32_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_h = ESP32_CASE_H + WALL_ENCLOSURE;
    difference() {
        cube([outer_l, outer_w, outer_h]);
        translate([WALL_ENCLOSURE, WALL_ENCLOSURE, WALL_ENCLOSURE])
            cube([ESP32_PCB_L + 2 * TOL_XY, ESP32_PCB_W + 2 * TOL_XY, ESP32_CASE_H + 1]);
        // USB port cutout
        translate([-1, outer_w / 2 - 6, WALL_ENCLOSURE + 3])
            cube([WALL_ENCLOSURE + 2, 12, 8]);
    }
}

esp32_case();
