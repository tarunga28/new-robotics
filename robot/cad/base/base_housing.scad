// VISION-X Base Housing (VX-3DP-001) — Provisional Parametric Template
include <../config/print_dimensions.scad>

module base_housing(bolt_circle_radius = BASE_BOLT_CIRCLE_R) {
    difference() {
        union() {
            cylinder(r = BASE_RADIUS, h = BASE_HEIGHT);
            cylinder(r = BASE_FLANGE_R, h = BASE_FLANGE_H);
        }
        // Hollow interior cavity for M1 servo & wiring
        translate([0, 0, WALL_STRUCTURAL])
            cylinder(r = BASE_RADIUS - WALL_STRUCTURAL, h = BASE_HEIGHT - WALL_STRUCTURAL + 0.1);
        // Top bearing seat for rotating turret shaft (608ZZ provisional)
        translate([0, 0, BASE_HEIGHT - BEARING_W])
            cylinder(d = BEARING_OD + TOL_BEARING_SEAT, h = BEARING_W + 0.5);
        // 4x M4 base mounting holes on flange (45, 135, 225, 315 deg)
        for (a = [0 : 90 : 270]) {
            rotate([0, 0, a + 45])
                translate([bolt_circle_radius, 0, -0.5])
                    cylinder(d = M4_CLEARANCE_D, h = BASE_FLANGE_H + 1.0);
        }
        // Rear cable pass-through slot
        translate([-10, -BASE_RADIUS - 2, WALL_STRUCTURAL + 2])
            cube([20, WALL_STRUCTURAL + 6, 12]);
    }
}

base_housing();
