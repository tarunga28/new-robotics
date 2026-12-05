// VISION-X Full 4-Actuator Kinematic Assembly (Provisional Preview)
// Mirrors robot/urdf/vision_x.urdf joint origins and rotation axes.

include <../config/print_dimensions.scad>
use <../base/base_mount.scad>
use <../base/base_housing.scad>
use <../base/base_servo_holder.scad>
use <../arm/shoulder_housing.scad>
use <../arm/upper_arm.scad>
use <../arm/elbow_housing.scad>
use <../arm/forearm.scad>
use <../gripper/gripper_body.scad>
use <../gripper/gripper_left_finger.scad>
use <../gripper/gripper_right_finger.scad>
use <../electronics/camera_mount.scad>
use <../electronics/raspberry_pi_case.scad>
use <../electronics/esp32_case.scad>
use <../accessories/cable_holder.scad>
use <../accessories/protective_cover.scad>
use <../accessories/spacer.scad>

// OpenSCAD default camera framing so the entire ~440mm robot fits cleanly in view
$vpt = [0, 0, 190];
$vpr = [65, 0, 35];
$vpd = 780;

// Configurable preview joint angles (degrees)
base_angle_deg     = 0;
shoulder_angle_deg = 0;
elbow_angle_deg    = 0;
gripper_angle_deg  = 15;

module vision_x_assembly() {
    // Base (base_link) — pass shared BASE_BOLT_CIRCLE_R explicitly
    color([0.12, 0.15, 0.20]) base_housing(BASE_BOLT_CIRCLE_R);
    translate([0, 0, -BASE_FLANGE_H]) color([0.15, 0.18, 0.24]) base_mount(BASE_BOLT_CIRCLE_R);
    translate([0, 0, WALL_STRUCTURAL]) color([0.20, 0.24, 0.30]) base_servo_holder();

    // M1: Base rotation (base_joint, Z axis at z = BASE_HEIGHT = 50mm)
    translate([0, 0, BASE_HEIGHT])
        rotate([0, 0, base_angle_deg]) {
            color([0.22, 0.74, 0.97]) shoulder_housing();
            translate([0, 0, TURRET_HEIGHT - 12]) color([0.18, 0.22, 0.28]) protective_cover();

            // M2: Shoulder pitch (shoulder_joint, Y axis at z = TURRET_HEIGHT = 60mm)
            translate([0, 0, TURRET_HEIGHT])
                rotate([0, shoulder_angle_deg, 0]) {
                    color([0.25, 0.30, 0.38]) upper_arm();
                    translate([UPPER_ARM_W / 2, -7, UPPER_ARM_LEN / 2])
                        color([0.30, 0.35, 0.42]) cable_holder();
                    translate([0, UPPER_ARM_D / 2 + 2, 10])
                        rotate([-90, 0, 0]) color([0.55, 0.60, 0.66]) spacer();

                    // M3: Elbow pitch (elbow_joint, Y axis at z = UPPER_ARM_LEN = 150mm)
                    translate([0, 0, UPPER_ARM_LEN])
                        rotate([0, elbow_angle_deg, 0]) {
                            translate([0, 0, -(SERVO_STD_FLANGE / 2)])
                                color([0.18, 0.24, 0.32]) elbow_housing();
                            color([0.25, 0.30, 0.38]) forearm();

                            // Fixed wrist mount (gripper_mount_joint at z = FOREARM_LEN = 130mm)
                            translate([0, 0, FOREARM_LEN]) {
                                color([0.12, 0.15, 0.20]) gripper_body();

                                // M4: Gripper left finger (+X rotation)
                                translate([0, GRIPPER_FINGER_Y_OFFSET, GRIPPER_BASE_Z])
                                    rotate([gripper_angle_deg, 0, 0])
                                        color([0.65, 0.70, 0.76]) gripper_left_finger();

                                // Coupled mimic right finger (-X rotation, NOT a 5th motor)
                                translate([0, -GRIPPER_FINGER_Y_OFFSET, GRIPPER_BASE_Z])
                                    rotate([-gripper_angle_deg, 0, 0])
                                        color([0.65, 0.70, 0.76]) gripper_right_finger();
                            }
                        }
                }
        }

    // Electronics enclosures & camera mount positioned beside base for full-system preview
    translate([BASE_FLANGE_R + 25, -30, -BASE_FLANGE_H])
        color([0.16, 0.38, 0.26]) raspberry_pi_case();
    translate([BASE_FLANGE_R + 25, 45, -BASE_FLANGE_H])
        color([0.16, 0.26, 0.44]) esp32_case();
    translate([-(BASE_FLANGE_R + 30), 0, -BASE_FLANGE_H])
        color([0.36, 0.28, 0.18]) camera_mount();
}

vision_x_assembly();
