// VISION-X upper-arm link (VX-3DP-005), with a relieved elbow end.
// Joint origins remain at shoulder z=0 and elbow z=UPPER_ARM_LEN (150 mm).
include <../config/print_dimensions.scad>

module upper_arm() {
    difference() {
        // The closed tube stops proximal to the elbow pivot. The open 18 mm
        // stand-off plus the distal pivot boss prevents beam/root overlap over
        // the complete configured +/-90 degree elbow interval.
        translate([-UPPER_ARM_W / 2, -UPPER_ARM_D / 2, -JOINT_CLEVIS_MARGIN])
            cube([UPPER_ARM_W, UPPER_ARM_D,
                  UPPER_ARM_LEN - ELBOW_BEAM_END_SETBACK + JOINT_CLEVIS_MARGIN]);

        // Internal reinforcement/cable channel; preserve solid end regions.
        translate([-(UPPER_ARM_W - 2 * WALL_STRUCTURAL) / 2,
                   -(UPPER_ARM_D - 2 * WALL_STRUCTURAL) / 2,
                   JOINT_CLEVIS_MARGIN + 4])
            cube([UPPER_ARM_W - 2 * WALL_STRUCTURAL,
                  UPPER_ARM_D - 2 * WALL_STRUCTURAL,
                  UPPER_ARM_LEN - ELBOW_BEAM_END_SETBACK
                      - 2 * (JOINT_CLEVIS_MARGIN + 4)]);

        // Cable routing ports near shoulder and proximal elbow end.
        for (pz = [JOINT_CLEVIS_MARGIN + 14,
                   UPPER_ARM_LEN - ELBOW_BEAM_END_SETBACK - 14])
            translate([-UPPER_ARM_W / 2 - 1, 0, pz]) rotate([0, 90, 0])
                cylinder(d = 8.0, h = WALL_STRUCTURAL + 2);

        // Shoulder pivot bore at local z=0. The elbow axis itself remains in
        // free space 18 mm beyond the tube end for a separate bearing carrier.
        translate([0, UPPER_ARM_D / 2 + 1, 0]) rotate([90, 0, 0])
            cylinder(d = ELBOW_SHAFT_BORE_D, h = UPPER_ARM_D + 2);

        // Provisional pair of M3 stator/carrier attachment holes at local
        // z=126 mm; matching holes in the stationary carrier clear the pivot.
        for (sx = [-1, 1])
            translate([sx * ELBOW_STATOR_MOUNT_X, UPPER_ARM_D / 2 + 1,
                       UPPER_ARM_LEN - ELBOW_STATOR_MOUNT_Z])
                rotate([90, 0, 0])
                    cylinder(d = ELBOW_STATOR_FASTENER_D,
                             h = UPPER_ARM_D + 2);
    }
}

upper_arm();
