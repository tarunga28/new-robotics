// VISION-X Forearm Structural Link (VX-3DP-007) — Provisional Template
// Coaxial elbow pivot bore centered at local Z = 0 (assembly Z = 260mm); wrist mount at local Z = FOREARM_LEN (130mm).
include <../config/print_dimensions.scad>

module forearm() {
    difference() {
        translate([-FOREARM_W / 2, -FOREARM_D / 2, -JOINT_CLEVIS_MARGIN])
            cube([FOREARM_W, FOREARM_D, FOREARM_LEN + JOINT_CLEVIS_MARGIN]);
        // Hollow internal channel (cable routing & optional metal reinforcement)
        translate([-(FOREARM_W - 2 * WALL_STRUCTURAL) / 2, -(FOREARM_D - 2 * WALL_STRUCTURAL) / 2, JOINT_CLEVIS_MARGIN + 2])
            cube([FOREARM_W - 2 * WALL_STRUCTURAL, FOREARM_D - 2 * WALL_STRUCTURAL, FOREARM_LEN - JOINT_CLEVIS_MARGIN - 16]);
        // Two compact Ø8mm cable-routing ports near ends (preserves closed-tube torsional section & 1 connected shell)
        for (pz = [JOINT_CLEVIS_MARGIN + 12, FOREARM_LEN - 24]) {
            translate([-FOREARM_W / 2 - 1, 0, pz])
                rotate([0, 90, 0])
                    cylinder(d = 8.0, h = WALL_STRUCTURAL + 2);
        }
        // Coaxial elbow pivot bore (Y axis at local z = 0)
        translate([0, FOREARM_D / 2 + 1, 0])
            rotate([90, 0, 0])
                cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = FOREARM_D + 2);
        // Gripper mounting holes at wrist end (z = FOREARM_LEN = 130mm)
        for (sx = [-1, 1], sy = [-1, 1]) {
            translate([sx * 9, sy * 9, FOREARM_LEN - 12])
                cylinder(d = M3_INSERT_D, h = 13);
        }
    }
}

forearm();
