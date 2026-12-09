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
SHOULDER_CLEVIS_HEIGHT = 32.0;  // Increased from 24 mm to restore bearing-seat ligament.

UPPER_ARM_LEN     = 150.0;
UPPER_ARM_W       = 35.0;
UPPER_ARM_D       = 35.0;

FOREARM_LEN       = 130.0;
FOREARM_W         = 30.0;
FOREARM_D         = 30.0;

GRIPPER_BASE_X    = 40.0;
GRIPPER_BASE_Y    = 56.0; // Preserve >=2.4mm side ligament around pivot sweep reliefs.
GRIPPER_BASE_Z    = 30.0;

GRIPPER_FINGER_X  = 12.0;
GRIPPER_FINGER_Y  = 10.0;
GRIPPER_FINGER_Z  = 50.0;
GRIPPER_FINGER_Y_OFFSET = 18.0;
GRIPPER_FINGER_STACK_OFFSET_X = 6.25; // Axial stack; X is the pivot axis, so this does not move either pivot axis.
GRIPPER_PIVOT_Z = GRIPPER_BASE_Z; // Preserve the existing URDF joint origins at Z=30mm.
GRIPPER_FINGER_PIVOT_LOCAL_Z = 0.0; // Finger pivot bores are centered on each link origin.
GRIPPER_PIVOT_BOSS_D = 13.8;
GRIPPER_PIVOT_RELIEF_D = 14.4;
GRIPPER_PIVOT_EAR_D = 15.0;
GRIPPER_PIVOT_EAR_THICKNESS = 2.8;
GRIPPER_PIVOT_EAR_GAP = 0.3;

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

// M3 elbow joint interfaces (parametric reference only; physical fit UNKNOWN).
// Joint origins remain 150 mm apart; these parameters shape the proximal/distal ends.
ELBOW_BEAM_END_SETBACK = 18.0;
ELBOW_FOREARM_ROOT_Z = 20.0;
ELBOW_PIVOT_BOSS_D = 24.0;
ELBOW_PIVOT_BOSS_W = 8.0;       // Along Y; provisional bearing/hub support width.
ELBOW_CARRIER_WALL = 3.2;
ELBOW_CARRIER_CLEARANCE = 0.5;
ELBOW_BEARING_SEAT_D = BEARING_OD + TOL_BEARING_SEAT;
ELBOW_BEARING_CARRIER_D = BEARING_OD + 2 * (ELBOW_CARRIER_WALL + 2.0);
ELBOW_RETENTION_GROOVE_D = 24.0; // Provisional snap-ring envelope; ring part/spec UNKNOWN.
ELBOW_RETENTION_GROOVE_W = 1.2;
ELBOW_RETENTION_GROOVE_RADIAL_DEPTH = (ELBOW_RETENTION_GROOVE_D - ELBOW_BEARING_SEAT_D) / 2;
ELBOW_STATOR_MOUNT_X = 10.0;     // Two provisional M3 attachment points.
ELBOW_STATOR_MOUNT_Z = 24.0;     // Measured from unchanged elbow axis.
ELBOW_STATOR_PAD_Z = 14.0;
ELBOW_SERVO_FACE_GAP = 0.5;
ELBOW_HORN_CAVITY_D = 30.0;
ELBOW_OUTPUT_REACH = ELBOW_HORN_CAVITY_D / 2 + ELBOW_SERVO_FACE_GAP + WALL_STRUCTURAL; // Nominal requirement; actual reach UNKNOWN.
ELBOW_SHAFT_BORE_D = SHAFT_D + TOL_SHAFT_SLIDE;
ELBOW_HORN_BOLT_PCD = 12.0;     // Provisional interface; actual horn UNKNOWN.
ELBOW_HORN_BOLT_D = 3.3;
ELBOW_STATOR_FASTENER_D = 3.6;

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
CAM_HOLE_SPACING  = 28.0; // Configurable placeholder; actual camera remains unidentified.
CAM_HOLE_D        = 2.5;
CAMERA_ADJUST_HALF_DEG = 15.0; // Arcuate board slots provide +/-15 degree angle adjustment.

// --- Independent camera / electronics stands (nominal geometry; hardware UNVERIFIED) ---
PRINTER_BUILD_X   = 220.0;  // Configurable user printer build volume X (UNVERIFIED)
PRINTER_BUILD_Y   = 220.0;  // Configurable user printer build volume Y (UNVERIFIED)
PRINTER_BUILD_Z   = 220.0;  // Configurable user printer build volume Z (UNVERIFIED)

// Derived from the current exported moving-part meshes by analyze_workspace_envelope.py.
// This is a geometric bound, not a physical deflection or cable/tool allowance.
MOVING_WORKSPACE_RADIUS = 365.6;
SUPPORT_CLEARANCE       = 50.0; // Geometric design allowance beyond the mesh bound.
FRAME_PROFILE_CLEARANCE = 1.0;  // Assembly visualization allowance; not printer tolerance.

// Single compact enclosure mounted on the rear M4 pair of the existing base flange.
ELECTRONICS_ENCLOSURE_L = 160.0;
ELECTRONICS_ENCLOSURE_W = 76.0;
ELECTRONICS_ENCLOSURE_H = 42.0;
ELECTRONICS_ENCLOSURE_X = -ELECTRONICS_ENCLOSURE_L / 2;
ELECTRONICS_ENCLOSURE_Y = -142.0; // Box rear edge; mounting ears reach global Y=-47mm.
ELECTRONICS_ENCLOSURE_Z = BASE_FLANGE_H; // Tabs sit on the flange top; enclosure remains below shoulder Z=50mm.
ENCLOSURE_INNER_L = ELECTRONICS_ENCLOSURE_L - 2 * WALL_ENCLOSURE;
ENCLOSURE_INNER_W = ELECTRONICS_ENCLOSURE_W - 2 * WALL_ENCLOSURE;
RPI5_BOARD_X = 5.0;
RPI5_BOARD_Y = 8.0;
RPI5_STANDOFF_H = 5.0;
ESP32_BOARD_X = 96.0;
ESP32_BOARD_Y = 20.0;
ESP32_STANDOFF_H = 4.0;
ESP32_RAIL_CLEARANCE = 0.5; // Adjustable edge guide allowance; board dimensions stay configurable.
ENCLOSURE_MOUNT_X_LEFT = ELECTRONICS_ENCLOSURE_L / 2 - BASE_HOLE_XY;
ENCLOSURE_MOUNT_X_RIGHT = ELECTRONICS_ENCLOSURE_L / 2 + BASE_HOLE_XY;
ENCLOSURE_MOUNT_X = [ENCLOSURE_MOUNT_X_LEFT, ENCLOSURE_MOUNT_X_RIGHT];
ENCLOSURE_MOUNT_Y = -BASE_HOLE_XY - ELECTRONICS_ENCLOSURE_Y;
ENCLOSURE_VENT_SLOT_W = 4.0;
ENCLOSURE_VENT_SLOT_PITCH = 10.0;
ENCLOSURE_CABLE_SLOT_W = 18.0;
ENCLOSURE_CABLE_SLOT_H = 10.0;
ENCLOSURE_SERVICE_W = RPI5_PCB_W; // Configurable service opening placeholder, not a measured port envelope.
ENCLOSURE_SERVICE_H = RPI5_CASE_H; // Existing unverified board-height allowance.
ESP32_SERVICE_W = ESP32_PCB_W; // Configurable until the exact DevKit connector edge is measured.
ESP32_SERVICE_H = ESP32_CASE_H;
CASE_LID_THICKNESS = 2.8;   // Removable enclosure lid thickness
LID_SCREW_INSET   = 4.8;    // Corner M3 insert center inset (4.8 - 4.6/2 = 2.50mm wall >= 2.4mm)
LID_BOSS_D        = 9.6;    // Corner lid-retention boss OD ((9.6 - 4.6)/2 = 2.50mm wall >= 2.4mm)
GRIPPER_PAD_RECESS = 1.5;   // Recess depth for replaceable TPU/rubber grip pad

CAM_FRAME_POST_W      = 20.0; // Purchased square tube/profile; supplier section still to be selected.
CAM_FRAME_POST_OFFSET = MOVING_WORKSPACE_RADIUS + SUPPORT_CLEARANCE + CAM_FRAME_POST_W / 2;
CAM_FRAME_TOP_Z       = 500.0; // Configurable camera head datum above the modeled arm envelope.
CAM_FRAME_FOOT_X      = 90.0;
CAM_FRAME_FOOT_Y      = 70.0;
CAM_FRAME_FOOT_H      = 8.0;
CAMERA_BRACKET_LEN    = 100.0; // Short purchased member directed toward the working area.
CAMERA_BRACKET_W      = 20.0;
CAMERA_BRACKET_H      = 20.0;
CAMERA_HEAD_Z         = CAM_FRAME_TOP_Z - 8.0;
CAM_TILT_DEG          = 35.0; // Configurable; actual camera size and field of view remain unknown.
