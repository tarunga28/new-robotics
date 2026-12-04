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
        // 4x camera PCB mounting holes
        for (sx = [-1, 1], sz = [-1, 1]) {
            translate([sx * CAM_HOLE_SPACING / 2, -WALL_STRUCTURAL, CAM_MOUNT_H / 2 + 6 + sz * CAM_HOLE_SPACING / 2])
                rotate([-90, 0, 0])
                    cylinder(d = CAM_HOLE_D + TOL_FASTENER, h = 2 * WALL_STRUCTURAL);
        }
        // 2x base flange M3 mounting holes
        for (sx = [-1, 1]) {
            translate([sx * 12, 6, -0.5])
                cylinder(d = M3_CLEARANCE_D, h = WALL_STRUCTURAL + 3);
        }
    }
}

camera_mount();
