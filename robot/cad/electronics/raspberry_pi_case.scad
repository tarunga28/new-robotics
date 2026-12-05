// VISION-X Raspberry Pi 5 Enclosure (VX-3DP-011) — Provisional Template (UNVERIFIED)
// Includes internal PCB standoffs, USB/Ethernet/USB-C/HDMI/CSI-DSI cutouts, ventilation,
// tray mounting ears, and optional removable lid.
include <../config/print_dimensions.scad>

module raspberry_pi_case(show_lid = false) {
    outer_l = RPI5_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_w = RPI5_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    outer_h = RPI5_CASE_H + WALL_ENCLOSURE;

    difference() {
        union() {
            cube([outer_l, outer_w, outer_h]);
            // External M3 tray mounting ears
            for (sx = [12, outer_l - 12], sy = [-6, outer_w]) {
                translate([sx - 6, sy, 0])
                    cube([12, 6, WALL_ENCLOSURE + 1]);
            }
        }
        // Inner PCB cavity
        translate([WALL_ENCLOSURE, WALL_ENCLOSURE, WALL_ENCLOSURE])
            cube([RPI5_PCB_L + 2 * TOL_XY, RPI5_PCB_W + 2 * TOL_XY, RPI5_CASE_H + 1]);
        // USB & Ethernet end cutout (+X)
        translate([outer_l - WALL_ENCLOSURE - 1, WALL_ENCLOSURE + 4, WALL_ENCLOSURE + RPI5_STANDOFF_H])
            cube([WALL_ENCLOSURE + 2, RPI5_PCB_W - 8, 17]);
        // Side USB-C power & dual micro-HDMI cutout (-Y)
        translate([WALL_ENCLOSURE + 8, -1, WALL_ENCLOSURE + RPI5_STANDOFF_H])
            cube([44, WALL_ENCLOSURE + 2, 10]);
        // CSI/DSI camera & display ribbon slot (+Y)
        translate([WALL_ENCLOSURE + 22, outer_w - WALL_ENCLOSURE - 1, WALL_ENCLOSURE + RPI5_STANDOFF_H + 6])
            cube([24, WALL_ENCLOSURE + 2, 6]);
        // Bottom ventilation slots
        for (i = [0 : 4]) {
            translate([18 + i * 12, 10, -0.5])
                cube([4, outer_w - 20, WALL_ENCLOSURE + 1]);
        }
        // Tray mounting ear M3 holes
        for (sx = [12, outer_l - 12], sy = [-3, outer_w + 3]) {
            translate([sx, sy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = WALL_ENCLOSURE + 2);
        }
    }
    // 4x Internal PCB standoffs (RPI5_HOLE_X x RPI5_HOLE_Y)
    for (dx = [3.5, 3.5 + RPI5_HOLE_X], dy = [3.5, 3.5 + RPI5_HOLE_Y]) {
        translate([WALL_ENCLOSURE + TOL_XY + dx, WALL_ENCLOSURE + TOL_XY + dy, WALL_ENCLOSURE])
            difference() {
                cylinder(d = 6.0, h = RPI5_STANDOFF_H);
                translate([0, 0, -0.5])
                    cylinder(d = RPI5_HOLE_D, h = RPI5_STANDOFF_H + 1);
            }
    }
    // Optional removable ventilated top lid
    if (show_lid) {
        translate([0, 0, outer_h + 0.5])
            difference() {
                cube([outer_l, outer_w, CASE_LID_THICKNESS]);
                for (i = [0 : 5]) {
                    translate([14 + i * 11, 10, -0.5])
                        cube([4, outer_w - 20, CASE_LID_THICKNESS + 1]);
                }
            }
    }
}

raspberry_pi_case();
