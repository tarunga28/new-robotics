// VISION-X Connected Electronics Mounting Tray (VX-3DP-017) — Provisional Template
// Placed at global XY origin (Z = -BASE_FLANGE_H); co-bolted directly to the stationary base flange
// via the exact 2x M4 base holes at 45 deg (+47.0226, +47.0226) and 315 deg (+47.0226, -47.0226).
include <../config/print_dimensions.scad>

module electronics_tray() {
    deck_x0 = BASE_FLANGE_R + TRAY_BRIDGE_LEN;
    difference() {
        union() {
            // Base-flange mounting lug spanning both +X M4 holes at (BASE_HOLE_XY, +-BASE_HOLE_XY)
            translate([BASE_HOLE_XY - 8, -(BASE_HOLE_XY + 8), 0])
                cube([deck_x0 - (BASE_HOLE_XY - 8), 2 * (BASE_HOLE_XY + 8), TRAY_THICKNESS]);
            // Main electronics deck
            translate([deck_x0, -TRAY_WIDTH_Y / 2, 0])
                cube([TRAY_LENGTH_X, TRAY_WIDTH_Y, TRAY_THICKNESS]);
            // Triangular stiffening gussets on both sides of bridge
            for (sy = [-1, 1]) {
                translate([BASE_FLANGE_R, sy * 48 - 2, TRAY_THICKNESS])
                    linear_extrude(height = 4)
                        polygon(points = [[0, 0], [TRAY_BRIDGE_LEN + 10, 0], [TRAY_BRIDGE_LEN + 10, sy * 10]]);
            }
        }
        // Clearance cutout for central base cylinder / shaft
        translate([0, 0, -0.5])
            cylinder(r = BASE_RADIUS - 12, h = TRAY_THICKNESS + 1);
        // 2x EXACT M4 base flange mounting holes (45 deg & 315 deg, global +47.0226, +-47.0226)
        for (sy = [-1, 1]) {
            translate([BASE_HOLE_XY, sy * BASE_HOLE_XY, -0.5])
                cylinder(d = M4_CLEARANCE_D, h = TRAY_THICKNESS + 1);
        }
        // Cable-routing pass-through slot between base and deck
        translate([BASE_FLANGE_R + 6, -14, -0.5])
            cube([10, 28, TRAY_THICKNESS + 1]);
        // 4x M3 mounting holes for Raspberry Pi 5 & ESP32 enclosure ears
        for (dx = [20, TRAY_LENGTH_X - 20], dy = [-TRAY_WIDTH_Y / 2 + 12, TRAY_WIDTH_Y / 2 - 12]) {
            translate([deck_x0 + dx, dy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = TRAY_THICKNESS + 1);
        }
    }
}

electronics_tray();
