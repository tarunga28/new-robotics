// VISION-X Fixed Workspace Camera Mast (VX-3DP-018) — Provisional Template (UNVERIFIED)
// Mechanically connects to the stationary base flange (-X side) — NOT the rotating turret or moving arm.
include <../config/print_dimensions.scad>

module camera_mast() {
    difference() {
        union() {
            // Rigid bridge arm overlapping stationary base flange (-X)
            translate([-(CAM_MAST_BRIDGE_L + CAM_MAST_POST_W), -18, 0])
                cube([CAM_MAST_BRIDGE_L + CAM_MAST_POST_W + 12, 36, BASE_FLANGE_H]);
            // Vertical fixed mast post
            translate([-(CAM_MAST_BRIDGE_L + CAM_MAST_POST_W), -CAM_MAST_POST_W / 2, 0])
                cube([CAM_MAST_POST_W, CAM_MAST_POST_W, CAM_MAST_HEIGHT]);
            // Top forward arm toward workspace
            translate([-(CAM_MAST_BRIDGE_L + CAM_MAST_POST_W), -CAM_MAST_POST_W / 2, CAM_MAST_HEIGHT - CAM_MAST_POST_W])
                cube([CAM_MAST_ARM_LEN + CAM_MAST_POST_W, CAM_MAST_POST_W, CAM_MAST_POST_W]);
        }
        // Two M3 mounting holes on top arm for camera_mount bracket
        for (sy = [-1, 1]) {
            translate([-(CAM_MAST_BRIDGE_L) + CAM_MAST_ARM_LEN - 10, sy * 5, CAM_MAST_HEIGHT - CAM_MAST_POST_W - 0.5])
                cylinder(d = M3_CLEARANCE_D, h = CAM_MAST_POST_W + 1);
        }
    }
}

camera_mast();
