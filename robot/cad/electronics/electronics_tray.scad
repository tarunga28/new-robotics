// VISION-X Connected Electronics Mounting Tray (VX-3DP-017) — Provisional Template
// Mechanically connects Raspberry Pi 5 & ESP32 enclosures to the stationary base flange (+X side).
include <../config/print_dimensions.scad>

module electronics_tray() {
    difference() {
        union() {
            // Rigid bridge arm overlapping stationary base flange (+X)
            translate([-12, -24, 0])
                cube([TRAY_BRIDGE_LEN + 12, 48, TRAY_THICKNESS]);
            // Main electronics deck
            translate([TRAY_BRIDGE_LEN, -TRAY_WIDTH_Y / 2, 0])
                cube([TRAY_LENGTH_X, TRAY_WIDTH_Y, TRAY_THICKNESS]);
        }
        // Cable-routing slot between base and deck
        translate([TRAY_BRIDGE_LEN - 8, -12, -0.5])
            cube([12, 24, TRAY_THICKNESS + 1]);
        // M3 mounting holes for Raspberry Pi 5 & ESP32 enclosures
        for (dx = [20, TRAY_LENGTH_X - 20], dy = [-TRAY_WIDTH_Y / 2 + 12, TRAY_WIDTH_Y / 2 - 12]) {
            translate([TRAY_BRIDGE_LEN + dx, dy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = TRAY_THICKNESS + 1);
        }
    }
}

electronics_tray();
