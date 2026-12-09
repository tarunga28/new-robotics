// VISION-X single ventilated base-mounted electronics enclosure.
// Raspberry Pi 5 mounting coordinates use its published PCB and hole spacing.
// ESP32 edge guides are adjustable because DevKit variants have different outlines.
include <../config/print_dimensions.scad>

module electronics_enclosure_base() {
    difference() {
        union() {
            cube([ELECTRONICS_ENCLOSURE_L, ELECTRONICS_ENCLOSURE_W, ELECTRONICS_ENCLOSURE_H]);
            // Two compact mounting ears align with the existing rear diagonal M4 base holes.
            for (x = ENCLOSURE_MOUNT_X)
                difference() {
                    hull() {
                        translate([x - 11, ELECTRONICS_ENCLOSURE_W - 2, 0]) cube([22, 4, 6]);
                        translate([x - 11, ENCLOSURE_MOUNT_Y - 2, 0]) cube([22, 4, 6]);
                    }
                    // Keep the ears outside the rotating base shell. The rear M4 holes
                    // remain at their existing bolt-circle centers and are cut below.
                    translate([ELECTRONICS_ENCLOSURE_L / 2, -ELECTRONICS_ENCLOSURE_Y, -0.5])
                        cylinder(r = BASE_RADIUS + 0.25, h = 7);
                }
        }
        // Single open-top cavity.
        translate([WALL_ENCLOSURE, WALL_ENCLOSURE, WALL_ENCLOSURE])
            cube([ENCLOSURE_INNER_L, ENCLOSURE_INNER_W, ELECTRONICS_ENCLOSURE_H]);

        // Rear service access for Pi USB/Ethernet and USB-C power; dimensions remain configurable.
        translate([-0.5, WALL_ENCLOSURE + 5, WALL_ENCLOSURE + 7])
            cube([WALL_ENCLOSURE + 1, ENCLOSURE_SERVICE_W, ENCLOSURE_SERVICE_H]);
        // Opposite end access for ESP32 USB. Board variant and plug clearance need physical check.
        translate([ELECTRONICS_ENCLOSURE_L - WALL_ENCLOSURE - 0.5,
                   (ELECTRONICS_ENCLOSURE_W - ESP32_SERVICE_W) / 2,
                   WALL_ENCLOSURE + 6])
            cube([WALL_ENCLOSURE + 1, ESP32_SERVICE_W, ESP32_SERVICE_H]);

        // Ventilation slots in the long enclosure walls.
        for (x = [18 : ENCLOSURE_VENT_SLOT_PITCH : ELECTRONICS_ENCLOSURE_L - 18])
            for (side_y = [-0.5, ELECTRONICS_ENCLOSURE_W - WALL_ENCLOSURE + 0.5])
                translate([x, side_y, 14])
                    cube([ENCLOSURE_VENT_SLOT_W, WALL_ENCLOSURE + 1, 16]);
        // Cable pass-through and two strain-relief tie slots on the front wall.
        translate([ELECTRONICS_ENCLOSURE_L / 2 - ENCLOSURE_CABLE_SLOT_W / 2,
                   ELECTRONICS_ENCLOSURE_W - WALL_ENCLOSURE - 0.5, 10])
            cube([ENCLOSURE_CABLE_SLOT_W, WALL_ENCLOSURE + 1, ENCLOSURE_CABLE_SLOT_H]);
        for (x = [ELECTRONICS_ENCLOSURE_L / 2 - 14, ELECTRONICS_ENCLOSURE_L / 2 + 11])
            translate([x, ELECTRONICS_ENCLOSURE_W - WALL_ENCLOSURE - 0.5, 9])
                cube([3, WALL_ENCLOSURE + 1, 12]);

        // Existing rear base bolt pair: X=+/-47.02mm, Y=-47.02mm in robot coordinates.
        for (x = ENCLOSURE_MOUNT_X)
            translate([x, ENCLOSURE_MOUNT_Y, -0.5]) cylinder(d = M4_CLEARANCE_D, h = 7);
        // One removable lid retained with four M3 fasteners.
        for (x = [LID_SCREW_INSET, ELECTRONICS_ENCLOSURE_L - LID_SCREW_INSET],
             y = [LID_SCREW_INSET, ELECTRONICS_ENCLOSURE_W - LID_SCREW_INSET])
            translate([x, y, ELECTRONICS_ENCLOSURE_H - 8])
                cylinder(d = M3_INSERT_D, h = 9);
        // Pi 5 58x49mm mounting-hole pattern, board location configured from the known PCB outline.
        for (x = [RPI5_BOARD_X + (RPI5_PCB_L - RPI5_HOLE_X) / 2,
                  RPI5_BOARD_X + (RPI5_PCB_L + RPI5_HOLE_X) / 2],
             y = [RPI5_BOARD_Y + (RPI5_PCB_W - RPI5_HOLE_Y) / 2,
                  RPI5_BOARD_Y + (RPI5_PCB_W + RPI5_HOLE_Y) / 2])
            translate([x, y, WALL_ENCLOSURE - 0.5])
                cylinder(d = RPI5_HOLE_D, h = RPI5_STANDOFF_H + 1);
    }
    // Four raised M3 insert bosses are fused to the enclosure rim after the cavity cut.
    for (x = [LID_SCREW_INSET, ELECTRONICS_ENCLOSURE_L - LID_SCREW_INSET],
         y = [LID_SCREW_INSET, ELECTRONICS_ENCLOSURE_W - LID_SCREW_INSET])
        translate([x, y, ELECTRONICS_ENCLOSURE_H - 8])
            difference() {
                cylinder(d = LID_BOSS_D, h = 8);
                translate([0, 0, -0.1]) cylinder(d = M3_INSERT_D, h = 8.2);
            }
    // Pi mounting posts and ESP32 adjustable edge-guide rails fuse into the floor.
    for (x = [RPI5_BOARD_X + (RPI5_PCB_L - RPI5_HOLE_X) / 2,
              RPI5_BOARD_X + (RPI5_PCB_L + RPI5_HOLE_X) / 2],
         y = [RPI5_BOARD_Y + (RPI5_PCB_W - RPI5_HOLE_Y) / 2,
              RPI5_BOARD_Y + (RPI5_PCB_W + RPI5_HOLE_Y) / 2])
        translate([x, y, WALL_ENCLOSURE - CAD_FUSE_EPSILON])
            difference() {
                cylinder(d = 7, h = RPI5_STANDOFF_H + CAD_FUSE_EPSILON);
                translate([0, 0, -0.1]) cylinder(d = RPI5_HOLE_D, h = RPI5_STANDOFF_H + 1);
            }
    for (y = [ESP32_BOARD_Y - ESP32_RAIL_CLEARANCE,
              ESP32_BOARD_Y + ESP32_PCB_W + ESP32_RAIL_CLEARANCE - 3])
        translate([ESP32_BOARD_X, y, WALL_ENCLOSURE - CAD_FUSE_EPSILON])
            cube([ESP32_PCB_L, 3, ESP32_STANDOFF_H + CAD_FUSE_EPSILON]);
}

module electronics_enclosure_lid() {
    difference() {
        cube([ELECTRONICS_ENCLOSURE_L, ELECTRONICS_ENCLOSURE_W, CASE_LID_THICKNESS]);
        for (x = [LID_SCREW_INSET, ELECTRONICS_ENCLOSURE_L - LID_SCREW_INSET],
             y = [LID_SCREW_INSET, ELECTRONICS_ENCLOSURE_W - LID_SCREW_INSET])
            translate([x, y, -0.5]) cylinder(d = M3_CLEARANCE_D, h = CASE_LID_THICKNESS + 1);
        // Vent slots remain over board regions, with end margins around the lid screws.
        for (x = [18 : ENCLOSURE_VENT_SLOT_PITCH : ELECTRONICS_ENCLOSURE_L - 18])
            translate([x, 12, -0.5]) cube([ENCLOSURE_VENT_SLOT_W, ELECTRONICS_ENCLOSURE_W - 24, CASE_LID_THICKNESS + 1]);
    }
}

// Legacy production export identifier retained for the consolidated enclosure base.
module electronics_tray() { electronics_enclosure_base(); }
electronics_enclosure_base();
