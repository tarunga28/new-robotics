// VISION-X Single Complete 4-Actuator Mechanical Assembly (Provisional Preview)
// Mirrors robot/urdf/vision_x.urdf joint origins and rotation axes with coaxial shoulder (Z=110mm)
// and elbow (Z=260mm) pivots, connected electronics tray, and fixed workspace camera mast.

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
use <../electronics/electronics_tray.scad>
use <../electronics/camera_mast.scad>
use <../electronics/camera_mount.scad>
use <../electronics/raspberry_pi_case.scad>
use <../electronics/esp32_case.scad>
use <../accessories/cable_holder.scad>
use <../accessories/protective_cover.scad>
use <../accessories/spacer.scad>

// --- Visualization Toggles (all true by default) ---
SHOW_BASE               = true;
SHOW_ARM                = true;
SHOW_GRIPPER            = true;
SHOW_CAMERA             = true;
SHOW_ELECTRONICS        = true;
SHOW_LIDS               = true;
SHOW_ACCESSORIES        = true;
SHOW_REFERENCE_HARDWARE = true;
EXPLODED_VIEW           = false;

// --- View Presets: "isometric" (default), "front", "side", "top" ---
VIEW_PRESET = "isometric";
$vpt = [60, 0, 170];
$vpr = (VIEW_PRESET == "front") ? [90, 0, 0] :
       (VIEW_PRESET == "side")  ? [90, 0, 90] :
       (VIEW_PRESET == "top")   ? [0, 0, 0] :
                                  [65, 0, 35];
$vpd = 920;

// --- Preview-Only Articulated Display Pose (degrees) ---
// NOTE: Visual demonstration pose ONLY; separate from URDF zero-pose, servo calibration,
// and physical motor commands. All angles lie well within canonical URDF joint limits.
base_angle_deg     = 0;
shoulder_angle_deg = 30;
elbow_angle_deg    = 45;
gripper_angle_deg  = 15;

// Optional exploded offset (0 when EXPLODED_VIEW == false)
exp_z = EXPLODED_VIEW ? 35 : 0;

// --- Non-printable Visual Reference Placeholders (never exported as STLs) ---
module ref_raspberry_pi_board() {
    color([0.10, 0.55, 0.22, 0.65])
        cube([RPI5_PCB_L, RPI5_PCB_W, 1.6]);
}

module ref_esp32_board() {
    color([0.10, 0.25, 0.65, 0.65])
        cube([ESP32_PCB_L, ESP32_PCB_W, 1.6]);
}

module ref_camera_board() {
    color([0.15, 0.15, 0.15, 0.70])
        cube([CAM_MOUNT_W - 4, 4, CAM_MOUNT_H - 4]);
}

module ref_servo_std() {
    color([0.08, 0.08, 0.08, 0.55])
        translate([-SERVO_STD_L / 2, -SERVO_STD_W / 2, 0])
            cube([SERVO_STD_L, SERVO_STD_W, SERVO_STD_H]);
}

module vision_x_assembly() {
    // 1. Stationary Base Assembly (base_link, Z = 0..50mm)
    if (SHOW_BASE) {
        color([0.12, 0.15, 0.20]) base_housing(BASE_BOLT_CIRCLE_R);
        translate([0, 0, -BASE_FLANGE_H - exp_z])
            color([0.15, 0.18, 0.24]) base_mount(BASE_BOLT_CIRCLE_R);
        translate([0, 0, WALL_STRUCTURAL])
            color([0.20, 0.24, 0.30]) base_servo_holder();
        if (SHOW_REFERENCE_HARDWARE) {
            translate([0, 0, WALL_STRUCTURAL + 2]) ref_servo_std();
        }
    }

    // 2. Connected Electronics Tray + Raspberry Pi 5 & ESP32 Enclosures (co-bolted at 45 & 315 deg)
    if (SHOW_ELECTRONICS) {
        translate([0, 0, -BASE_FLANGE_H]) {
            color([0.18, 0.20, 0.25]) electronics_tray();
            translate([BASE_FLANGE_R + TRAY_BRIDGE_LEN + RPI5_TRAY_X, RPI5_TRAY_Y, TRAY_THICKNESS + exp_z * 0.5]) {
                color([0.16, 0.38, 0.26]) raspberry_pi_case(show_lid = SHOW_LIDS, lid_lift_z = exp_z * 0.5);
                if (SHOW_REFERENCE_HARDWARE) {
                    translate([WALL_ENCLOSURE + TOL_XY, WALL_ENCLOSURE + TOL_XY, WALL_ENCLOSURE + RPI5_STANDOFF_H])
                        ref_raspberry_pi_board();
                }
            }
            translate([BASE_FLANGE_R + TRAY_BRIDGE_LEN + ESP32_TRAY_X, ESP32_TRAY_Y, TRAY_THICKNESS + exp_z * 0.5]) {
                color([0.16, 0.26, 0.44]) esp32_case(show_lid = SHOW_LIDS, lid_lift_z = exp_z * 0.5);
                if (SHOW_REFERENCE_HARDWARE) {
                    translate([WALL_ENCLOSURE + TOL_XY, WALL_ENCLOSURE + TOL_XY, WALL_ENCLOSURE + ESP32_STANDOFF_H])
                        ref_esp32_board();
                }
            }
        }
    }

    // 3. Fixed Workspace Camera Mast + Camera Mount (co-bolted at 135 & 225 deg, NOT moving arm)
    if (SHOW_CAMERA) {
        translate([0, 0, -BASE_FLANGE_H]) {
            color([0.22, 0.24, 0.28]) camera_mast();
            translate([-(BASE_FLANGE_R + CAM_MAST_BRIDGE_L) + CAM_MAST_ARM_LEN - 10, 0, CAM_MAST_HEIGHT])
                rotate([0, CAM_TILT_DEG, 90]) {
                    color([0.36, 0.28, 0.18]) camera_mount();
                    if (SHOW_REFERENCE_HARDWARE) {
                        translate([-(CAM_MOUNT_W - 4) / 2, WALL_STRUCTURAL, 8])
                            ref_camera_board();
                    }
                }
        }
    }

    // 4. Moving 4-Actuator Arm & Gripper
    // M1: Base rotation (base_joint, Z axis at Z = BASE_HEIGHT = 50mm)
    translate([0, 0, BASE_HEIGHT + exp_z])
        rotate([0, 0, base_angle_deg]) {
            if (SHOW_ARM) {
                color([0.22, 0.74, 0.97]) shoulder_housing();
            }
            if (SHOW_ACCESSORIES) {
                // Protective collar at base-to-shoulder rotary seam (Z = BASE_HEIGHT..BASE_HEIGHT+12mm),
                // clear of the coaxial shoulder clevis, upper_arm, and spacer at Z = BASE_HEIGHT + TURRET_HEIGHT.
                translate([0, 0, 0])
                    color([0.18, 0.22, 0.28]) protective_cover();
            }

            // M2: Shoulder pitch (shoulder_joint, Y axis at Z = BASE_HEIGHT + TURRET_HEIGHT = 110mm — COAXIAL)
            translate([0, 0, TURRET_HEIGHT + exp_z])
                rotate([0, shoulder_angle_deg, 0]) {
                    if (SHOW_ARM) {
                        color([0.30, 0.38, 0.50]) upper_arm();
                    }
                    if (SHOW_ACCESSORIES) {
                        translate([UPPER_ARM_W / 2, -7, UPPER_ARM_LEN / 2])
                            color([0.30, 0.35, 0.42]) cable_holder();
                        translate([0, UPPER_ARM_D / 2 + 2, 0])
                            rotate([-90, 0, 0]) color([0.55, 0.60, 0.66]) spacer();
                    }

                    // M3: Elbow pitch (elbow_joint, Y axis at Z = 110 + 150 = 260mm — COAXIAL)
                    translate([0, 0, UPPER_ARM_LEN + exp_z])
                        rotate([0, elbow_angle_deg, 0]) {
                            if (SHOW_ARM) {
                                color([0.14, 0.56, 0.78]) elbow_housing();
                                color([0.46, 0.52, 0.60]) forearm();
                            }

                            // Fixed wrist mount (gripper_mount_joint at Z = 260 + 130 = 390mm)
                            translate([0, 0, FOREARM_LEN + exp_z]) {
                                if (SHOW_GRIPPER) {
                                    color([0.18, 0.22, 0.28]) gripper_body();

                                    // M4: Gripper left finger (+X rotation)
                                    translate([0, GRIPPER_FINGER_Y_OFFSET, GRIPPER_BASE_Z])
                                        rotate([gripper_angle_deg, 0, 0])
                                            color([0.92, 0.62, 0.14]) gripper_left_finger();

                                    // Coupled mimic right finger (-X rotation, NOT a 5th motor)
                                    translate([0, -GRIPPER_FINGER_Y_OFFSET, GRIPPER_BASE_Z])
                                        rotate([-gripper_angle_deg, 0, 0])
                                            color([0.92, 0.62, 0.14]) gripper_right_finger();
                                }
                            }
                        }
                }
        }
}

vision_x_assembly();
