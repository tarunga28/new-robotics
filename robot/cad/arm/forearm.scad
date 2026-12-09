// VISION-X forearm link (VX-3DP-007), with a coaxial parametric elbow root.
// Servo horn, bearing, shaft and fastener compatibility remain unverified.
include <../config/print_dimensions.scad>

module forearm() {
    difference() {
        union() {
            // Main moving link starts 20 mm distal to the elbow pivot, leaving
            // room for the root boss through the full +/-90 degree URDF range.
            translate([-FOREARM_W / 2, -FOREARM_D / 2, ELBOW_FOREARM_ROOT_Z])
                cube([FOREARM_W, FOREARM_D, FOREARM_LEN - ELBOW_FOREARM_ROOT_Z]);
            // Neck ties the pivot boss into the distal beam with a radiused-load
            // path envelope; the nominal overlap ensures one printable solid.
            translate([-10, -10, 10])
                cube([20, 20, ELBOW_FOREARM_ROOT_Z - 10 + CAD_FUSE_EPSILON]);
            // Compact coaxial pivot boss at the unchanged URDF joint origin.
            rotate([-90, 0, 0])
                cylinder(d = ELBOW_PIVOT_BOSS_D, h = ELBOW_PIVOT_BOSS_W, center = true);
            // Outboard horn/drive interface face; shaft/horn dimensions remain configurable.
            translate([0, FOREARM_D / 2 - 5.2, 0])
                rotate([-90, 0, 0])
                    cylinder(d = ELBOW_PIVOT_BOSS_D, h = 7.7);
        }

        // Hollow body channel, limited to the long link and leaving solid ends.
        translate([-(FOREARM_W - 2 * WALL_STRUCTURAL) / 2,
                   -(FOREARM_D - 2 * WALL_STRUCTURAL) / 2,
                   ELBOW_FOREARM_ROOT_Z + JOINT_CLEVIS_MARGIN + 2])
            cube([FOREARM_W - 2 * WALL_STRUCTURAL, FOREARM_D - 2 * WALL_STRUCTURAL,
                  FOREARM_LEN - JOINT_CLEVIS_MARGIN - 16]);

        // Shaft bore at the unchanged elbow-axis origin, through the root boss.
        translate([0, ELBOW_PIVOT_BOSS_W + 1, 0]) rotate([90, 0, 0])
            cylinder(d = ELBOW_SHAFT_BORE_D, h = 2 * ELBOW_PIVOT_BOSS_W + 2);

        // Three provisional horn attachment holes on the output face (PCD configurable).
        for (a = [0 : 120 : 359])
            translate([ELBOW_HORN_BOLT_PCD / 2 * cos(a), FOREARM_D / 2 + 2.5,
                       ELBOW_HORN_BOLT_PCD / 2 * sin(a)])
                rotate([90, 0, 0])
                    cylinder(d = ELBOW_HORN_BOLT_D + TOL_FASTENER,
                             h = 9.0);

        // Two cable-routing ports near ends of the structural tube.
        for (pz = [ELBOW_FOREARM_ROOT_Z + 12, FOREARM_LEN - 24])
            translate([-FOREARM_W / 2 - 1, 0, pz]) rotate([0, 90, 0])
                cylinder(d = 8.0, h = WALL_STRUCTURAL + 2);

        // Gripper mount inserts remain at the unchanged wrist datum z=FOREARM_LEN.
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx * 9, sy * 9, FOREARM_LEN - 12])
                cylinder(d = M3_INSERT_D, h = 13);
    }
}

forearm();
