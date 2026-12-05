// VISION-X Connected Electronics Mounting Tray (VX-3DP-017) — Provisional Template
// Mechanically bolts to the stationary base flange (+X side) via 2x M4 bolts + side gussets.
include <../config/print_dimensions.scad>

module electronics_tray() {
    difference() {
        union() {
            // Reinforced bolted mounting clamp boss overlapping stationary base flange (+X)
            translate([-14, -24, 0])
                cube([TRAY_BRIDGE_LEN + 14, 48, TRAY_THICKNESS + 2]);
            // Main electronics deck
            translate([TRAY_BRIDGE_LEN, -TRAY_WIDTH_Y / 2, 0])
                cube([TRAY_LENGTH_X, TRAY_WIDTH_Y, TRAY_THICKNESS]);
            // Triangular stiffening gussets on both sides of bridge
            for (sy = [-1, 1]) {
                translate([0, sy * 22 - 2, TRAY_THICKNESS])
                    linear_extrude(height = 4)
                        polygon(points = [[0, 0], [TRAY_BRIDGE_LEN + 8, 0], [TRAY_BRIDGE_LEN + 8, sy * 18]]);
            }
        }
        // 2x M4 bolted attachment holes at stationary base flange interface
        for (sy = [-1, 1]) {
            translate([-7, sy * TRAY_BOLT_SPACING_Y / 2, -0.5])
                cylinder(d = M4_CLEARANCE_D, h = TRAY_THICKNESS + 3);
        }
        // Cable-routing pass-through slot between base and deck
        translate([TRAY_BRIDGE_LEN - 6, -14, -0.5])
            cube([10, 28, TRAY_THICKNESS + 3]);
        // 4x M3 mounting holes for Raspberry Pi 5 & ESP32 enclosure ears
        for (dx = [20, TRAY_LENGTH_X - 20], dy = [-TRAY_WIDTH_Y / 2 + 12, TRAY_WIDTH_Y / 2 - 12]) {
            translate([TRAY_BRIDGE_LEN + dx, dy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = TRAY_THICKNESS + 1);
        }
    }
}

electronics_tray();
