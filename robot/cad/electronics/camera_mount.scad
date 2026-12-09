// VISION-X Camera Mounting Bracket (VX-3DP-013) — Provisional Template
include <../config/print_dimensions.scad>

module camera_mount() {
    difference() {
        union() {
            // Base mounting flange
            translate([-CAM_MOUNT_W / 2, -12, 0])
                cube([CAM_MOUNT_W, 24, WALL_STRUCTURAL + 2]);
            // Vertical camera plate
            translate([-CAM_MOUNT_W / 2, -WALL_STRUCTURAL / 2, 0])
                cube([CAM_MOUNT_W, WALL_STRUCTURAL, CAM_MOUNT_H + 8]);
        }
        // Four arcuate PCB slots allow +/-15 degree tilt while the board turns
        // around its optical-center datum. Actual board pattern is configurable.
        for (sx = [-1, 1], sz = [-1, 1]) {
            x = sx * CAM_HOLE_SPACING / 2;
            z = CAM_MOUNT_H / 2 + 6 + sz * CAM_HOLE_SPACING / 2;
            hull() {
                for (angle = [-CAMERA_ADJUST_HALF_DEG, CAMERA_ADJUST_HALF_DEG]) {
                    x_rot = x * cos(angle) - (z - (CAM_MOUNT_H / 2 + 6)) * sin(angle);
                    z_rot = (CAM_MOUNT_H / 2 + 6)
                        + x * sin(angle) + (z - (CAM_MOUNT_H / 2 + 6)) * cos(angle);
                    translate([x_rot, -WALL_STRUCTURAL, z_rot])
                        rotate([-90, 0, 0])
                            cylinder(d = CAM_HOLE_D + TOL_FASTENER, h = 2 * WALL_STRUCTURAL);
                }
            }
        }
        // 2x base flange M3 mounting holes
        for (sx = [-1, 1]) {
            translate([sx * 12, 6, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = WALL_STRUCTURAL + 3);
        }
        // Cable tie slots at the base retain the camera lead and limit flex at the PCB.
        for (sx = [-1, 1])
            translate([sx * 16 - 1.5, -9, -0.5]) cube([3, 6, WALL_STRUCTURAL + 3]);
    }
}

camera_mount();
