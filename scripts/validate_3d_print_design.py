#!/usr/bin/env python3
"""Automated validator for VISION-X 3D-printable robot design, CAD, URDF, MJCF, and BOM."""

from __future__ import annotations

import json
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import yaml

from validate_cad_geometry import find_openscad_cli

REPO_ROOT = Path(__file__).resolve().parent.parent
PRINT_CFG_PATH = REPO_ROOT / "robot" / "config" / "3d_printing.yaml"
BOM_PATH = REPO_ROOT / "robot" / "config" / "manufacturing_bom.yaml"
URDF_PATH = REPO_ROOT / "robot" / "urdf" / "vision_x.urdf"
MJCF_PATH = REPO_ROOT / "robot" / "mujoco" / "vision_x.xml"
CAD_DIR = REPO_ROOT / "robot" / "cad"
PRINTED_MESH_DIR = REPO_ROOT / "robot" / "meshes" / "printed"

ALLOWED_BOM_METHODS = {"3D_PRINT", "PURCHASE_ELECTRONICS", "PURCHASE_METAL_HARDWARE", "OPTIONAL"}


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping in {path}")
    return data


def compute_provisional_static_moments(cfg: dict[str, Any]) -> dict[str, Any]:
    """Compute worst-case horizontal static gravity moments (N*m) from provisional URDF masses."""
    dims = cfg["robot_dimensions_mm"]
    sv = cfg["structural_validation"]
    g = float(sv["gravity_mps2"])
    m = sv["provisional_urdf_masses_kg"]

    l_upper = dims["upper_arm_length"] / 1000.0
    l_fore = dims["forearm_length"] / 1000.0
    l_grip = dims["gripper_base_z"] / 1000.0
    l_fing = dims["gripper_finger_z"] / 1000.0

    m_upper = float(m["upper_arm_link"])
    m_fore = float(m["forearm_link"])
    m_grip = float(m["gripper_base_link"])
    m_fings = float(m["gripper_left_finger_link"]) + float(m["gripper_right_finger_link"])

    # Worst-case horizontal extension (0 payload — payload is TBD)
    elbow_moment_nm = g * (
        m_fore * (l_fore / 2.0)
        + m_grip * (l_fore + l_grip / 2.0)
        + m_fings * (l_fore + l_grip + l_fing / 2.0)
    )
    shoulder_moment_nm = g * (
        m_upper * (l_upper / 2.0)
        + m_fore * (l_upper + l_fore / 2.0)
        + m_grip * (l_upper + l_fore + l_grip / 2.0)
        + m_fings * (l_upper + l_fore + l_grip + l_fing / 2.0)
    )
    return {
        "status": sv.get("status", "INCOMPLETE"),
        "payload_kg_assumed": 0.0,
        "payload_rating_kg": sv.get("payload_rating_kg", "TBD"),
        "shoulder_static_gravity_moment_nm_no_payload": round(shoulder_moment_nm, 4),
        "elbow_static_gravity_moment_nm_no_payload": round(elbow_moment_nm, 4),
        "missing_inputs": list(sv.get("missing_inputs", [])),
    }


def validate_all(
    print_cfg_path: Path = PRINT_CFG_PATH,
    bom_path: Path = BOM_PATH,
    urdf_path: Path = URDF_PATH,
    mjcf_path: Path = MJCF_PATH,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    cfg = load_yaml(print_cfg_path)
    bom = load_yaml(bom_path)

    # 1. Four-actuator architecture check
    meta = cfg.get("metadata", {})
    actuators = meta.get("actuators", [])
    if meta.get("actuator_count") != 4 or len(actuators) != 4:
        errors.append(f"Expected exactly 4 actuators, got {meta.get('actuator_count')} / {len(actuators)}")

    # 2. Positive dimensions & minimum wall thickness
    dims = cfg.get("robot_dimensions_mm", {})
    tols = cfg.get("tolerances_mm", {})
    min_wall = float(tols.get("minimum_wall_thickness", 2.0))
    for k, v in dims.items():
        if not isinstance(v, (int, float)) or v <= 0:
            errors.append(f"Dimension robot_dimensions_mm.{k} must be positive, got {v!r}")
    if float(dims.get("structural_wall_thickness", 0)) < min_wall:
        errors.append("structural_wall_thickness is below minimum_wall_thickness")
    if float(dims.get("enclosure_wall_thickness", 0)) < min_wall:
        errors.append("enclosure_wall_thickness is below minimum_wall_thickness")

    # 3. Hardware interface fits (bearing, shaft, servo, fasteners)
    hw = cfg.get("hardware_interfaces_mm", {})
    unverified_interfaces: list[str] = []
    for name, spec in hw.items():
        if isinstance(spec, dict):
            if spec.get("status") == "UNVERIFIED":
                unverified_interfaces.append(name)
            for sub_name, sub_val in spec.items():
                if isinstance(sub_val, dict) and sub_val.get("status") == "UNVERIFIED":
                    unverified_interfaces.append(f"{name}.{sub_name}")

    bearing = hw.get("bearing_main", {})
    shaft = hw.get("shaft_main", {})
    if bearing.get("outer_diameter", 0) <= bearing.get("inner_diameter", 0):
        errors.append("bearing_main outer_diameter must exceed inner_diameter")
    if abs(float(bearing.get("inner_diameter", 0)) - float(shaft.get("diameter", -1))) > 0.5:
        errors.append("shaft_main diameter does not match bearing_main inner_diameter")

    servo_std = hw.get("servo_standard", {})
    if float(servo_std.get("mounting_hole_diameter", 0)) <= 0:
        errors.append("servo_standard mounting_hole_diameter must be positive")
    if float(servo_std.get("flange_length", 0)) <= float(servo_std.get("body_length", 0)):
        errors.append("servo_standard flange_length must exceed body_length")

    fasteners = hw.get("fasteners", {})
    if float(fasteners.get("m3_clearance_diameter", 0)) <= 3.0:
        errors.append("m3_clearance_diameter must exceed 3.0 mm")
    if float(fasteners.get("m4_clearance_diameter", 0)) <= 4.0:
        errors.append("m4_clearance_diameter must exceed 4.0 mm")

    # 4. Fabrication readiness honesty enforcement
    if unverified_interfaces and meta.get("fabrication_ready") is True:
        errors.append("fabrication_ready cannot be true while UNVERIFIED hardware interfaces exist")

    # 5. Material profiles & printable components + CAD source existence
    materials = set(cfg.get("material_profiles", {}).keys())
    components = cfg.get("printable_components", [])
    if not components:
        errors.append("No printable_components defined")
    for comp in components:
        cid = comp.get("id", "<unknown>")
        mat = comp.get("material")
        if mat not in materials:
            errors.append(f"Component {cid} references unknown material {mat!r}")
        cad_rel = comp.get("cad_file")
        cad_path = REPO_ROOT / cad_rel if cad_rel else None
        if not cad_path or not cad_path.is_file():
            errors.append(f"Missing CAD file for {cid}: {cad_rel}")
        else:
            txt = cad_path.read_text(encoding="utf-8")
            if "print_dimensions.scad" not in txt:
                errors.append(f"CAD file {cad_rel} does not include shared print_dimensions.scad")

    assembly_scad = CAD_DIR / "assembly" / "vision_x_assembly.scad"
    if not assembly_scad.is_file():
        errors.append("Missing robot/cad/assembly/vision_x_assembly.scad")

    # 6. URDF & MJCF consistency
    urdf_root = ET.parse(urdf_path).getroot()
    urdf_joints = {j.attrib["name"]: j for j in urdf_root.findall("joint")}
    for expected_joint in ("base_joint", "shoulder_joint", "elbow_joint", "gripper_joint", "gripper_mimic_joint"):
        if expected_joint not in urdf_joints:
            errors.append(f"URDF missing expected joint {expected_joint}")
    for link in urdf_root.findall("link"):
        inertial = link.find("inertial")
        if inertial is None or inertial.find("mass") is None:
            errors.append(f"URDF link {link.attrib['name']} missing inertial/mass")
        else:
            mass_val = float(inertial.find("mass").attrib["value"])
            if mass_val <= 0:
                errors.append(f"URDF link {link.attrib['name']} mass must be positive")

    mjcf_root = ET.parse(mjcf_path).getroot()
    mjcf_actuators = mjcf_root.findall("./actuator/position")
    if len(mjcf_actuators) != 4:
        errors.append(f"MJCF must have exactly 4 position actuators, found {len(mjcf_actuators)}")

    # 7. BOM completeness
    bom_items = bom.get("components", [])
    if not bom_items:
        errors.append("manufacturing_bom.yaml has no components")
    seen_ids: set[str] = set()
    method_counts: dict[str, int] = {m: 0 for m in ALLOWED_BOM_METHODS}
    for item in bom_items:
        pid = item.get("part_id")
        method = item.get("manufacturing_method")
        if not pid or pid in seen_ids:
            errors.append(f"Duplicate or missing BOM part_id: {pid!r}")
        seen_ids.add(str(pid))
        if method not in ALLOWED_BOM_METHODS:
            errors.append(f"Invalid BOM manufacturing_method for {pid}: {method!r}")
        else:
            method_counts[method] += 1

    # 8. STL / CAD tooling status
    stl_files = sorted(p.name for p in PRINTED_MESH_DIR.glob("*.stl")) if PRINTED_MESH_DIR.is_dir() else []
    openscad_available = find_openscad_cli() is not None
    if not openscad_available:
        warnings.append("OpenSCAD CLI not installed; CAD rendering and STL export not executed.")
    if not stl_files:
        warnings.append("No exported STL files present in robot/meshes/printed/ (awaiting OpenSCAD + verified dimensions).")

    structural = compute_provisional_static_moments(cfg)

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "fabrication_ready": bool(meta.get("fabrication_ready", False)),
        "openscad_available": openscad_available,
        "printable_component_count": len(components),
        "bom_counts": method_counts,
        "exported_stl_count": len(stl_files),
        "unverified_interfaces": unverified_interfaces,
        "structural_summary": structural,
    }


def main() -> int:
    report = validate_all()
    print(json.dumps(report, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
