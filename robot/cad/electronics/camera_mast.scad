// VISION-X Split Fixed Workspace Camera Mast (VX-3DP-018) — Provisional Template (UNVERIFIED)
// Placed at global XY origin (Z = -BASE_FLANGE_H); co-bolted directly to the stationary base flange
// via the exact 2x M4 base holes at 135 deg (-47.0226, +47.0226) and 225 deg (-47.0226, -47.0226).
// Real overlapping male/female joint (CAM_MAST_OVERLAP = 24mm) with matching M3 bolts & brass inserts.
include <../config/print_dimensions.scad>

module camera_mast_lower() {
    post_x = -(BASE_FLANGE_R + CAM_MAST_BRIDGE_L + CAM_MAST_POST_W);
    difference() {
        union() {
            // Base-flange mounting lug spanning both -X M4 holes at (-BASE_HOLE_XY, +-BASE_HOLE_XY)
            translate([post_x, -(BASE_HOLE_XY + 8), 0])
                cube([(-BASE_HOLE_XY + 8) - post_x, 2 * (BASE_HOLE_XY + 8), BASE_FLANGE_H]);
            // Lower vertical post section (height = CAM_MAST_SEGMENT_H = 160mm)
            translate([post_x, -CAM_MAST_POST_W / 2, 0])
                cube([CAM_MAST_POST_W, CAM_MAST_POST_W, CAM_MAST_SEGMENT_H]);
            // Overlapping male alignment tenon (10x10mm, height = CAM_MAST_OVERLAP = 24mm -> total 184mm)
            translate([post_x + (CAM_MAST_POST_W - CAM_MAST_TENON_W) / 2, -CAM_MAST_TENON_W / 2, CAM_MAST_SEGMENT_H])
                cube([CAM_MAST_TENON_W, CAM_MAST_TENON_W, CAM_MAST_OVERLAP]);
            // Triangular vibration-damping base gusset
            translate([post_x + CAM_MAST_POST_W, -3, BASE_FLANGE_H])
                rotate([90, 0, 0])
                    linear_extrude(height = 6, center = true)
                        polygon(points = [[0, 0], [22, 0], [0, 42]]);
        }
        // Clearance cutout for central base cylinder
        translate([0, 0, -0.5])
            cylinder(r = BASE_RADIUS - 12, h = BASE_FLANGE_H + 1);
        // 2x EXACT M4 base flange mounting holes (135 deg & 225 deg, global -47.0226, +-47.0226)
        for (sy = [-1, 1]) {
            translate([-BASE_HOLE_XY, sy * BASE_HOLE_XY, -0.5])
                cylinder(d = M4_CLEARANCE_D, h = BASE_FLANGE_H + 1);
        }
        // 2x M3 brass heat-set insert bores through male tenon (z = 167mm, 177mm)
        for (dz = [CAM_MAST_SEGMENT_H + 7, CAM_MAST_SEGMENT_H + 17]) {
            translate([post_x + CAM_MAST_POST_W / 2, CAM_MAST_POST_W, dz])
                rotate([90, 0, 0])
                    cylinder(d = M3_INSERT_D, h = CAM_MAST_POST_W * 2);
        }
    }
}

module camera_mast_upper() {
    post_x = -(BASE_FLANGE_R + CAM_MAST_BRIDGE_L + CAM_MAST_POST_W);
    upper_h = CAM_MAST_HEIGHT - CAM_MAST_SEGMENT_H;
    socket_w = CAM_MAST_TENON_W + 2 * TOL_XY;
    difference() {
        union() {
            // Upper vertical post section (height = 160mm)
            translate([post_x, -CAM_MAST_POST_W / 2, 0])
                cube([CAM_MAST_POST_W, CAM_MAST_POST_W, upper_h]);
            // Top forward arm toward workspace
            translate([post_x, -CAM_MAST_POST_W / 2, upper_h - CAM_MAST_POST_W])
                cube([CAM_MAST_ARM_LEN + CAM_MAST_POST_W, CAM_MAST_POST_W, CAM_MAST_POST_W]);
        }
        // Matching female alignment socket (10.5x10.5mm, depth = CAM_MAST_OVERLAP + 0.5)
        translate([post_x + (CAM_MAST_POST_W - socket_w) / 2, -socket_w / 2, -0.5])
            cube([socket_w, socket_w, CAM_MAST_OVERLAP + 0.5]);
        // 2x Matching M3 clearance bolt holes (local z = 7mm, 17mm -> global 167mm, 177mm)
        for (dz = [7, 17]) {
            translate([post_x + CAM_MAST_POST_W / 2, CAM_MAST_POST_W, dz])
                rotate([90, 0, 0])
                    cylinder(d = M3_CLEARANCE_D, h = CAM_MAST_POST_W * 2);
        }
        // Two M3 mounting holes on top arm for camera_mount bracket
        for (sy = [-1, 1]) {
            translate([post_x + CAM_MAST_POST_W + CAM_MAST_ARM_LEN - 10, sy * 5, upper_h - CAM_MAST_POST_W - 0.5])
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
