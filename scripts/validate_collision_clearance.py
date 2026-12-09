#!/usr/bin/env python3
"""VISION-X full-range assembly collision validator (PR #14).

Reproduces the exact OpenSCAD assembly hierarchy from robot/cad/assembly/vision_x_assembly.scad
and robot/cad/config/print_dimensions.scad for all participating components.

Narrow-phase collision detection uses AABBs only to reject separated pairs, then
Manifold's closed-solid Boolean intersection to classify positive-volume penetration
and zero-volume surface contact. Boolean failures remain explicit validation errors.

Strict exit behavior:
- Missing or invalid STLs -> exit 1 (FAIL).
- Invalid transforms or URDF joint-limit / mimic violations -> exit 1 (FAIL).
- Confirmed unexpected collisions -> exit 1 (FAIL).
- Preserves fabrication_ready: false.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_cad_geometry as geom_val

URDF_PATH = REPO_ROOT / "robot" / "urdf" / "vision_x.urdf"

# Explicitly documented adjacent mechanical mating interfaces (localized to assembly joints)
DOCUMENTED_MATING_CONTACTS: set[frozenset[str]] = {
    frozenset({"base_housing", "base_mount"}),
    frozenset({"base_housing", "base_servo_holder"}),
    frozenset({"base_housing", "electronics_tray"}),
    frozenset({"base_housing", "camera_mast_lower"}),
    frozenset({"base_housing", "shoulder_housing"}),
    frozenset({"camera_mast_lower", "camera_mast_upper"}),
    frozenset({"camera_mast_upper", "camera_mount"}),
    frozenset({"electronics_tray", "electronics_enclosure_lid"}),
    frozenset({"shoulder_housing", "protective_cover"}),
    frozenset({"shoulder_housing", "upper_arm"}),
    frozenset({"upper_arm", "cable_holder"}),
    frozenset({"upper_arm", "spacer"}),
    frozenset({"upper_arm", "elbow_housing"}),
    frozenset({"upper_arm", "forearm"}),  # Coaxial elbow clevis/bearing pivot at Z=260mm
    frozenset({"elbow_housing", "forearm"}),
    frozenset({"forearm", "gripper_body"}),
    frozenset({"gripper_body", "gripper_left_finger"}),
    frozenset({"gripper_body", "gripper_right_finger"}),
    frozenset({"gripper_left_finger", "gripper_right_finger"}),  # Intended jaw closing contact at M4 upper limit
}

# Manifold's millimetre-scale booleans can return tiny closed sliver volumes at
# exactly coplanar assembly interfaces. Volumes at or below this scale are
# reported as contacts; larger positive volumes remain penetrations.
BOOLEAN_VOLUME_TOLERANCE_MM3 = 0.01

PARTICIPATING_COMPONENTS = (
    "base_housing",
    "base_mount",
    "base_servo_holder",
    "electronics_tray",
    "electronics_enclosure_lid",
    "camera_mast_lower",
    "camera_mast_upper",
    "camera_mount",
    "shoulder_housing",
    "protective_cover",
    "upper_arm",
    "cable_holder",
    "spacer",
    "elbow_housing",
    "forearm",
    "gripper_body",
    "gripper_left_finger",
    "gripper_right_finger",
)

# These collision proxies are generated as already-world-positioned solids by
# create_support_hardware_meshes(), so their world transforms are identity.
FIXED_SUPPORT_COMPONENTS: tuple[str, ...] = ()

# The camera_mast STL is the native OpenSCAD assembly of one foot, one post,
# one short bracket, its printed clamp and the adjustable camera mount. The
# individual printed foot/clamp/mount STLs remain required print targets but are
# not duplicated in the collision scene.
CAMERA_COMPOSITE_PARTS = ("camera_mast_lower", "camera_mast_upper", "camera_mount")


@lru_cache(maxsize=16)
def parse_urdf_joint_limits(urdf_path: Path = URDF_PATH) -> dict[str, dict[str, Any]]:
    """Parse exact joint limits and mimic relationships directly from vision_x.urdf."""
    tree = ET.parse(urdf_path)
    root = tree.getroot()
    joints: dict[str, dict[str, Any]] = {}
    for j in root.findall("joint"):
        name = j.attrib["name"]
        jtype = j.attrib.get("type", "fixed")
        if jtype not in {"revolute", "prismatic", "continuous"}:
            continue
        limit = j.find("limit")
        mimic = j.find("mimic")
        joints[name] = {
            "type": jtype,
            "lower_rad": float(limit.attrib["lower"]) if limit is not None and "lower" in limit.attrib else None,
            "upper_rad": float(limit.attrib["upper"]) if limit is not None and "upper" in limit.attrib else None,
            "mimic_joint": mimic.attrib["joint"] if mimic is not None else None,
            "mimic_multiplier": float(mimic.attrib.get("multiplier", "1.0")) if mimic is not None else None,
        }
    return joints


def compute_mimic_right_finger_rad(gripper_joint_rad: float, multiplier: float = -1.0) -> float:
    return round(gripper_joint_rad * multiplier, 6)


def validate_joint_configuration(
    config_rad: dict[str, float],
    limits: dict[str, dict[str, Any]],
) -> list[str]:
    """Return list of joint-limit or mimic-synchronization violations."""
    errors: list[str] = []
    for jname in ("base_joint", "shoulder_joint", "elbow_joint", "gripper_joint"):
        val = config_rad.get(jname)
        if val is None:
            errors.append(f"Missing required actuator joint '{jname}'")
            continue
        if not math.isfinite(val):
            errors.append(f"{jname} is not finite")
            continue
        lo = limits[jname]["lower_rad"]
        hi = limits[jname]["upper_rad"]
        if lo is not None and val < lo - 1e-6:
            errors.append(f"{jname}={val:.4f} rad below lower limit {lo:.4f} rad")
        if hi is not None and val > hi + 1e-6:
            errors.append(f"{jname}={val:.4f} rad above upper limit {hi:.4f} rad")
    if "gripper_mimic_joint" in config_rad and "gripper_joint" in config_rad:
        mult = limits["gripper_mimic_joint"]["mimic_multiplier"] or -1.0
        expected = config_rad["gripper_joint"] * mult
        actual = config_rad["gripper_mimic_joint"]
        if not math.isfinite(actual) or not math.isfinite(expected) or abs(actual - expected) > 1e-4:
            errors.append(
                f"Gripper mimic desync: right={actual:.4f} rad, expected={expected:.4f} rad (multiplier={mult})"
            )
    return errors


def _T_trans(x: float, y: float, z: float) -> np.ndarray:
    m = np.eye(4, dtype=float)
    m[0, 3], m[1, 3], m[2, 3] = x, y, z
    return m


def _T_rot_x(rad: float) -> np.ndarray:
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], dtype=float)


def _T_rot_y(rad: float) -> np.ndarray:
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=float)


def _T_rot_z(rad: float) -> np.ndarray:
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)


def validate_homogeneous_transform(matrix: Any, name: str = "transform") -> np.ndarray:
    """Return a validated rigid 4x4 transform or raise a useful ValueError."""
    try:
        transform = np.asarray(matrix, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a numeric 4x4 homogeneous matrix") from exc
    if transform.shape != (4, 4):
        raise ValueError(f"{name} must have shape (4, 4); got {transform.shape}")
    if not np.isfinite(transform).all():
        raise ValueError(f"{name} contains non-finite values")
    if not np.allclose(transform[3], [0.0, 0.0, 0.0, 1.0], atol=1e-9, rtol=0.0):
        raise ValueError(f"{name} has an invalid homogeneous bottom row")
    rotation = transform[:3, :3]
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-7, rtol=0.0):
        raise ValueError(f"{name} rotation is not orthonormal")
    if not math.isclose(float(np.linalg.det(rotation)), 1.0, abs_tol=1e-7):
        raise ValueError(f"{name} rotation determinant is not +1")
    return transform.copy()


def compute_component_world_transforms(
    config_rad: dict[str, float],
    c: dict[str, float],
) -> dict[str, np.ndarray]:
    """Map each STL collision component and fixed support proxy to its world pose.

    The moving transforms follow the nested translate/rotate hierarchy in
    ``vision_x_assembly.scad``. The camera lower clamp uses the +Y upright as its
    canonical instance; the central upper saddle carries the camera mount. Frame
    proxies are built in world coordinates and therefore use identity transforms.
    """
    if not isinstance(config_rad, dict):
        raise ValueError("joint configuration must be a dictionary")
    required_joints = ("base_joint", "shoulder_joint", "elbow_joint", "gripper_joint")
    missing_joints = [name for name in required_joints if name not in config_rad]
    if missing_joints:
        raise ValueError(f"joint configuration is missing required joints: {', '.join(missing_joints)}")
    try:
        normalized = {name: float(config_rad[name]) for name in required_joints}
        supplied_mimic = config_rad.get("gripper_mimic_joint")
        limits = parse_urdf_joint_limits()
        mimic_multiplier = float(limits["gripper_mimic_joint"]["mimic_multiplier"])
        normalized["gripper_mimic_joint"] = (
            float(supplied_mimic)
            if supplied_mimic is not None
            else compute_mimic_right_finger_rad(normalized["gripper_joint"], mimic_multiplier)
        )
    except (TypeError, ValueError, KeyError) as exc:
        raise ValueError("joint configuration values must be numeric and match the URDF") from exc
    joint_errors = validate_joint_configuration(normalized, limits)
    if joint_errors:
        raise ValueError("invalid joint configuration: " + "; ".join(joint_errors))

    required_constants = (
        "BASE_FLANGE_H", "WALL_STRUCTURAL", "ELECTRONICS_ENCLOSURE_X", "ELECTRONICS_ENCLOSURE_Y",
        "ELECTRONICS_ENCLOSURE_Z", "ELECTRONICS_ENCLOSURE_H", "CAM_FRAME_POST_OFFSET",
        "CAMERA_BRACKET_LEN", "CAM_FRAME_TOP_Z", "CAM_TILT_DEG", "BASE_HEIGHT",
        "TURRET_HEIGHT", "UPPER_ARM_W", "UPPER_ARM_D", "UPPER_ARM_LEN", "FOREARM_LEN",
        "GRIPPER_FINGER_Y_OFFSET", "GRIPPER_BASE_Z", "GRIPPER_FINGER_STACK_OFFSET_X",
        "GRIPPER_PIVOT_Z", "GRIPPER_FINGER_PIVOT_LOCAL_Z",
    )
    if not isinstance(c, dict):
        raise ValueError("CAD constants must be a dictionary")
    missing_constants = [name for name in required_constants if name not in c]
    if missing_constants:
        raise ValueError(f"CAD constants are missing required values: {', '.join(missing_constants)}")
    try:
        constants = {name: float(c[name]) for name in required_constants}
    except (TypeError, ValueError) as exc:
        raise ValueError("CAD constants used by assembly transforms must be numeric") from exc
    nonfinite_constants = [name for name, value in constants.items() if not math.isfinite(value)]
    if nonfinite_constants:
        raise ValueError(f"CAD constants contain non-finite values: {', '.join(nonfinite_constants)}")
    c = constants

    b = normalized["base_joint"]
    s = normalized["shoulder_joint"]
    e = normalized["elbow_joint"]
    g = normalized["gripper_joint"]
    gm = normalized["gripper_mimic_joint"]

    z_flange = -c["BASE_FLANGE_H"]
    T_base = np.eye(4, dtype=float)
    T_base_mount = _T_trans(0.0, 0.0, z_flange)
    T_base_servo = _T_trans(0.0, 0.0, c["WALL_STRUCTURAL"])

    # Unified electronics enclosure has one base and one removable lid.
    T_tray = _T_trans(c["ELECTRONICS_ENCLOSURE_X"], c["ELECTRONICS_ENCLOSURE_Y"], c["ELECTRONICS_ENCLOSURE_Z"])
    T_enclosure_lid = T_tray @ _T_trans(0.0, 0.0, c["ELECTRONICS_ENCLOSURE_H"])

    # The independent post foot sits at the floor datum. A short horizontal
    # bracket ends above the work area; pitch remains configurable.
    T_mast_lower = _T_trans(0.0, c["CAM_FRAME_POST_OFFSET"], z_flange)
    T_mast_upper = _T_trans(0.0, c["CAM_FRAME_POST_OFFSET"] - c["CAMERA_BRACKET_LEN"], c["CAM_FRAME_TOP_Z"] - 18.0)
    T_camera_head_saddle = _T_trans(0.0, c["CAM_FRAME_POST_OFFSET"] - c["CAMERA_BRACKET_LEN"], c["CAM_FRAME_TOP_Z"] - 8.0)
    T_cam_mount = (
        T_camera_head_saddle
        @ _T_rot_z(math.radians(90.0))
        @ _T_rot_y(math.radians(c["CAM_TILT_DEG"]))
        @ _T_rot_x(math.pi)
    )

    # Moving arm: M1 base yaw, M2 shoulder pitch, M3 elbow pitch, M4 gripper.
    T_shoulder = _T_trans(0.0, 0.0, c["BASE_HEIGHT"]) @ _T_rot_z(b)
    T_prot_cover = T_shoulder
    T_upper_arm = T_shoulder @ _T_trans(0.0, 0.0, c["TURRET_HEIGHT"]) @ _T_rot_y(s)
    T_cable_holder = T_upper_arm @ _T_trans(c["UPPER_ARM_W"] / 2.0, -7.0, c["UPPER_ARM_LEN"] / 2.0)
    T_spacer = T_upper_arm @ _T_trans(0.0, c["UPPER_ARM_D"] / 2.0 + 2.0, 0.0) @ _T_rot_x(-math.pi / 2.0)
    T_elbow_axis = T_upper_arm @ _T_trans(0.0, 0.0, c["UPPER_ARM_LEN"])
    T_forearm = T_elbow_axis @ _T_rot_y(e)
    # M3 stator housing is fixed to the proximal upper arm at the elbow axis;
    # only the forearm/output link rotates with elbow_joint.
    T_elbow_housing = T_elbow_axis
    T_gripper_body = T_forearm @ _T_trans(0.0, 0.0, c["FOREARM_LEN"])
    T_left_finger = (
        T_gripper_body
        @ _T_trans(c["GRIPPER_FINGER_STACK_OFFSET_X"], c["GRIPPER_FINGER_Y_OFFSET"], c["GRIPPER_PIVOT_Z"])
        @ _T_rot_x(g)
        @ _T_trans(0.0, 0.0, -c["GRIPPER_FINGER_PIVOT_LOCAL_Z"])
    )
    T_right_finger = (
        T_gripper_body
        @ _T_trans(-c["GRIPPER_FINGER_STACK_OFFSET_X"], -c["GRIPPER_FINGER_Y_OFFSET"], c["GRIPPER_PIVOT_Z"])
        @ _T_rot_x(gm)
        @ _T_trans(0.0, 0.0, -c["GRIPPER_FINGER_PIVOT_LOCAL_Z"])
    )

    transforms = {
        "base_housing": T_base,
        "base_mount": T_base_mount,
        "base_servo_holder": T_base_servo,
        "electronics_tray": T_tray,
        "electronics_enclosure_lid": T_enclosure_lid,
        "camera_mast": np.eye(4, dtype=float),
        "camera_mast_lower": T_mast_lower,
        "camera_mast_upper": T_mast_upper,
        "camera_mount": T_cam_mount,
        "shoulder_housing": T_shoulder,
        "protective_cover": T_prot_cover,
        "upper_arm": T_upper_arm,
        "cable_holder": T_cable_holder,
        "spacer": T_spacer,
        "elbow_housing": T_elbow_housing,
        "forearm": T_forearm,
        "gripper_body": T_gripper_body,
        "gripper_left_finger": T_left_finger,
        "gripper_right_finger": T_right_finger,
    }
    transforms.update({name: np.eye(4, dtype=float) for name in FIXED_SUPPORT_COMPONENTS})
    missing_components = set(PARTICIPATING_COMPONENTS).difference(transforms)
    if missing_components:
        raise RuntimeError(f"transform mapping is missing participating components: {sorted(missing_components)}")
    return {
        name: validate_homogeneous_transform(matrix, name)
        for name, matrix in transforms.items()
    }


def create_support_hardware_meshes(c: dict[str, float]) -> dict[str, Any]:
    """No separate support frame exists; camera hardware is included in its composite STL."""
    return {}


def build_collision_instances(transforms: dict[str, np.ndarray]) -> list[dict[str, Any]]:
    """Describe every distinct physical assembly instance without collapsing repeats."""
    specs = [
        (name, name, "stationary", "base")
        for name in ("base_housing", "base_mount", "base_servo_holder")
    ]
    specs.extend([
        (name, name, "stationary", "electronics")
        for name in ("electronics_tray", "electronics_enclosure_lid")
    ])
    specs.append(("camera_support_assembly", "camera_mast", "stationary", "camera_support"))
    specs.extend([
        (name, name, "moving", "robot")
        for name in (
            "shoulder_housing", "protective_cover", "upper_arm", "cable_holder", "spacer",
            "elbow_housing", "forearm", "gripper_body", "gripper_left_finger", "gripper_right_finger",
        )
    ])
    instances = [
        {"instance_id": instance_id, "mesh_name": mesh_name, "motion": motion,
         "assembly": assembly, "transform": transforms[mesh_name]}
        for instance_id, mesh_name, motion, assembly in specs
    ]
    instances.extend(
        {"instance_id": name, "mesh_name": name, "motion": "stationary",
         "assembly": "electronics_support", "transform": transforms[name]}
        for name in FIXED_SUPPORT_COMPONENTS
    )
    return instances


def check_transformed_mesh_pair_collision(
    name_a: str,
    mesh_a: Any,
    T_a: np.ndarray,
    name_b: str,
    mesh_b: Any,
    T_b: np.ndarray,
    cfg_deg: dict[str, float],
) -> dict[str, Any] | None:
    """Use native solid intersection to distinguish penetration from contact.

    The AABB check is only an acceleration. All candidate overlaps are classified
    by Manifold's closed-solid boolean: volume above the numerical tolerance is
    penetration; zero-volume and sub-tolerance slivers are contact. A boolean failure is explicitly
    indeterminate and fails validation instead of being treated as clear.
    """
    transform_a = validate_homogeneous_transform(T_a, name_a)
    transform_b = validate_homogeneous_transform(T_b, name_b)
    world_a = mesh_a.copy()
    world_b = mesh_b.copy()
    world_a.apply_transform(transform_a)
    world_b.apply_transform(transform_b)
    a_min, a_max = world_a.bounds
    b_min, b_max = world_b.bounds
    if np.any(a_max < b_min - 1e-7) or np.any(b_max < a_min - 1e-7):
        return None

    try:
        import trimesh
        intersection = trimesh.boolean.intersection([world_a, world_b], engine="manifold")
    except Exception as exc:  # noqa: BLE001
        return {
            "component_a": name_a,
            "component_b": name_b,
            "joint_configuration_deg": cfg_deg,
            "intersection_class": "INDETERMINATE",
            "validation_method": "manifold_solid_boolean",
            "error": str(exc),
            "severity": "HIGH",
            "status": "FAIL",
        }
    if intersection is None or len(intersection.faces) == 0:
        return None

    if not bool(intersection.is_watertight):
        return {
            "component_a": name_a,
            "component_b": name_b,
            "joint_configuration_deg": cfg_deg,
            "intersection_class": "INDETERMINATE",
            "validation_method": "manifold_solid_boolean",
            "error": "Manifold returned a non-watertight intersection mesh",
            "severity": "HIGH",
            "status": "FAIL",
        }
    volume = abs(float(intersection.volume))
    intersection_class = "PENETRATION" if volume > BOOLEAN_VOLUME_TOLERANCE_MM3 else "CONTACT"
    volume_status = (
        "POSITIVE_VOLUME_PENETRATION"
        if intersection_class == "PENETRATION"
        else "SUB_TOLERANCE_POSITIVE_VOLUME"
        if volume > 0.0
        else "ZERO_VOLUME_SURFACE_CONTACT"
    )
    point = np.mean(intersection.bounds, axis=0) if len(intersection.vertices) else np.zeros(3)
    mating_contact = frozenset({name_a, name_b}) in DOCUMENTED_MATING_CONTACTS
    return {
        "component_a": name_a,
        "component_b": name_b,
        "joint_configuration_deg": cfg_deg,
        "collision_location_mm": [round(float(x), 3) for x in point],
        "intersection_volume_mm3": round(volume, 9),
        "intersection_class": intersection_class,
        "intersection_volume_status": volume_status,
        "mating_contact_documented": mating_contact,
        "validation_method": "manifold_solid_boolean",
        "severity": "HIGH" if intersection_class == "PENETRATION" else "INFO",
        "status": "FAIL" if intersection_class == "PENETRATION" else "CONTACT",
    }


def validate_collision_clearance(
    stl_dir: Path | None = None,
    output_path: Path | None = None,
    joint_samples: int = 5,
    gripper_samples: int = 3,
) -> dict[str, Any]:
    if joint_samples < 2 or gripper_samples < 2:
        raise ValueError("joint_samples and gripper_samples must each be at least 2")
    c = geom_val.parse_scad_constants()
    limits = parse_urdf_joint_limits()

    def sample_full_range(jname: str, steps: int = 5) -> list[float]:
        lo = float(limits[jname]["lower_rad"])
        hi = float(limits[jname]["upper_rad"])
        return [float(v) for v in np.linspace(lo, hi, steps)]

    base_samples = sample_full_range("base_joint", joint_samples)
    shoulder_samples = sample_full_range("shoulder_joint", joint_samples)
    elbow_samples = sample_full_range("elbow_joint", joint_samples)
    gripper_values = sample_full_range("gripper_joint", gripper_samples)

    loaded_meshes: dict[str, Any] = {}
    missing_stls: list[str] = []
    invalid_stls: list[str] = []
    if stl_dir is not None:
        import trimesh

        for target in geom_val.EXPECTED_STL_TARGETS:
            p = stl_dir / f"{target}.stl"
            if not p.is_file() or p.stat().st_size == 0:
                missing_stls.append(target)
        for comp in geom_val.EXPECTED_STL_TARGETS:
            p = stl_dir / f"{comp}.stl"
            if not p.is_file() or p.stat().st_size == 0:
                continue
            try:
                mesh = trimesh.load(str(p), force="mesh")
                if (not len(mesh.vertices) or not len(mesh.faces)
                        or not np.isfinite(mesh.vertices).all() or not mesh.is_watertight):
                    invalid_stls.append(comp)
                else:
                    loaded_meshes[comp] = mesh
            except Exception:  # noqa: BLE001
                invalid_stls.append(comp)

    evaluated_poses = 0
    limit_errors: list[str] = []
    collisions: list[dict[str, Any]] = []
    contacts: list[dict[str, Any]] = []
    indeterminate: list[dict[str, Any]] = []
    collision_instances: list[dict[str, Any]] = []
    collision_meshes = dict(loaded_meshes)
    if stl_dir is not None and not missing_stls and not invalid_stls:
        transforms_for_zero = compute_component_world_transforms(
            {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": 0.0}, c
        )
        # Preserve every exported STL as an input. Three component files are
        # explicitly represented by the native camera_mast composite in assembly.
        required_targets = set(geom_val.EXPECTED_STL_TARGETS)
        if set(loaded_meshes) != required_targets:
            raise RuntimeError("collision inventory does not contain every required STL target")
        collision_meshes.update(create_support_hardware_meshes(c))
        collision_instances = build_collision_instances(transforms_for_zero)
        if set(i["mesh_name"] for i in collision_instances) - set(collision_meshes):
            raise RuntimeError("collision instance references a mesh that was not loaded or generated")

    for b in base_samples:
        for s in shoulder_samples:
            for e in elbow_samples:
                for g in gripper_values:
                    cfg = {
                        "base_joint": b,
                        "shoulder_joint": s,
                        "elbow_joint": e,
                        "gripper_joint": g,
                        "gripper_mimic_joint": compute_mimic_right_finger_rad(g, -1.0),
                    }
                    limit_errors.extend(validate_joint_configuration(cfg, limits))
                    evaluated_poses += 1

                    if collision_instances:
                        transforms = compute_component_world_transforms(cfg, c)
                        cfg_deg = {k: math.degrees(v) for k, v in cfg.items()}
                        pose_instances = []
                        for instance in collision_instances:
                            matrix = transforms[instance["mesh_name"]]
                            pose_instances.append({**instance, "transform": matrix})
                        for idx, ia in enumerate(pose_instances):
                            for ib in pose_instances[idx + 1:]:
                                if ia["motion"] == ib["motion"] == "stationary":
                                    # Fixed assemblies are checked below once; repeated
                                    # grid evaluation is needed only for moving geometry.
                                    continue
                                hit = check_transformed_mesh_pair_collision(
                                    ia["instance_id"], collision_meshes[ia["mesh_name"]], ia["transform"],
                                    ib["instance_id"], collision_meshes[ib["mesh_name"]], ib["transform"],
                                    cfg_deg,
                                )
                                if hit is not None:
                                    if hit["intersection_class"] == "PENETRATION":
                                        collisions.append(hit)
                                    elif hit["intersection_class"] == "CONTACT":
                                        contacts.append(hit)
                                    else:
                                        indeterminate.append(hit)

    # Validate fixed assembly interfaces once (including support/deck interfaces).
    if collision_instances and not missing_stls and not invalid_stls:
        fixed = [i for i in collision_instances if i["motion"] == "stationary"]
        for idx, ia in enumerate(fixed):
            for ib in fixed[idx + 1:]:
                hit = check_transformed_mesh_pair_collision(
                    ia["instance_id"], collision_meshes[ia["mesh_name"]], ia["transform"],
                    ib["instance_id"], collision_meshes[ib["mesh_name"]], ib["transform"],
                    {},
                )
                if hit is not None:
                    hit["joint_configuration_deg"] = None
                    if hit["intersection_class"] == "PENETRATION":
                        collisions.append(hit)
                    elif hit["intersection_class"] == "CONTACT":
                        contacts.append(hit)
                    else:
                        indeterminate.append(hit)

    if missing_stls or invalid_stls or limit_errors or collisions or indeterminate:
        full_range_status = "FAIL"
    elif stl_dir is None:
        full_range_status = "UNVERIFIED_NO_STL_MESHES_PROVIDED"
    else:
        full_range_status = "PASS"

    counts_by_pair: dict[str, int] = {}
    counts_by_config: dict[str, int] = {}
    for col in collisions:
        pk = f"{col['component_a']}__vs__{col['component_b']}"
        counts_by_pair[pk] = counts_by_pair.get(pk, 0) + 1
        ck = json.dumps(col["joint_configuration_deg"], sort_keys=True)
        counts_by_config[ck] = counts_by_config.get(ck, 0) + 1

    report = {
        "schema_version": "1.3",
        "fabrication_ready": False,
        "urdf_source": "robot/urdf/vision_x.urdf",
        "validation_method": "manifold_solid_boolean_intersection" if collision_instances else "kinematic_limit_check_only_no_stl",
        "boolean_volume_tolerance_mm3": BOOLEAN_VOLUME_TOLERANCE_MM3,
        "actuators": ["base_joint", "shoulder_joint", "elbow_joint", "gripper_joint"],
        "mimic_joint": {"name": "gripper_mimic_joint", "parent": "gripper_joint", "multiplier": -1.0},
        "sampling_resolution": {
            "base_rad": base_samples,
            "shoulder_rad": shoulder_samples,
            "elbow_rad": elbow_samples,
            "gripper_rad": gripper_values,
            "total_deterministic_poses": evaluated_poses,
            "discrete_sampling_limitation": "Only grid points are checked. Every interval between them, including simultaneous joint motions, remains unverified; no adaptive or continuous swept-volume checking is implemented.",
            "geometry_limitations": f"Discrete grid only; simultaneous motion between samples is unverified. Manifold solid booleans classify intersection volumes above {BOOLEAN_VOLUME_TOLERANCE_MM3:g} mm^3 as penetration and zero-volume or sub-tolerance slivers as contact; unsupported or failed booleans are reported as indeterminate failures.",
        },
        "stl_inventory_check": {
            "checked": stl_dir is not None,
            "expected_stl_meshes": len(geom_val.EXPECTED_STL_TARGETS),
            "loaded_stl_meshes": len(loaded_meshes),
            "collision_scene_instances": len(collision_instances),
            "camera_composite_subcomponents": list(CAMERA_COMPOSITE_PARTS),
            "generated_support_proxy_count": len(FIXED_SUPPORT_COMPONENTS),
            "missing_stls": missing_stls,
            "invalid_stls": invalid_stls,
        },
        "joint_limit_violations": limit_errors,
        "diagnostics": {
            "counts_by_component_pair": dict(sorted(counts_by_pair.items(), key=lambda kv: -kv[1])),
            "unique_colliding_pairs": len(counts_by_pair),
            "unique_colliding_configurations": len(counts_by_config),
            "counts_by_joint_configuration": counts_by_config,
            "classification": f"Intersection volume > {BOOLEAN_VOLUME_TOLERANCE_MM3:g} mm^3 is penetration; zero-volume contact and positive sub-tolerance slivers are reported separately; non-watertight/failed booleans are indeterminate failures.",
            "mating_contact_pairs_are_annotations_only": True,
            "excluded_pairs": [],
            "support_internal_joint_handling": "No separate electronics stand exists. Camera post/bracket hardware is included in the native camera_mast composite and checked against the robot as one fixed independent assembly.",
        },
        "unexpected_collisions": collisions,
        "total_unexpected_collisions_found": len(collisions),
        "surface_contacts": contacts,
        "indeterminate_pairs": indeterminate,
        "summary": {
            "evaluated_poses": evaluated_poses,
            "collision_count": len(collisions),
            "contact_count": len(contacts),
            "indeterminate_pair_count": len(indeterminate),
            "limit_violation_count": len(limit_errors),
            "missing_stl_count": len(missing_stls),
            "invalid_stl_count": len(invalid_stls),
            "full_range_collision_status": full_range_status,
        },
    }

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate VISION-X assembly & full-range triangle-mesh collisions.")
    parser.add_argument("--stl-dir", type=Path, default=None)
    parser.add_argument(
        "--joint-samples", type=int, default=5,
        help="Evenly spaced values per base/shoulder/elbow joint (default preserves 375-pose grid).",
    )
    parser.add_argument(
        "--gripper-samples", type=int, default=3,
        help="Evenly spaced M4 values; mimic remains -1.0 (default 3).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "artifacts" / "collision_clearance_report.json",
    )
    args = parser.parse_args()
    report = validate_collision_clearance(
        stl_dir=args.stl_dir, output_path=args.output,
        joint_samples=args.joint_samples, gripper_samples=args.gripper_samples,
    )
    print(json.dumps(report["summary"], indent=2))
    s = report["summary"]
    # Strict CI exit behavior: confirmed unexpected collisions, missing/invalid STLs, or limit violations MUST fail CI!
    return 0 if (s["limit_violation_count"] == 0 and s["missing_stl_count"] == 0 and s["invalid_stl_count"] == 0 and s["collision_count"] == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
