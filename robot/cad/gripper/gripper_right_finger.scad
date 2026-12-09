// VISION-X Gripper Right Finger — Coupled Mimic (VX-3DP-010) — Provisional Template
// Mechanically coupled to M4 (not a 5th motor); mirrors left finger with pad recess & spine rib.
include <../config/print_dimensions.scad>

module gripper_right_finger() {
    difference() {
        union() {
            translate([-GRIPPER_FINGER_X / 2, -GRIPPER_FINGER_Y / 2, 0])
                cube([GRIPPER_FINGER_X, GRIPPER_FINGER_Y, GRIPPER_FINGER_Z]);
            // Circular pin boss is centered on the URDF link/joint origin.
            translate([0, 0, GRIPPER_FINGER_PIVOT_LOCAL_Z])
                rotate([0, 90, 0])
                    cylinder(d = GRIPPER_PIVOT_BOSS_D, h = GRIPPER_FINGER_X, center = true);
            // Outer stiffening spine rib fused into finger body by CAD_FUSE_EPSILON (0.2mm)
            translate([-2, -GRIPPER_FINGER_Y / 2 - 2.5, 10])
                cube([4, 2.5 + CAD_FUSE_EPSILON, GRIPPER_FINGER_Z - 14]);
        }
        // Pivot bore along X axis
        translate([-GRIPPER_FINGER_X / 2 - 1, 0, GRIPPER_FINGER_PIVOT_LOCAL_Z])
            rotate([0, 90, 0])
                cylinder(d = M3_CLEARANCE_D, h = GRIPPER_FINGER_X + 2);
        // Inner face recess for replaceable TPU/silicone grip pad
        translate([-GRIPPER_FINGER_X / 2 + 1.5, GRIPPER_FINGER_Y / 2 - GRIPPER_PAD_RECESS, GRIPPER_FINGER_Z - 26])
            cube([GRIPPER_FINGER_X - 3.0, GRIPPER_PAD_RECESS + 0.1, 24]);
    }
}

gripper_right_finger();
