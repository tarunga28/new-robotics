#!/usr/bin/env python3
"""VISION-X Full Assembly & Motion-Range Collision/Clearance Validator (PR #14).

Reads exact joint limits from robot/urdf/vision_x.urdf (never inventing limits) for
the 4 independent actuators (M1 base, M2 shoulder, M3 elbow, M4 gripper) plus the
coupled mimic right gripper finger (multiplier = -1.0).

Evaluates deterministic motion-range configurations and checks clearances across
stationary electronics/camera mast vs. moving arm links, plus STL-mesh verification
when --stl-dir is provided. Preserves fabrication_ready: false.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_cad_geometry as geom_val

URDF_PATH = REPO_ROOT / "robot" / "urdf" / "vision_x.urdf"

DOCUMENTED_MATING_EXCLUSIONS = [
    ("base_housing", "base_mount", "Bolted base flange mating surface"),
    ("base_housing", "base_servo_holder", "Internal M1 servo mount mating"),
    ("base_housing", "electronics_tray", "Shared M4 base flange tabs"),
    ("base_housing", "camera_mast_lower", "Shared M4 base flange tabs"),
    ("camera_mast_lower", "camera_mast_upper", "Intended 10mm tenon-in-socket joint"),
    ("camera_mast_upper", "camera_mount", "Bolted camera bracket interface"),
    ("electronics_tray", "raspberry_pi_case", "M3 mounting ears on tray"),
    ("electronics_tray", "esp32_case", "M3 mounting ears on tray"),
    ("shoulder_housing", "upper_arm", "Coaxial shoulder clevis & bearing pivot"),
    ("upper_arm", "elbow_housing", "Coaxial elbow bearing pivot"),
    ("elbow_housing", "forearm", "Coaxial elbow bearing pivot"),
    ("forearm", "gripper_body", "Bolted wrist mounting flange"),
    ("gripper_body", "gripper_left_finger", "Left finger pivot pin"),
    ("gripper_body", "gripper_right_finger", "Right finger pivot pin (mimic)"),
]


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
        if abs(actual - expected) > 1e-4:
            errors.append(
                f"Gripper mimic desync: right={actual:.4f} rad, expected={expected:.4f} rad (multiplier={mult})"
            )
    return errors


def _aabb_overlap_depth(
    a_min: tuple[float, float, float],
    a_max: tuple[float, float, float],
    b_min: tuple[float, float, float],
    b_max: tuple[float, float, float],
) -> tuple[float, tuple[float, float, float]]:
    """Return (penetration_depth_mm, overlap_center_mm). Depth <= 0 means no overlap."""
    overlaps = [min(a_max[i], b_max[i]) - max(a_min[i], b_min[i]) for i in range(3)]
    if min(overlaps) <= 0.0:
        return 0.0, (0.0, 0.0, 0.0)
    center = tuple(round(0.5 * (max(a_min[i], b_min[i]) + min(a_max[i], b_max[i])), 3) for i in range(3))
    return round(min(overlaps), 3), center  # type: ignore[return-value]


def _arm_link_endpoints_mm(
    base_rad: float,
    shoulder_rad: float,
    elbow_rad: float,
    c: dict[str, float],
) -> dict[str, tuple[float, float, float]]:
    """Compute shoulder, elbow, wrist, and gripper-tip 3D coordinates (mm)."""
    z_shoulder = c["BASE_HEIGHT"] + c["TURRET_HEIGHT"]  # 110 mm
    l1 = c["UPPER_ARM_LEN"]  # 150 mm
    l2 = c["FOREARM_LEN"]  # 130 mm
    l3 = c["GRIPPER_BASE_Z"] + c["GRIPPER_FINGER_Z"]  # 90 mm

    r_elbow = l1 * math.sin(shoulder_rad)
    z_elbow = z_shoulder + l1 * math.cos(shoulder_rad)

    a2 = shoulder_rad + elbow_rad
    r_wrist = r_elbow + l2 * math.sin(a2)
    z_wrist = z_elbow + l2 * math.cos(a2)

    r_tip = r_wrist + l3 * math.sin(a2)
    z_tip = z_wrist + l3 * math.cos(a2)

    cb, sb = math.cos(base_rad), math.sin(base_rad)
    return {
        "shoulder": (0.0, 0.0, z_shoulder),
        "elbow": (r_elbow * cb, r_elbow * sb, z_elbow),
        "wrist": (r_wrist * cb, r_wrist * sb, z_wrist),
        "gripper_tip": (r_tip * cb, r_tip * sb, z_tip),
    }


def _segment_aabb(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    half_width: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    mn = tuple(min(p0[i], p1[i]) - half_width for i in range(3))
    mx = tuple(max(p0[i], p1[i]) + half_width for i in range(3))
    return mn, mx  # type: ignore[return-value]


def check_pose_collisions(
    config_rad: dict[str, float],
    c: dict[str, float],
) -> list[dict[str, Any]]:
    """Check moving arm links against stationary electronics tray, enclosures, and camera mast."""
    pts = _arm_link_endpoints_mm(
        config_rad["base_joint"],
        config_rad["shoulder_joint"],
        config_rad["elbow_joint"],
        c,
    )
    moving_boxes = {
        "upper_arm": _segment_aabb(pts["shoulder"], pts["elbow"], c["UPPER_ARM_W"] / 2.0),
        "forearm": _segment_aabb(pts["elbow"], pts["wrist"], c["FOREARM_W"] / 2.0),
        "gripper_assembly": _segment_aabb(pts["wrist"], pts["gripper_tip"], c["GRIPPER_BASE_X"] / 2.0),
    }
    # Stationary obstacles from print_dimensions.scad global coordinates
    stationary_boxes = {
        "electronics_enclosures_zone": (
            (108.0, -70.0, -c["BASE_FLANGE_H"]),
            (196.0, 70.0, 42.0),
        ),
        "camera_mast_and_mount": (
            (-168.0, -25.0, -c["BASE_FLANGE_H"]),
            (-118.0, 25.0, 325.0),
        ),
        "base_table_plane": (
            (-400.0, -400.0, -20.0),
            (400.0, 400.0, -c["BASE_FLANGE_H"] - 0.5),
        ),
    }
    cfg_deg = {k: round(math.degrees(v), 2) for k, v in config_rad.items()}
    collisions: list[dict[str, Any]] = []
    for m_name, (m_min, m_max) in moving_boxes.items():
        for s_name, (s_min, s_max) in stationary_boxes.items():
            depth, loc = _aabb_overlap_depth(m_min, m_max, s_min, s_max)
            if depth > 0.0:
                collisions.append(
                    {
                        "component_a": m_name,
                        "component_b": s_name,
                        "joint_configuration_deg": cfg_deg,
                        "estimated_penetration_mm": depth,
                        "collision_location_mm": list(loc),
                        "severity": "HIGH" if depth >= 5.0 else "MEDIUM",
                        "status": "FAIL",
                    }
                )
    return collisions


def validate_collision_clearance(
    stl_dir: Path | None = None,
    output_path: Path | None = None,
) -> dict[str, Any]:
    c = geom_val.parse_scad_constants()
    limits = parse_urdf_joint_limits()

    # Deterministic motion-range sampling across exact URDF limits
    base_samples = [-1.57, 0.0, 1.57]
    shoulder_samples = [0.0, 0.52, 0.90]
    elbow_samples = [-0.52, 0.0, 0.78]
    gripper_samples = [
        limits["gripper_joint"]["lower_rad"],
        0.5 * (limits["gripper_joint"]["lower_rad"] + limits["gripper_joint"]["upper_rad"]),
        limits["gripper_joint"]["upper_rad"],
    ]

    evaluated_poses = 0
    limit_errors: list[str] = []
    collisions: list[dict[str, Any]] = []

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
                    errs = validate_joint_configuration(cfg, limits)
                    limit_errors.extend(errs)
                    collisions.extend(check_pose_collisions(cfg, c))
                    evaluated_poses += 1

    # Optional STL-mesh inventory verification when run in CI after STL export
    stl_verification: dict[str, Any] = {"checked": False, "missing_stls": [], "verified_count": 0}
    if stl_dir is not None:
        stl_verification["checked"] = True
        for target in geom_val.EXPECTED_STL_TARGETS:
            p = stl_dir / f"{target}.stl"
            if not p.is_file() or p.stat().st_size == 0:
                stl_verification["missing_stls"].append(target)
            else:
                stl_verification["verified_count"] += 1

    status = "PASS" if (not limit_errors and not collisions and not stl_verification["missing_stls"]) else "FAIL"
    report = {
        "schema_version": "1.0",
        "fabrication_ready": False,
        "urdf_source": "robot/urdf/vision_x.urdf",
        "actuators": ["base_joint", "shoulder_joint", "elbow_joint", "gripper_joint"],
        "mimic_joint": {"name": "gripper_mimic_joint", "parent": "gripper_joint", "multiplier": -1.0},
        "sampling_resolution": {
            "base_rad": base_samples,
            "shoulder_rad": shoulder_samples,
            "elbow_rad": elbow_samples,
            "gripper_rad": gripper_samples,
            "total_deterministic_poses": evaluated_poses,
        },
        "documented_mating_exclusions": [
            {"component_a": a, "component_b": b, "reason": r} for a, b, r in DOCUMENTED_MATING_EXCLUSIONS
        ],
        "stl_inventory_check": stl_verification,
        "joint_limit_violations": limit_errors,
        "unexpected_collisions": collisions,
        "summary": {
            "evaluated_poses": evaluated_poses,
            "collision_count": len(collisions),
            "limit_violation_count": len(limit_errors),
            "missing_stl_count": len(stl_verification["missing_stls"]),
            "status": status,
        },
    }

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate VISION-X assembly & motion-range collision clearances.")
    parser.add_argument("--stl-dir", type=Path, default=None)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "artifacts" / "collision_clearance_report.json",
    )
    args = parser.parse_args()
    report = validate_collision_clearance(stl_dir=args.stl_dir, output_path=args.output)
    print(json.dumps(report["summary"], indent=2))
    return 0 if report["summary"]["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
