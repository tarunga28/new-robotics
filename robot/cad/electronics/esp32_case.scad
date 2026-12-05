// VISION-X ESP32 DevKit Enclosure + Retained Lid (VX-3DP-012) — Provisional Template (UNVERIFIED)
// 4x corner lid-retention bosses (LID_BOSS_D = 9.6mm, LID_SCREW_INSET = 4.8mm -> 2.50mm wall >= 2.4mm).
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
        // Notch inner lip around 4 corner bosses + 4x matching M3 clearance holes
        for (sx = [LID_SCREW_INSET, outer_l - LID_SCREW_INSET],
             sy = [LID_SCREW_INSET, outer_w - LID_SCREW_INSET]) {
            translate([sx, sy, -2.5])
                cylinder(d = LID_BOSS_D + 2 * TOL_XY, h = 2.5);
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
            for (sx = [ESP32_EAR_INSET_X, outer_l - ESP32_EAR_INSET_X], sy = [-6, outer_w]) {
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
        // 4x Tray mounting ear M3 holes
        for (sx = [ESP32_EAR_INSET_X, outer_l - ESP32_EAR_INSET_X],
             sy = [-ESP32_EAR_OFFSET_Y, outer_w + ESP32_EAR_OFFSET_Y]) {
            translate([sx, sy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = WALL_ENCLOSURE + 2);
        }
    }
    // 4x Reinforced corner lid-retention bosses with M3 heat-set insert holes (>= 2.50mm wall)
    for (sx = [LID_SCREW_INSET, outer_l - LID_SCREW_INSET],
         sy = [LID_SCREW_INSET, outer_w - LID_SCREW_INSET]) {
        translate([sx, sy, outer_h - 8.0])
            difference() {
                cylinder(d = LID_BOSS_D, h = 8.0);
                translate([0, 0, 1.5])
                    cylinder(d = M3_INSERT_D, h = 7.0);
            }
    }
    // 4x Internal PCB standoffs fused into floor by CAD_FUSE_EPSILON (0.2mm) -> 1 connected body
    for (dx = [3, ESP32_PCB_L - 3], dy = [3, ESP32_PCB_W - 3]) {
        translate([WALL_ENCLOSURE + TOL_XY + dx, WALL_ENCLOSURE + TOL_XY + dy, WALL_ENCLOSURE - CAD_FUSE_EPSILON])
            cylinder(d = 4.5, h = ESP32_STANDOFF_H + CAD_FUSE_EPSILON);
    }
    if (show_lid) {
        translate([0, 0, outer_h + lid_lift_z])
            esp32_lid();
    }
}

esp32_case();
