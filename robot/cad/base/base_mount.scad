// VISION-X Base Mounting Plate (VX-3DP-002) — Provisional Parametric Template
include <../config/print_dimensions.scad>

module base_mount(bolt_circle_radius = BASE_BOLT_CIRCLE_R) {
    difference() {
        cylinder(r = BASE_FLANGE_R, h = BASE_FLANGE_H);
        // Center shaft clearance hole
        translate([0, 0, -0.5])
            cylinder(d = SHAFT_D + TOL_SHAFT_SLIDE, h = BASE_FLANGE_H + 1.0);
        // 4x M4 flange mounting holes aligned with base_housing (45, 135, 225, 315 deg)
        for (a = [0 : 90 : 270]) {
            rotate([0, 0, a + 45])
                translate([bolt_circle_radius, 0, -0.5])
                    cylinder(d = M4_CLEARANCE_D, h = BASE_FLANGE_H + 1.0);
        }
    }
}

base_mount();
