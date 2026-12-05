// VISION-X ESP32 DevKit Enclosure + Retained Lid (VX-3DP-012) — Provisional Template (UNVERIFIED)
include <../config/print_dimensions.scad>

module esp32_lid() {
    outer_l = ESP32_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_w = ESP32_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    difference() {
        union() {
            cube([outer_l, outer_w, CASE_LID_THICKNESS]);
            translate([WALL_ENCLOSURE + TOL_XY, WALL_ENCLOSURE + TOL_XY, -2.0])
                cube([ESP32_PCB_L, ESP32_PCB_W, 2.0]);
        }
        translate([WALL_ENCLOSURE + TOL_XY + 2.0, WALL_ENCLOSURE + TOL_XY + 2.0, -2.5])
            cube([ESP32_PCB_L - 4.0, ESP32_PCB_W - 4.0, 3.0]);
        // 4x Matching M3 corner lid-retention screw holes
        for (sx = [4.0, outer_l - 4.0], sy = [4.0, outer_w - 4.0]) {
            translate([sx, sy, -2.5])
                cylinder(d = M3_CLEARANCE_D, h = CASE_LID_THICKNESS + 3.0);
        }
        for (i = [0 : 2]) {
            translate([14 + i * 12, 6, -0.5])
                cube([4, outer_w - 12, CASE_LID_THICKNESS + 1]);
        }
    }
}

module esp32_case(show_lid = false, lid_lift_z = 0) {
    outer_l = ESP32_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_w = ESP32_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_h = ESP32_CASE_H + WALL_ENCLOSURE;

    difference() {
        union() {
            cube([outer_l, outer_w, outer_h]);
            for (sx = [10, outer_l - 10], sy = [-6, outer_w]) {
                translate([sx - 5, sy, 0])
                    cube([10, 6, WALL_ENCLOSURE + 1]);
            }
        }
        translate([WALL_ENCLOSURE, WALL_ENCLOSURE, WALL_ENCLOSURE])
            cube([ESP32_PCB_L + 2 * TOL_XY, ESP32_PCB_W + 2 * TOL_XY, ESP32_CASE_H + 1]);
        translate([-1, outer_w / 2 - 6, WALL_ENCLOSURE + ESP32_STANDOFF_H])
            cube([WALL_ENCLOSURE + 2, 12, 8]);
        translate([outer_l - WALL_ENCLOSURE - 1, 6, WALL_ENCLOSURE + ESP32_STANDOFF_H + 2])
            cube([WALL_ENCLOSURE + 2, outer_w - 12, 8]);
        for (i = [0 : 2]) {
            translate([14 + i * 12, 6, -0.5])
                cube([4, outer_w - 12, WALL_ENCLOSURE + 1]);
        }
        for (sx = [10, outer_l - 10], sy = [-3, outer_w + 3]) {
            translate([sx, sy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = WALL_ENCLOSURE + 2);
        }
        // 4x Corner M3 heat-set insert holes for lid retention
        for (sx = [4.0, outer_l - 4.0], sy = [4.0, outer_w - 4.0]) {
            translate([sx, sy, outer_h - 6.0])
                cylinder(d = M3_INSERT_D, h = 6.5);
        }
    }
    for (dx = [3, ESP32_PCB_L - 3], dy = [3, ESP32_PCB_W - 3]) {
        translate([WALL_ENCLOSURE + TOL_XY + dx, WALL_ENCLOSURE + TOL_XY + dy, WALL_ENCLOSURE])
            cylinder(d = 4.5, h = ESP32_STANDOFF_H);
    }
    if (show_lid) {
        translate([0, 0, outer_h + lid_lift_z])
            esp32_lid();
    }
}

esp32_case();
