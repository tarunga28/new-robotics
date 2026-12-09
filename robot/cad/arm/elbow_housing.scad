// M3 stator and proximal 608ZZ bearing carrier (VX-3DP-006).
// Interface envelope dimensions are configurable reference values, NOT a claim of
// compatibility with a purchased servo, horn, bearing, or shaft.
include <../config/print_dimensions.scad>

module elbow_housing() {
    bearing_outer_d = ELBOW_BEARING_CARRIER_D;
    case_x = max(SERVO_STD_H + 2 * WALL_STRUCTURAL,
                 SERVO_STD_HOLE_Y + SERVO_STD_HOLE_D + TOL_FASTENER + 2 * MIN_WALL);
    case_z = max(SERVO_STD_L + 2 * WALL_STRUCTURAL,
                 SERVO_STD_HOLE_X + SERVO_STD_HOLE_D + TOL_FASTENER + 2 * MIN_WALL);
    carrier_y0 = UPPER_ARM_D / 2 + ELBOW_CARRIER_CLEARANCE;
    // Carrier includes a 3.2 mm inner retaining shoulder behind the bearing.
    carrier_y1 = carrier_y0 + BEARING_W + ELBOW_CARRIER_WALL;
    horn_space_y1 = carrier_y1 + ELBOW_HORN_CAVITY_D / 2;
    servo_y0 = horn_space_y1 + ELBOW_SERVO_FACE_GAP;
    servo_y1 = servo_y0 + SERVO_STD_W + 2 * WALL_STRUCTURAL;

    difference() {
        union() {
            // Bearing carrier stays outside the upper-arm and forearm envelopes.
            translate([0, carrier_y0, 0]) rotate([-90, 0, 0])
                cylinder(d = bearing_outer_d, h = BEARING_W + ELBOW_CARRIER_WALL);
            // Outboard mounting pad aligns its two M3 holes with the upper arm.
            // The 0.5 mm side gap is bridged by fasteners; the plastic solids do not overlap.
            translate([-UPPER_ARM_W / 2, carrier_y0, -ELBOW_STATOR_MOUNT_Z - ELBOW_STATOR_PAD_Z / 2])
                cube([UPPER_ARM_W, BEARING_W + ELBOW_CARRIER_WALL, ELBOW_STATOR_PAD_Z]);
            // Annular transition surrounds the horn volume and joins the stator case.
            translate([-case_x / 2, carrier_y1 - CAD_FUSE_EPSILON, -case_z / 2])
                cube([case_x, servo_y0 - carrier_y1 + CAD_FUSE_EPSILON, case_z]);
            // M3 stator case is fixed to the proximal side of the elbow.
            translate([-case_x / 2, servo_y0, -case_z / 2])
                cube([case_x, servo_y1 - servo_y0, case_z]);
        }

        // Bearing seat, axis parallel to URDF elbow axis (+/-Y).
        translate([0, carrier_y1 + 0.01, 0]) rotate([90, 0, 0])
            cylinder(d = ELBOW_BEARING_SEAT_D, h = BEARING_W + 0.02);
        // Provisional external retaining-ring groove at the bearing opening.
        // The retaining ring specification remains UNKNOWN pending hardware selection.
        translate([0, carrier_y1 + 0.01, 0]) rotate([90, 0, 0])
            cylinder(d = ELBOW_RETENTION_GROOVE_D,
                     h = ELBOW_RETENTION_GROOVE_W + 0.02);
        // Continuous shaft/output passage. A physical shaft and its retention remain UNKNOWN.
        translate([0, servo_y1 + 1, 0]) rotate([90, 0, 0])
            cylinder(d = ELBOW_SHAFT_BORE_D, h = servo_y1 - carrier_y0 + 2);
        // M3 stator/carrier attachment holes, coaxial with upper-arm provisions.
        for (sx = [-1, 1])
            translate([sx * ELBOW_STATOR_MOUNT_X, carrier_y1 + 1,
                       -ELBOW_STATOR_MOUNT_Z])
                rotate([90, 0, 0])
                    cylinder(d = ELBOW_STATOR_FASTENER_D,
                             h = BEARING_W + ELBOW_CARRIER_WALL + 2);
        // Provisional horn envelope between the bearing and servo face.
        translate([0, carrier_y1 - 0.01, 0]) rotate([-90, 0, 0])
            cylinder(d = ELBOW_HORN_CAVITY_D, h = servo_y0 - carrier_y1 + 0.02);

        // Parametric servo pocket; its shaft datum is aligned to the URDF pivot.
        servo_center_z = SERVO_M3_SHAFT_CENTER_Z - SERVO_STD_L / 2;
        translate([-(SERVO_STD_H + TOL_XY) / 2, servo_y0 + WALL_STRUCTURAL,
                   servo_center_z - (SERVO_STD_L + TOL_XY) / 2])
            cube([SERVO_STD_H + TOL_XY, SERVO_STD_W + TOL_XY,
                  SERVO_STD_L + TOL_XY]);

        // Provisional four-hole flange pattern. Physical servo pattern is UNKNOWN.
        for (sx = [-1, 1], sz = [-1, 1])
            translate([sx * SERVO_STD_HOLE_Y / 2, servo_y1 + 1,
                       servo_center_z + sz * SERVO_STD_HOLE_X / 2])
                rotate([90, 0, 0])
                    cylinder(d = SERVO_STD_HOLE_D + TOL_FASTENER,
                             h = 2 * WALL_STRUCTURAL + 2);
    }
}

elbow_housing();
