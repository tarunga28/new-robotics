// VISION-X Raspberry Pi 5 Enclosure + Retained Lid (VX-3DP-011) — Provisional Template (UNVERIFIED)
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
        // 4x Matching M3 corner lid-retention screw holes
        for (sx = [4.0, outer_l - 4.0], sy = [4.0, outer_w - 4.0]) {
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
            for (sx = [12, outer_l - 12], sy = [-6, outer_w]) {
                translate([sx - 6, sy, 0])
                    cube([12, 6, WALL_ENCLOSURE + 1]);
            }
        }
        translate([WALL_ENCLOSURE, WALL_ENCLOSURE, WALL_ENCLOSURE])
            cube([RPI5_PCB_L + 2 * TOL_XY, RPI5_PCB_W + 2 * TOL_XY, RPI5_CASE_H + 1]);
        translate([outer_l - WALL_ENCLOSURE - 1, WALL_ENCLOSURE + 4, WALL_ENCLOSURE + RPI5_STANDOFF_H])
            cube([WALL_ENCLOSURE + 2, RPI5_PCB_W - 8, 17]);
        translate([WALL_ENCLOSURE + 8, -1, WALL_ENCLOSURE + RPI5_STANDOFF_H])
            cube([44, WALL_ENCLOSURE + 2, 10]);
        translate([WALL_ENCLOSURE + 22, outer_w - WALL_ENCLOSURE - 1, WALL_ENCLOSURE + RPI5_STANDOFF_H + 6])
            cube([24, WALL_ENCLOSURE + 2, 6]);
        for (i = [0 : 4]) {
            translate([18 + i * 12, 10, -0.5])
                cube([4, outer_w - 20, WALL_ENCLOSURE + 1]);
        }
        for (sx = [12, outer_l - 12], sy = [-3, outer_w + 3]) {
            translate([sx, sy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = WALL_ENCLOSURE + 2);
        }
        // 4x Corner M3 heat-set insert holes for lid retention
        for (sx = [4.0, outer_l - 4.0], sy = [4.0, outer_w - 4.0]) {
            translate([sx, sy, outer_h - 6.0])
                cylinder(d = M3_INSERT_D, h = 6.5);
        }
    }
    for (dx = [3.5, 3.5 + RPI5_HOLE_X], dy = [3.5, 3.5 + RPI5_HOLE_Y]) {
        translate([WALL_ENCLOSURE + TOL_XY + dx, WALL_ENCLOSURE + TOL_XY + dy, WALL_ENCLOSURE])
            difference() {
                cylinder(d = 6.0, h = RPI5_STANDOFF_H);
                translate([0, 0, -0.5])
                    cylinder(d = RPI5_HOLE_D, h = RPI5_STANDOFF_H + 1);
            }
    }
    if (show_lid) {
        translate([0, 0, outer_h + lid_lift_z])
            raspberry_pi_lid();
    }
}

raspberry_pi_case();
