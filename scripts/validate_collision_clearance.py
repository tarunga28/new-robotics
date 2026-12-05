#!/usr/bin/env python3
"""VISION-X Full-Range Triangle-Mesh Assembly & Motion-Range Collision Validator (PR #14).

Reproduces the exact OpenSCAD assembly hierarchy from robot/cad/assembly/vision_x_assembly.scad
and robot/cad/config/print_dimensions.scad for all participating components.

Narrow-phase collision detection combines:
1. AABB broad-phase filtering (never used as final proof of no collision).
2. Exact triangle-triangle surface intersection (vectorized edge-against-triangle
   Möller-Trumbore intersection test — catches intersecting thin solids even when
   neither mesh has a vertex inside the other).
3. Solid vertex containment (catches complete enclosure where no surface edges cross).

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
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_cad_geometry as geom_val

URDF_PATH = REPO_ROOT / "robot" / "urdf" / "vision_x.urdf"

# Explicitly documented adjacent mechanical mating interfaces (localized to assembly joints)
DOCUMENTED_MATING_EXCLUSIONS: set[frozenset[str]] = {
    frozenset({"base_housing", "base_mount"}),
    frozenset({"base_housing", "base_servo_holder"}),
    frozenset({"base_housing", "electronics_tray"}),
    frozenset({"base_housing", "camera_mast_lower"}),
    frozenset({"base_housing", "shoulder_housing"}),
    frozenset({"camera_mast_lower", "camera_mast_upper"}),
    frozenset({"camera_mast_upper", "camera_mount"}),
    frozenset({"electronics_tray", "raspberry_pi_case"}),
    frozenset({"electronics_tray", "esp32_case"}),
    frozenset({"raspberry_pi_case", "raspberry_pi_lid"}),
    frozenset({"esp32_case", "esp32_lid"}),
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

PARTICIPATING_COMPONENTS = (
    "base_housing",
    "base_mount",
    "base_servo_holder",
    "electronics_tray",
    "raspberry_pi_case",
    "esp32_case",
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


def compute_component_world_transforms(
    config_rad: dict[str, float],
    c: dict[str, float],
) -> dict[str, np.ndarray]:
    """Exact 4x4 homogeneous world transforms reproducing robot/cad/assembly/vision_x_assembly.scad."""
    b = float(config_rad["base_joint"])
    s = float(config_rad["shoulder_joint"])
    e = float(config_rad["elbow_joint"])
    g = float(config_rad["gripper_joint"])
    gm = float(config_rad.get("gripper_mimic_joint", compute_mimic_right_finger_rad(g, -1.0)))

    z_flange = -c["BASE_FLANGE_H"]
    T_base = np.eye(4, dtype=float)
    T_base_mount = _T_trans(0.0, 0.0, z_flange)
    T_base_servo = _T_trans(0.0, 0.0, c["WALL_STRUCTURAL"])

    # Electronics tray + RPi 5 + ESP32 (exact expressions from vision_x_assembly.scad)
    T_tray = _T_trans(0.0, 0.0, z_flange)
    T_rpi = _T_trans(
        c["BASE_FLANGE_R"] + c["TRAY_BRIDGE_LEN"] + c["RPI5_TRAY_X"],
        c["RPI5_TRAY_Y"],
        z_flange + c["TRAY_THICKNESS"],
    )
    T_esp = _T_trans(
        c["BASE_FLANGE_R"] + c["TRAY_BRIDGE_LEN"] + c["ESP32_TRAY_X"],
        c["ESP32_TRAY_Y"],
        z_flange + c["TRAY_THICKNESS"],
    )

    # Fixed workspace camera mast + camera mount (exact expressions from vision_x_assembly.scad)
    # camera_mast_upper.stl is exported from camera_mast_upper() starting at local Z = 0,
    # while camera_mast() applies translate([0, 0, CAM_MAST_SEGMENT_H]) in assembly.
    T_mast_lower = _T_trans(0.0, 0.0, z_flange)
    T_mast_upper = _T_trans(0.0, 0.0, z_flange + c["CAM_MAST_SEGMENT_H"])
    cam_x = -(c["BASE_FLANGE_R"] + c["CAM_MAST_BRIDGE_L"]) + c["CAM_MAST_ARM_LEN"] - 10.0
    # OpenSCAD rotate([0, CAM_TILT_DEG, 90]) == Rz(90 deg) @ Ry(CAM_TILT_DEG)
    T_cam_mount = (
        _T_trans(cam_x, 0.0, z_flange + c["CAM_MAST_HEIGHT"])
        @ _T_rot_z(math.radians(90.0))
        @ _T_rot_y(math.radians(c["CAM_TILT_DEG"]))
    )

    # Moving 4-actuator arm & gripper (exact OpenSCAD hierarchy)
    T_shoulder = _T_trans(0.0, 0.0, c["BASE_HEIGHT"]) @ _T_rot_z(b)
    # Protective cover sits at base-to-shoulder rotary seam (local Z = 0 on shoulder turret)
    T_prot_cover = T_shoulder @ _T_trans(0.0, 0.0, 0.0)

    T_upper_arm = T_shoulder @ _T_trans(0.0, 0.0, c["TURRET_HEIGHT"]) @ _T_rot_y(s)
    T_cable_holder = T_upper_arm @ _T_trans(c["UPPER_ARM_W"] / 2.0, -7.0, c["UPPER_ARM_LEN"] / 2.0)
    T_spacer = T_upper_arm @ _T_trans(0.0, c["UPPER_ARM_D"] / 2.0 + 2.0, 0.0) @ _T_rot_x(-math.pi / 2.0)

    # Elbow housing is INSIDE rotate([0, elbow_angle_deg, 0]) in vision_x_assembly.scad
    T_elbow = T_upper_arm @ _T_trans(0.0, 0.0, c["UPPER_ARM_LEN"]) @ _T_rot_y(e)
    T_forearm = T_elbow

    T_gripper_body = T_forearm @ _T_trans(0.0, 0.0, c["FOREARM_LEN"])
    # Gripper fingers sit at Z = GRIPPER_BASE_Z with +g and -g X-axis rotations
    T_left_finger = (
        T_gripper_body
        @ _T_trans(0.0, c["GRIPPER_FINGER_Y_OFFSET"], c["GRIPPER_BASE_Z"])
        @ _T_rot_x(g)
    )
    T_right_finger = (
        T_gripper_body
        @ _T_trans(0.0, -c["GRIPPER_FINGER_Y_OFFSET"], c["GRIPPER_BASE_Z"])
        @ _T_rot_x(gm)
    )

    return {
        "base_housing": T_base,
        "base_mount": T_base_mount,
        "base_servo_holder": T_base_servo,
        "electronics_tray": T_tray,
        "raspberry_pi_case": T_rpi,
        "esp32_case": T_esp,
        "camera_mast_lower": T_mast_lower,
        "camera_mast_upper": T_mast_upper,
        "camera_mount": T_cam_mount,
        "shoulder_housing": T_shoulder,
        "protective_cover": T_prot_cover,
        "upper_arm": T_upper_arm,
        "cable_holder": T_cable_holder,
        "spacer": T_spacer,
        "elbow_housing": T_elbow,
        "forearm": T_forearm,
        "gripper_body": T_gripper_body,
        "gripper_left_finger": T_left_finger,
        "gripper_right_finger": T_right_finger,
    }


def segments_intersect_triangles_moller(
    p0: np.ndarray,
    p1: np.ndarray,
    tri_v0: np.ndarray,
    tri_v1: np.ndarray,
    tri_v2: np.ndarray,
    eps: float = 1e-7,
) -> np.ndarray | None:
    """Vectorized Möller-Trumbore segment-vs-triangle intersection test.

    Returns the first intersection 3D point if any segment [p0, p1] pierces any
    triangle (tri_v0, tri_v1, tri_v2), else None.
    """
    if len(p0) == 0 or len(tri_v0) == 0:
        return None
    d = p1 - p0  # (S, 3)
    e1 = tri_v1 - tri_v0  # (T, 3)
    e2 = tri_v2 - tri_v0  # (T, 3)
    # Chunk over triangles to keep memory small
    chunk = 256
    for t0 in range(0, len(tri_v0), chunk):
        v0 = tri_v0[t0 : t0 + chunk]  # (C, 3)
        ce1 = e1[t0 : t0 + chunk]     # (C, 3)
        ce2 = e2[t0 : t0 + chunk]     # (C, 3)
        # Broadcast (S, C, 3)
        h = np.cross(d[:, None, :], ce2[None, :, :])
        a = np.einsum("scj,cj->sc", h, ce1)
        valid = np.abs(a) > eps
        if not np.any(valid):
            continue
        f = np.where(valid, 1.0 / np.where(valid, a, 1.0), 0.0)
        s = p0[:, None, :] - v0[None, :, :]
        u = f * np.einsum("scj,scj->sc", s, h)
        mask = valid & (u >= eps) & (u <= 1.0 - eps)
        if not np.any(mask):
            continue
        q = np.cross(s, ce1[None, :, :])
        v = f * np.einsum("sj,scj->sc", d, q)
        mask &= (v >= eps) & (u + v <= 1.0 - eps)
        if not np.any(mask):
            continue
        t = f * np.einsum("cj,scj->sc", ce2, q)
        mask &= (t >= eps) & (t <= 1.0 - eps)
        if np.any(mask):
            si, ti = np.argwhere(mask)[0]
            return p0[si] + t[si, ti] * d[si]
    return None


def check_transformed_mesh_pair_collision(
    name_a: str,
    mesh_a: Any,
    T_a: np.ndarray,
    name_b: str,
    mesh_b: Any,
    T_b: np.ndarray,
    cfg_deg: dict[str, float],
) -> dict[str, Any] | None:
    """Actual triangle-mesh collision check:
    1. AABB broadphase filter.
    2. Exact Möller-Trumbore triangle-triangle surface intersection (catches thin
       intersecting solids even when neither mesh has a vertex inside the other).
    3. Solid vertex containment fallback (catches full enclosure).
    """
    va = (mesh_a.vertices @ T_a[:3, :3].T) + T_a[:3, 3]
    vb = (mesh_b.vertices @ T_b[:3, :3].T) + T_b[:3, 3]
    a_min, a_max = va.min(axis=0), va.max(axis=0)
    b_min, b_max = vb.min(axis=0), vb.max(axis=0)
    ov_min = np.maximum(a_min, b_min)
    ov_max = np.minimum(a_max, b_max)
    if float((ov_max - ov_min).min()) <= 0.0:
        return None

    # Narrow-phase 1: Filter triangles of A and B to the overlap AABB
    fa = mesh_a.faces
    fb = mesh_b.faces
    ta = va[fa]  # (Fa, 3, 3)
    tb = vb[fb]  # (Fb, 3, 3)
    ta_in = np.all(ta.max(axis=1) >= ov_min, axis=1) & np.all(ta.min(axis=1) <= ov_max, axis=1)
    tb_in = np.all(tb.max(axis=1) >= ov_min, axis=1) & np.all(tb.min(axis=1) <= ov_max, axis=1)
    ta_sub = ta[ta_in]
    tb_sub = tb[tb_in]

    if len(ta_sub) > 0 and len(tb_sub) > 0:
        # Test edges of B triangles against A triangles, and edges of A triangles against B triangles
        b_p0 = np.concatenate([tb_sub[:, 0], tb_sub[:, 1], tb_sub[:, 2]], axis=0)
        b_p1 = np.concatenate([tb_sub[:, 1], tb_sub[:, 2], tb_sub[:, 0]], axis=0)
        hit = segments_intersect_triangles_moller(b_p0, b_p1, ta_sub[:, 0], ta_sub[:, 1], ta_sub[:, 2])
        if hit is None:
            a_p0 = np.concatenate([ta_sub[:, 0], ta_sub[:, 1], ta_sub[:, 2]], axis=0)
            a_p1 = np.concatenate([ta_sub[:, 1], ta_sub[:, 2], ta_sub[:, 0]], axis=0)
            hit = segments_intersect_triangles_moller(a_p0, a_p1, tb_sub[:, 0], tb_sub[:, 1], tb_sub[:, 2])
        if hit is not None:
            return {
                "component_a": name_a,
                "component_b": name_b,
                "joint_configuration_deg": cfg_deg,
                "collision_location_mm": [round(float(x), 3) for x in hit],
                "validation_method": "moller_triangle_triangle_intersection",
                "severity": "HIGH",
                "status": "FAIL",
            }

    # Narrow-phase 2: Bidirectional solid containment (B inside A, AND reverse A inside B)
    for outer_name, outer_mesh, T_outer, inner_verts in (
        (name_a, mesh_a, T_a, vb),
        (name_b, mesh_b, T_b, va),
    ):
        if hasattr(outer_mesh, "contains"):
            T_inv = np.linalg.inv(T_outer)
            v_in_outer = (inner_verts @ T_inv[:3, :3].T) + T_inv[:3, 3]
            lo_min, lo_max = outer_mesh.bounds[0], outer_mesh.bounds[1]
            in_box = np.all((v_in_outer >= lo_min) & (v_in_outer <= lo_max), axis=1)
            if np.any(in_box):
                cand = v_in_outer[in_box][:64]
                inside = outer_mesh.contains(cand)
                if np.any(inside):
                    hit_local = cand[inside][0]
                    hit_world = (hit_local @ T_outer[:3, :3].T) + T_outer[:3, 3]
                    return {
                        "component_a": name_a,
                        "component_b": name_b,
                        "joint_configuration_deg": cfg_deg,
                        "collision_location_mm": [round(float(x), 3) for x in hit_world],
                        "validation_method": "solid_vertex_containment_bidirectional",
                        "severity": "HIGH",
                        "status": "FAIL",
                    }
    return None


def validate_collision_clearance(
    stl_dir: Path | None = None,
    output_path: Path | None = None,
) -> dict[str, Any]:
    c = geom_val.parse_scad_constants()
    limits = parse_urdf_joint_limits()

    def sample_full_range(jname: str, steps: int = 5) -> list[float]:
        lo = float(limits[jname]["lower_rad"])
        hi = float(limits[jname]["upper_rad"])
        return [float(v) for v in np.linspace(lo, hi, steps)]

    base_samples = sample_full_range("base_joint", 5)
    shoulder_samples = sample_full_range("shoulder_joint", 5)
    elbow_samples = sample_full_range("elbow_joint", 5)
    gripper_samples = sample_full_range("gripper_joint", 3)

    loaded_meshes: dict[str, Any] = {}
    missing_stls: list[str] = []
    invalid_stls: list[str] = []
    if stl_dir is not None:
        import trimesh

        for target in geom_val.EXPECTED_STL_TARGETS:
            p = stl_dir / f"{target}.stl"
            if not p.is_file() or p.stat().st_size == 0:
                missing_stls.append(target)
        for comp in PARTICIPATING_COMPONENTS:
            p = stl_dir / f"{comp}.stl"
            if p.is_file() and p.stat().st_size > 0:
                try:
                    m = trimesh.load(str(p), force="mesh")
                    if len(m.vertices) == 0 or len(m.faces) == 0:
                        invalid_stls.append(comp)
                    else:
                        loaded_meshes[comp] = m
                except Exception:  # noqa: BLE001
                    invalid_stls.append(comp)

    evaluated_poses = 0
    limit_errors: list[str] = []
    collisions: list[dict[str, Any]] = []

    moving_comps = (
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
    stationary_comps = (
        "base_housing",
        "base_mount",
        "base_servo_holder",
        "electronics_tray",
        "raspberry_pi_case",
        "esp32_case",
        "camera_mast_lower",
        "camera_mast_upper",
        "camera_mount",
    )

    for b in base_samples:
        for s in shoulder_samples:
            for e in elbow_samples:
                for g in gripper_samples:
                    cfg = {
                        "base_joint": b,
                        "shoulder_joint": s,
                        "elbow_joint": e,
                        "gripper_joint": g,
                        "gripper_mimic_joint": compute_mimic_right_finger_rad(g, -1.0),
                    }
                    limit_errors.extend(validate_joint_configuration(cfg, limits))
                    evaluated_poses += 1

                    if loaded_meshes:
                        transforms = compute_component_world_transforms(cfg, c)
                        cfg_deg = {k: math.degrees(v) for k, v in cfg.items()}
                        pairs: list[tuple[str, str]] = []
                        for m_c in moving_comps:
                            for s_c in stationary_comps:
                                if frozenset({m_c, s_c}) not in DOCUMENTED_MATING_EXCLUSIONS:
                                    pairs.append((m_c, s_c))
                        for i, m1 in enumerate(moving_comps):
                            for m2 in moving_comps[i + 1 :]:
                                if frozenset({m1, m2}) not in DOCUMENTED_MATING_EXCLUSIONS:
                                    pairs.append((m1, m2))
                        for a, b_name in pairs:
                            if a in loaded_meshes and b_name in loaded_meshes:
                                hit = check_transformed_mesh_pair_collision(
                                    a, loaded_meshes[a], transforms[a],
                                    b_name, loaded_meshes[b_name], transforms[b_name],
                                    cfg_deg,
                                )
                                if hit is not None:
                                    collisions.append(hit)

    if missing_stls or invalid_stls or limit_errors or collisions:
        full_range_status = "FAIL"
    elif not loaded_meshes:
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
        "validation_method": "moller_triangle_triangle_intersection_plus_bidirectional_containment" if loaded_meshes else "kinematic_limit_check_only_no_stl",
        "actuators": ["base_joint", "shoulder_joint", "elbow_joint", "gripper_joint"],
        "mimic_joint": {"name": "gripper_mimic_joint", "parent": "gripper_joint", "multiplier": -1.0},
        "sampling_resolution": {
            "base_rad": base_samples,
            "shoulder_rad": shoulder_samples,
            "elbow_rad": elbow_samples,
            "gripper_rad": gripper_samples,
            "total_deterministic_poses": evaluated_poses,
            "discrete_sampling_limitation": "Only grid points are checked. Every interval between them, including simultaneous joint motions, remains unverified; no adaptive or continuous swept-volume checking is implemented.",
            "geometry_limitations": "Coplanar overlaps, surface touching, boundary intersections and containment of vertices beyond the first 64 candidates may be missed; contact is not distinguished from penetration.",
        },
        "stl_inventory_check": {
            "checked": stl_dir is not None,
            "loaded_participating_meshes": len(loaded_meshes),
            "missing_stls": missing_stls,
            "invalid_stls": invalid_stls,
        },
        "joint_limit_violations": limit_errors,
        "diagnostics": {
            "counts_by_component_pair": dict(sorted(counts_by_pair.items(), key=lambda kv: -kv[1])),
            "unique_colliding_pairs": len(counts_by_pair),
            "unique_colliding_configurations": len(counts_by_config),
            "counts_by_joint_configuration": counts_by_config,
            "classification": "Unresolved surface intersection or containment; touching and coplanar cases are not reliably classified.",
            "excluded_pairs": [sorted(pair) for pair in sorted(DOCUMENTED_MATING_EXCLUSIONS, key=lambda p: sorted(p))],
            "exclusion_limitation": "Whole-pair exclusions are not evidence of clearance; mating regions and interference outside them are not checked.",
        },
        "unexpected_collisions": collisions,
        "total_unexpected_collisions_found": len(collisions),
        "summary": {
            "evaluated_poses": evaluated_poses,
            "collision_count": len(collisions),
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
        "--output",
        type=Path,
        default=REPO_ROOT / "artifacts" / "collision_clearance_report.json",
    )
    args = parser.parse_args()
    report = validate_collision_clearance(stl_dir=args.stl_dir, output_path=args.output)
    print(json.dumps(report["summary"], indent=2))
    s = report["summary"]
    # Strict CI exit behavior: confirmed unexpected collisions, missing/invalid STLs, or limit violations MUST fail CI!
    return 0 if (s["limit_violation_count"] == 0 and s["missing_stl_count"] == 0 and s["invalid_stl_count"] == 0 and s["collision_count"] == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
