// VISION-X independent compact camera post, short adjustable bracket and foot.
// Purchased metal post/bracket provide stiffness; printed adapters provide interfaces.
include <../config/print_dimensions.scad>
use <camera_mount.scad>

module camera_mast_lower() {
    // Printed foot socket for the selected 20mm square post; foot remains compact.
    difference() {
        translate([-CAM_FRAME_FOOT_X / 2, -CAM_FRAME_FOOT_Y / 2, 0])
            cube([CAM_FRAME_FOOT_X, CAM_FRAME_FOOT_Y, CAM_FRAME_FOOT_H]);
        translate([-CAM_FRAME_POST_W / 2 - TOL_XY, -CAM_FRAME_POST_W / 2 - TOL_XY, CAM_FRAME_FOOT_H - 13])
            cube([CAM_FRAME_POST_W + 2 * TOL_XY, CAM_FRAME_POST_W + 2 * TOL_XY, 14]);
        for (x = [-30, 30], y = [-20, 20])
            translate([x, y, -0.5]) cylinder(d = M4_CLEARANCE_D, h = CAM_FRAME_FOOT_H + 1);
    }
}

module camera_mast_upper() {
    // Printed clamp at the short bracket end; square profile and fastener remain configurable.
    difference() {
        translate([-24, -24, 0]) cube([48, 48, 18]);
        translate([-CAMERA_BRACKET_W / 2 - TOL_XY, -CAMERA_BRACKET_H / 2 - TOL_XY, -0.5])
            cube([CAMERA_BRACKET_W + 2 * TOL_XY, CAMERA_BRACKET_H + 2 * TOL_XY, 11]);
        for (x = [-16, 16])
            translate([x, 0, -0.5]) cylinder(d = M4_CLEARANCE_D, h = 19);
        for (x = [-12, 12])
            translate([x, 0, -0.5]) cylinder(d = M3_CLEARANCE_D, h = 19);
    }
}

module camera_mast() {
    // Compact floor foot, one vertical post, 100mm horizontal member and adjustable head.
    color([0.30, 0.32, 0.35])
        translate([0, CAM_FRAME_POST_OFFSET, (CAM_FRAME_TOP_Z - BASE_FLANGE_H) / 2])
            cube([CAM_FRAME_POST_W, CAM_FRAME_POST_W,
                  CAM_FRAME_TOP_Z + BASE_FLANGE_H], center = true);
    color([0.38, 0.40, 0.43])
        translate([0, CAM_FRAME_POST_OFFSET, -BASE_FLANGE_H]) camera_mast_lower();
    color([0.27, 0.29, 0.32])
        translate([0, CAM_FRAME_POST_OFFSET - CAMERA_BRACKET_LEN / 2, CAM_FRAME_TOP_Z - CAMERA_BRACKET_H / 2])
            cube([CAMERA_BRACKET_W, CAMERA_BRACKET_LEN, CAMERA_BRACKET_H], center = true);
    translate([0, CAM_FRAME_POST_OFFSET - CAMERA_BRACKET_LEN, CAM_FRAME_TOP_Z - 18]) {
        camera_mast_upper();
        // Retain user-adjustable camera pitch and existing configurable camera-board mount pattern.
        translate([0, 0, 10]) rotate([180, CAM_TILT_DEG, 90]) camera_mount();
    }
}

camera_mast();
