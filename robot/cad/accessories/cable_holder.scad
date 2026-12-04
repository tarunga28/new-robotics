// VISION-X Cable Holder Clip (VX-3DP-014) — Provisional Template
include <../config/print_dimensions.scad>

module cable_holder() {
    difference() {
        cube([20, 14, 10]);
        // Cable channel
        translate([5, 3, -0.5])
            cube([10, 8, 11]);
        // Mounting screw hole
        translate([10, 7, -0.5])
            cylinder(d = M3_CLEARANCE_D, h = 11);
    }
}

cable_holder();
