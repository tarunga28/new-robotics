// VISION-X Connected Electronics Mounting Tray (VX-3DP-017) — Provisional Template
// Placed at global XY origin (Z = -BASE_FLANGE_H); co-bolted directly to the stationary base flange
// via exact 2x M4 base holes (45 & 315 deg) and drilled with exact 8x M3 enclosure mounting holes
// matching all 4 Raspberry Pi 5 ears and all 4 ESP32 ears (0.000mm misalignment).
include <../config/print_dimensions.scad>

module electronics_tray() {
    deck_x0 = BASE_FLANGE_R + TRAY_BRIDGE_LEN;
    rpi_outer_l = RPI5_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    rpi_outer_w = RPI5_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);
    esp_outer_l = ESP32_PCB_L + 2 * (WALL_ENCLOSURE + TOL_XY);
    esp_outer_w = ESP32_PCB_W + 2 * (WALL_ENCLOSURE + TOL_XY);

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
        // 4x EXACT M3 mounting holes for Raspberry Pi 5 enclosure ears
        for (sx = [RPI5_EAR_INSET_X, rpi_outer_l - RPI5_EAR_INSET_X],
             sy = [-RPI5_EAR_OFFSET_Y, rpi_outer_w + RPI5_EAR_OFFSET_Y]) {
            translate([deck_x0 + RPI5_TRAY_X + sx, RPI5_TRAY_Y + sy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = TRAY_THICKNESS + 1);
        }
        // 4x EXACT M3 mounting holes for ESP32 enclosure ears
        for (sx = [ESP32_EAR_INSET_X, esp_outer_l - ESP32_EAR_INSET_X],
             sy = [-ESP32_EAR_OFFSET_Y, esp_outer_w + ESP32_EAR_OFFSET_Y]) {
            translate([deck_x0 + ESP32_TRAY_X + sx, ESP32_TRAY_Y + sy, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = TRAY_THICKNESS + 1);
        }
    }
}

electronics_tray();
