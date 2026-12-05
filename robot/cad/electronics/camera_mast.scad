// VISION-X Split Fixed Workspace Camera Mast (VX-3DP-018) — Provisional Template (UNVERIFIED)
// Mechanically bolts to the stationary base flange (-X side) — NEVER the rotating turret.
// Split into two printable sections (camera_mast_lower + camera_mast_upper, each CAM_MAST_SEGMENT_H = 160mm)
// joined with an overlapping socket + 2x M3 bolts/heat-set inserts, plus triangular base gussets.
include <../config/print_dimensions.scad>

module camera_mast_lower() {
    difference() {
        union() {
            // Bolted bridge overlapping stationary base flange (-X)
            translate([-(CAM_MAST_BRIDGE_L + CAM_MAST_POST_W), -18, 0])
                cube([CAM_MAST_BRIDGE_L + CAM_MAST_POST_W + 14, 36, BASE_FLANGE_H]);
            // Lower vertical post section (height = CAM_MAST_SEGMENT_H = 160mm)
            translate([-(CAM_MAST_BRIDGE_L + CAM_MAST_POST_W), -CAM_MAST_POST_W / 2, 0])
                cube([CAM_MAST_POST_W, CAM_MAST_POST_W, CAM_MAST_SEGMENT_H]);
            // Triangular vibration-damping base gusset
            translate([-(CAM_MAST_BRIDGE_L), -3, BASE_FLANGE_H])
                rotate([90, 0, 0])
                    linear_extrude(height = 6, center = true)
                        polygon(points = [[0, 0], [22, 0], [0, 40]]);
        }
        // 2x M4 bolted attachment holes at stationary base flange
        for (sy = [-1, 1]) {
            translate([7, sy * 11, -0.5])
                cylinder(d = M4_CLEARANCE_D, h = BASE_FLANGE_H + 1);
        }
        // Top splice M3 cross-bolt holes (for joining camera_mast_upper)
        for (dz = [CAM_MAST_SEGMENT_H - 16, CAM_MAST_SEGMENT_H - 6]) {
            translate([-(CAM_MAST_BRIDGE_L + CAM_MAST_POST_W / 2), CAM_MAST_POST_W, dz])
                rotate([90, 0, 0])
                    cylinder(d = M3_INSERT_D, h = CAM_MAST_POST_W * 2);
        }
    }
}

module camera_mast_upper() {
    upper_h = CAM_MAST_HEIGHT - CAM_MAST_SEGMENT_H;
    difference() {
        union() {
            // Upper vertical post section + 20mm splice collar
            translate([-(CAM_MAST_BRIDGE_L + CAM_MAST_POST_W), -CAM_MAST_POST_W / 2, 0])
                cube([CAM_MAST_POST_W, CAM_MAST_POST_W, upper_h]);
            // Top forward arm toward workspace
            translate([-(CAM_MAST_BRIDGE_L + CAM_MAST_POST_W), -CAM_MAST_POST_W / 2, upper_h - CAM_MAST_POST_W])
                cube([CAM_MAST_ARM_LEN + CAM_MAST_POST_W, CAM_MAST_POST_W, CAM_MAST_POST_W]);
        }
        // Two M3 mounting holes on top arm for camera_mount bracket
        for (sy = [-1, 1]) {
            translate([-(CAM_MAST_BRIDGE_L) + CAM_MAST_ARM_LEN - 10, sy * 5, upper_h - CAM_MAST_POST_W - 0.5])
                cylinder(d = M3_CLEARANCE_D, h = CAM_MAST_POST_W + 1);
        }
    }
}

module camera_mast() {
    camera_mast_lower();
    translate([0, 0, CAM_MAST_SEGMENT_H])
        camera_mast_upper();
}

camera_mast();
