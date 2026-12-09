// VISION-X Gripper Body for M4 (VX-3DP-008) — Provisional Template
include <../config/print_dimensions.scad>

module gripper_body() {
    difference() {
        union() {
            translate([-GRIPPER_BASE_X / 2, -GRIPPER_BASE_Y / 2, 0])
                cube([GRIPPER_BASE_X, GRIPPER_BASE_Y, GRIPPER_BASE_Z]);
            // Paired external ears support the cross-pins outside the two axially
            // stacked fingers. The ears are fused to the body and retain a 2.5mm
            // minimum outer-side ligament with the configured 15mm boss.
            for (sy = [-1, 1], sx = [-1, 1]) {
                finger_x = sy > 0 ? GRIPPER_FINGER_STACK_OFFSET_X : -GRIPPER_FINGER_STACK_OFFSET_X;
                ear_x = finger_x + sx * (GRIPPER_FINGER_X / 2 + GRIPPER_PIVOT_EAR_GAP + GRIPPER_PIVOT_EAR_THICKNESS / 2);
                translate([ear_x, sy * GRIPPER_FINGER_Y_OFFSET, GRIPPER_PIVOT_Z])
                    rotate([0, 90, 0])
                        cylinder(d = GRIPPER_PIVOT_EAR_D, h = GRIPPER_PIVOT_EAR_THICKNESS, center = true);
            }
        }
        // M4 gripper servo pocket
        translate([-(SERVO_GRP_L + TOL_XY) / 2, -(SERVO_GRP_W + TOL_XY) / 2, WALL_ENCLOSURE])
            cube([SERVO_GRP_L + TOL_XY, SERVO_GRP_W + TOL_XY, GRIPPER_BASE_Z]);
        // Circular swept reliefs align the CAD bores with the preserved URDF
        // pivot origins at Z=30mm. The radial cut leaves 2.8mm at the side wall.
        for (sy = [-1, 1]) {
            finger_x = sy > 0 ? GRIPPER_FINGER_STACK_OFFSET_X : -GRIPPER_FINGER_STACK_OFFSET_X;
            translate([finger_x, sy * GRIPPER_FINGER_Y_OFFSET, GRIPPER_PIVOT_Z])
                rotate([0, 90, 0])
                    cylinder(d = GRIPPER_PIVOT_RELIEF_D, h = GRIPPER_FINGER_X + 2 * GRIPPER_PIVOT_EAR_GAP, center = true);
            translate([-GRIPPER_BASE_X / 2 - 1, sy * GRIPPER_FINGER_Y_OFFSET, GRIPPER_PIVOT_Z])
                rotate([0, 90, 0])
                    cylinder(d = M3_CLEARANCE_D, h = GRIPPER_BASE_X + 2);
        }
    }
}

gripper_body();
