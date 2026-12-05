// VISION-X ESP32 DevKit Enclosure (VX-3DP-012) — Provisional Template (UNVERIFIED)
// Includes internal PCB standoffs, USB cutout, GPIO cable slot, ventilation, tray ears, and optional lid.
include <../config/print_dimensions.scad>

module esp32_case(show_lid = false) {
    outer_l = ESP32_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_w = ESP32_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_h = ESP32_CASE_H + WALL_ENCLOSURE;

    difference() {
        union() {
            cube([outer_l, outer_w, outer_h]);
            // External M3 tray mounting ears
            for (sx = [10, outer_l - 10], sy = [-6, outer_w]) {
                translate([sx - 5, sy, 0])
                    cube([10, 6, WALL_ENCLOSURE + 1]);
            }
        }
        translate([WALL_ENCLOSURE, WALL_ENCLOSURE, WALL_ENCLOSURE])
            cube([ESP32_PCB_L + 2 * TOL_XY, ESP32_PCB_W + 2 * TOL_XY, ESP32_CASE_H + 1]);
        // USB port cutout (-X)
        translate([-1, outer_w / 2 - 6, WALL_ENCLOSURE + ESP32_STANDOFF_H])
            cube([WALL_ENCLOSURE + 2, 12, 8]);
        // Servo & E-stop GPIO wiring exit slot (+X)
        translate([outer_l - WALL_ENCLOSURE - 1, 6, WALL_ENCLOSURE + ESP32_STANDOFF_H + 2])
            cube([WALL_ENCLOSURE + 2, outer_w - 12, 8]);
        // Bottom ventilation slots
        for (i = [0 : 2]) {
            translate([14 + i * 12, 6, -0.5])
                cube([4, outer_w - 12, WALL_ENCLOSURE + 1]);
        }
        // Tray mounting ear M3 holes
        for (sx = [10, outer_l - 10], sy = [-3, outer_w + 3]) {
            translate([sx, sy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = WALL_ENCLOSURE + 2);
        }
    }
    // 4x Internal PCB corner standoffs
    for (dx = [3, ESP32_PCB_L - 3], dy = [3, ESP32_PCB_W - 3]) {
        translate([WALL_ENCLOSURE + TOL_XY + dx, WALL_ENCLOSURE + TOL_XY + dy, WALL_ENCLOSURE])
            cylinder(d = 4.5, h = ESP32_STANDOFF_H);
    }
    if (show_lid) {
        translate([0, 0, outer_h + 0.5])
            cube([outer_l, outer_w, CASE_LID_THICKNESS]);
    }
}

esp32_case();
