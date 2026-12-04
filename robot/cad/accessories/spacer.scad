// VISION-X Alignment Spacer (VX-3DP-016) — Provisional Template
include <../config/print_dimensions.scad>

module spacer(height = 6.0, outer_d = 14.0) {
    difference() {
        cylinder(d = outer_d, h = height);
        translate([0, 0, -0.5])
            cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = height + 1.0);
    }
}

spacer();
