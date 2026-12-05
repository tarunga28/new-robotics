// VISION-X Shared Parametric 3D-Printing Dimensions (mm)
// Single source of truth aligned with robot/config/3d_printing.yaml and robot/urdf/vision_x.urdf
// FABRICATION STATUS: PROVISIONAL (UNVERIFIED physical servo/bearing/shaft/PCB measurements)

$fn = 48;

// --- Tolerances (mm) ---
TOL_XY            = 0.25;
TOL_BEARING_SEAT  = 0.15;
TOL_SHAFT_SLIDE   = 0.20;
TOL_FASTENER      = 0.30;
MIN_WALL          = 2.4;
CAD_FUSE_EPSILON  = 0.2;    // Positive Boolean overlap to fuse internal standoffs/bosses into walls

// --- Canonical Robot Link Dimensions (mm, matching vision_x.urdf) ---
BASE_RADIUS        = 65.0;
BASE_HEIGHT        = 50.0;
BASE_FLANGE_R      = 74.0;  // Radial wall = 74.0 - (66.5 + 4.3/2) = 5.35mm (>= MIN_WALL)
BASE_BOLT_CIRCLE_R = 66.5;  // Shared 4x M4 bolt-circle radius (45, 135, 225, 315 deg)
BASE_HOLE_XY       = 47.0226; // Exact 66.5 * cos(45 deg) global X/Y of the 4 base M4 holes
BASE_FLANGE_H      = 8.0;

TURRET_RADIUS     = 45.0;
TURRET_HEIGHT     = 60.0;

UPPER_ARM_LEN     = 150.0;
UPPER_ARM_W       = 35.0;
UPPER_ARM_D       = 35.0;

FOREARM_LEN       = 130.0;
FOREARM_W         = 30.0;
FOREARM_D         = 30.0;

GRIPPER_BASE_X    = 40.0;
GRIPPER_BASE_Y    = 50.0;
GRIPPER_BASE_Z    = 30.0;

GRIPPER_FINGER_X  = 12.0;
GRIPPER_FINGER_Y  = 10.0;
GRIPPER_FINGER_Z  = 50.0;
GRIPPER_FINGER_Y_OFFSET = 18.0;

// --- Wall Thicknesses & Joint Clevis Margin (mm) ---
WALL_STRUCTURAL    = 3.2;
WALL_ENCLOSURE     = 2.8;
JOINT_CLEVIS_MARGIN = 12.0; // Boss/ear overhang around coaxial pivot bores (z=0 and z=L)

// --- Provisional Hardware Interfaces (UNVERIFIED — measure before printing) ---
SERVO_STD_L       = 40.5;
SERVO_STD_W       = 20.5;
SERVO_STD_H       = 38.0;
SERVO_STD_FLANGE  = 54.0;
SERVO_STD_HOLE_X  = 49.5;
SERVO_STD_HOLE_Y  = 10.0;
SERVO_STD_HOLE_D  = 3.2;
// Provisional M3 elbow horn & shaft-centre offsets (UNVERIFIED — measure actual servo)
SERVO_M3_HORN_OFFSET_Y  = 0.0;
SERVO_M3_SHAFT_CENTER_Z = 20.25;

SERVO_GRP_L       = 23.0;
SERVO_GRP_W       = 12.5;
SERVO_GRP_H       = 22.0;
SERVO_GRP_HOLE_X  = 28.0;
SERVO_GRP_HOLE_D  = 2.2;

BEARING_OD        = 22.0;
BEARING_ID        = 8.0;
BEARING_W         = 7.0;
SHAFT_D           = 8.0;

M3_CLEARANCE_D    = 3.3;
M3_INSERT_D       = 4.6;
M4_CLEARANCE_D    = 4.3;

// --- Provisional Electronics Enclosures (UNVERIFIED) ---
RPI5_PCB_L        = 85.0;
RPI5_PCB_W        = 56.0;
RPI5_CASE_H       = 28.0;
RPI5_HOLE_X       = 58.0;
RPI5_HOLE_Y       = 49.0;
RPI5_HOLE_D       = 2.75;

ESP32_PCB_L       = 55.0;
ESP32_PCB_W       = 28.0;
ESP32_CASE_H      = 18.0;

CAM_MOUNT_W       = 38.0;
CAM_MOUNT_H       = 38.0;
CAM_HOLE_SPACING  = 28.0;
CAM_HOLE_D        = 2.5;

// --- Provisional Connected Electronics Tray & Camera Mast (UNVERIFIED) ---
PRINTER_BUILD_X   = 220.0;  // Configurable user printer build volume X (UNVERIFIED)
PRINTER_BUILD_Y   = 220.0;  // Configurable user printer build volume Y (UNVERIFIED)
PRINTER_BUILD_Z   = 220.0;  // Configurable user printer build volume Z (UNVERIFIED)

TRAY_BRIDGE_LEN   = 22.0;   // Bolted bridge from base flange (+X) to electronics tray
TRAY_THICKNESS    = 6.0;
TRAY_LENGTH_X     = 110.0;
TRAY_WIDTH_Y      = 134.0;  // Sized to enclose all 8 RPi 5 & ESP32 mounting ears with >= 4.9mm margin
TRAY_BOLT_SPACING_Y = 30.0; // Legacy reference
RPI5_TRAY_X       = 10.0;   // Local X offset on tray deck
RPI5_TRAY_Y       = -54.0;  // Local Y offset on tray deck
RPI5_EAR_INSET_X  = 12.0;   // Shared RPi 5 mounting-ear X inset
RPI5_EAR_OFFSET_Y = 3.0;    // Shared RPi 5 mounting-ear Y center offset outside case wall
RPI5_STANDOFF_H   = 5.0;    // Internal PCB standoff height
ESP32_TRAY_X      = 20.0;   // Local X offset on tray deck
ESP32_TRAY_Y      = 22.0;   // Local Y offset on tray deck (clears RPi 5 +Y ears)
ESP32_EAR_INSET_X = 10.0;   // Shared ESP32 mounting-ear X inset
ESP32_EAR_OFFSET_Y = 3.0;   // Shared ESP32 mounting-ear Y center offset outside case wall
ESP32_STANDOFF_H  = 4.0;    // Internal PCB standoff height
CASE_LID_THICKNESS = 2.8;   // Removable enclosure lid thickness
LID_SCREW_INSET   = 4.8;    // Corner M3 insert center inset (4.8 - 4.6/2 = 2.50mm wall >= 2.4mm)
LID_BOSS_D        = 9.6;    // Corner lid-retention boss OD ((9.6 - 4.6)/2 = 2.50mm wall >= 2.4mm)
GRIPPER_PAD_RECESS = 1.5;   // Recess depth for replaceable TPU/rubber grip pad

CAM_MAST_BRIDGE_L = 24.0;   // Bolted bridge from base flange (-X) to fixed camera mast
CAM_MAST_POST_W   = 18.0;
CAM_MAST_HEIGHT   = 320.0;  // Total fixed workspace camera height (UNVERIFIED)
CAM_MAST_SEGMENT_H = 160.0; // Split segment height (lower + 24mm tenon = 184mm <= PRINTER_BUILD_Z)
CAM_MAST_OVERLAP  = 24.0;   // Male/female overlapping alignment joint length
CAM_MAST_TENON_W  = 10.0;   // Male tenon cross-section (leaves 3.75mm socket wall >= MIN_WALL)
CAM_MAST_ARM_LEN  = 45.0;   // Forward overhang toward workspace (UNVERIFIED)
CAM_TILT_DEG      = 35.0;   // Downward viewing angle (UNVERIFIED)
