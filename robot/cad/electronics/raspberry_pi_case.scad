// VISION-X Raspberry Pi 5 Enclosure + Retained Lid (VX-3DP-011) — Provisional Template (UNVERIFIED)
// 4x corner lid-retention bosses (LID_BOSS_D = 9.6mm, LID_SCREW_INSET = 4.8mm -> 2.50mm wall >= 2.4mm).
include <../config/print_dimensions.scad>

module raspberry_pi_lid() {
    outer_l = RPI5_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_w = RPI5_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    difference() {
        union() {
            cube([outer_l, outer_w, CASE_LID_THICKNESS]);
            // Inner alignment lip with TOL_XY clearance
            translate([WALL_ENCLOSURE + TOL_XY, WALL_ENCLOSURE + TOL_XY, -2.0])
                cube([RPI5_PCB_L, RPI5_PCB_W, 2.0]);
        }
        // Hollow interior of alignment lip
        translate([WALL_ENCLOSURE + TOL_XY + 2.0, WALL_ENCLOSURE + TOL_XY + 2.0, -2.5])
            cube([RPI5_PCB_L - 4.0, RPI5_PCB_W - 4.0, 3.0]);
        // Notch inner lip around 4 corner bosses + 4x matching M3 clearance holes
        for (sx = [LID_SCREW_INSET, outer_l - LID_SCREW_INSET],
             sy = [LID_SCREW_INSET, outer_w - LID_SCREW_INSET]) {
            translate([sx, sy, -2.5])
                cylinder(d = LID_BOSS_D + 2 * TOL_XY, h = 2.5);
            translate([sx, sy, -2.5])
                cylinder(d = M3_CLEARANCE_D, h = CASE_LID_THICKNESS + 3.0);
        }
        // Top ventilation slots
        for (i = [0 : 5]) {
            translate([14 + i * 11, 10, -0.5])
                cube([4, outer_w - 20, CASE_LID_THICKNESS + 1]);
        }
    }
}

module raspberry_pi_case(show_lid = false, lid_lift_z = 0) {
    outer_l = RPI5_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_w = RPI5_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_h = RPI5_CASE_H + WALL_ENCLOSURE;

    difference() {
        union() {
            cube([outer_l, outer_w, outer_h]);
            // 4x External M3 tray mounting ears
            for (sx = [RPI5_EAR_INSET_X, outer_l - RPI5_EAR_INSET_X], sy = [-6, outer_w]) {
                translate([sx - 6, sy, 0])
                    cube([12, 6, WALL_ENCLOSURE + 1]);
            }
        }
        // Inner PCB cavity
        translate([WALL_ENCLOSURE, WALL_ENCLOSURE, WALL_ENCLOSURE])
            cube([RPI5_PCB_L + 2 * TOL_XY, RPI5_PCB_W + 2 * TOL_XY, RPI5_CASE_H + 1]);
        // Connector cutouts (USB/Ethernet, USB-C/HDMI, CSI/DSI)
        translate([outer_l - WALL_ENCLOSURE - 1, WALL_ENCLOSURE + 4, WALL_ENCLOSURE + RPI5_STANDOFF_H])
            cube([WALL_ENCLOSURE + 2, RPI5_PCB_W - 8, 17]);
        translate([WALL_ENCLOSURE + 8, -1, WALL_ENCLOSURE + RPI5_STANDOFF_H])
            cube([44, WALL_ENCLOSURE + 2, 10]);
        translate([WALL_ENCLOSURE + 22, outer_w - WALL_ENCLOSURE - 1, WALL_ENCLOSURE + RPI5_STANDOFF_H + 6])
            cube([24, WALL_ENCLOSURE + 2, 6]);
        // Bottom ventilation slots
        for (i = [0 : 4]) {
            translate([18 + i * 12, 10, -0.5])
                cube([4, outer_w - 20, WALL_ENCLOSURE + 1]);
        }
        // 4x Tray mounting ear M3 holes
        for (sx = [RPI5_EAR_INSET_X, outer_l - RPI5_EAR_INSET_X],
             sy = [-RPI5_EAR_OFFSET_Y, outer_w + RPI5_EAR_OFFSET_Y]) {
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
    for (dx = [3.5, 3.5 + RPI5_HOLE_X], dy = [3.5, 3.5 + RPI5_HOLE_Y]) {
        translate([WALL_ENCLOSURE + TOL_XY + dx, WALL_ENCLOSURE + TOL_XY + dy, WALL_ENCLOSURE - CAD_FUSE_EPSILON])
            difference() {
                cylinder(d = 6.0, h = RPI5_STANDOFF_H + CAD_FUSE_EPSILON);
                translate([0, 0, CAD_FUSE_EPSILON])
                    cylinder(d = RPI5_HOLE_D, h = RPI5_STANDOFF_H + 1.0);
            }
    }
    if (show_lid) {
        translate([0, 0, outer_h + lid_lift_z])
            raspberry_pi_lid();
    }
}

raspberry_pi_case();
