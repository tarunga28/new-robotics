#!/usr/bin/env python3
"""Local CAD static audit and manufacturing-preparation report for VISION-X."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

from validate_cad_geometry import find_openscad_cli

REPO_ROOT = Path(__file__).resolve().parent.parent
CAD_DIR = REPO_ROOT / "robot" / "cad"
PRINT_CFG_PATH = REPO_ROOT / "robot" / "config" / "3d_printing.yaml"
URDF_PATH = REPO_ROOT / "robot" / "urdf" / "vision_x.urdf"


def extract_defined_constants(print_dims_path: Path) -> set[str]:
    text = print_dims_path.read_text(encoding="utf-8")
    return set(re.findall(r"^\s*([A-Z][A-Z0-9_]+)\s*=", text, flags=re.MULTILINE))


def audit_scad_file(path: Path, defined_constants: set[str]) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    issues: list[str] = []

    if text.count("{") != text.count("}"):
        issues.append(f"Unbalanced curly braces: {{={text.count('{')} }}={text.count('}')}")
    if text.count("(") != text.count(")"):
        issues.append(f"Unbalanced parentheses: (={text.count('(')} )={text.count(')')}")
    if text.count("[") != text.count("]"):
        issues.append(f"Unbalanced square brackets: [={text.count('[')} ]={text.count(']')}")

    includes = re.findall(r"(?:include|use)\s*<([^>]+)>", text)
    for inc in includes:
        resolved = (path.parent / inc).resolve()
        if not resolved.is_file():
            issues.append(f"Broken include/use path: {inc}")

    # Strip single-line comments and check that every ALL_CAPS constant is defined
    code_only = re.sub(r"//.*", "", text)
    local_constants = set(re.findall(r"^\s*([A-Z][A-Z0-9_]+)\s*=", code_only, flags=re.MULTILINE))
    used_constants = set(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", code_only))
    undefined_constants = sorted(used_constants - (defined_constants | local_constants))
    if undefined_constants:
        issues.append(f"Undefined OpenSCAD constants: {undefined_constants}")

    modules = re.findall(r"module\s+([A-Za-z0-9_]+)\s*\(", text)
    return {
        "file": str(path.relative_to(REPO_ROOT)),
        "lines": len(text.splitlines()),
        "includes": includes,
        "modules": modules,
        "undefined_constants": undefined_constants,
        "issues": issues,
        "static_ok": len(issues) == 0,
    }


def main() -> int:
    scad_files = sorted(CAD_DIR.rglob("*.scad"))
    defined_constants = extract_defined_constants(CAD_DIR / "config" / "print_dimensions.scad")
    scad_audits = [audit_scad_file(p, defined_constants) for p in scad_files]

    with PRINT_CFG_PATH.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    openscad_bin = find_openscad_cli()

    # Verify STL export guard without --allow-provisional
    export_guard = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "export_cad_stl.py")],
        capture_output=True,
        text=True,
        check=False,
    )

    dims = cfg["robot_dimensions_mm"]
    hw = cfg["hardware_interfaces_mm"]
    tols = cfg["tolerances_mm"]

    # Geometry / clearance / alignment checks
    geometry_findings: list[str] = []
    flange_r = float(dims["base_flange_radius"])
    bolt_r = float(dims["base_bolt_circle_radius"])
    m4_d = float(hw["fasteners"]["m4_clearance_diameter"])
    radial_wall_mm = round(flange_r - (bolt_r + m4_d / 2.0), 4)
    min_wall_mm = float(tols["minimum_wall_thickness"])
    if radial_wall_mm < min_wall_mm:
        geometry_findings.append(
            f"ERROR: Base flange outer radial wall ({radial_wall_mm}mm) < minimum_wall_thickness ({min_wall_mm}mm)"
        )
    if hw["bearing_main"]["outer_diameter"] + tols["bearing_seat_clearance"] >= dims["turret_radius"] * 2:
        geometry_findings.append("Bearing seat exceeds turret diameter")
    if hw["servo_standard"]["body_width"] + tols["printer_xy_clearance"] >= dims["upper_arm_width"]:
        geometry_findings.append("Standard servo width exceeds upper_arm_width")
    geometry_findings.append(
        "PROVISIONAL_CHECK: elbow_housing.scad M3 servo body/flange/horn/shaft-centre parameters "
        "(SERVO_STD_L, SERVO_STD_W, SERVO_STD_H, SERVO_STD_FLANGE, SERVO_STD_HOLE_X/Y/D, "
        "SERVO_M3_HORN_OFFSET_Y, SERVO_M3_SHAFT_CENTER_Z) remain UNVERIFIED pending physical servo measurement."
    )

    render_commands = {
        "full_assembly_png": "openscad --autocenter --viewall --imgsize=1600,1200 -o robot/meshes/printed/preview_assembly.png robot/cad/assembly/vision_x_assembly.scad",
        "individual_png": {
            comp["id"]: f"openscad --autocenter --viewall --imgsize=1200,900 -o robot/meshes/printed/preview_{comp['id']}.png {comp['cad_file']}"
            for comp in cfg["printable_components"]
        },
        "stl_export_manufacturing": "python3 scripts/export_cad_stl.py",
    }

    component_dimensions = [
        {
            "id": comp["id"],
            "cad_file": comp["cad_file"],
            "urdf_link": comp["urdf_link"],
            "material": comp["material"],
            "status": comp["status"],
        }
        for comp in cfg["printable_components"]
    ]

    report = {
        "scad_file_count": len(scad_files),
        "all_scad_static_ok": all(a["static_ok"] for a in scad_audits),
        "openscad_installed": openscad_bin is not None,
        "assembly_rendered": False,
        "individual_components_rendered": 0,
        "visual_previews_generated": 0,
        "base_flange_verification": {
            "base_flange_radius_mm": flange_r,
            "bolt_circle_radius_mm": bolt_r,
            "m4_clearance_diameter_mm": m4_d,
            "outer_radial_wall_mm": radial_wall_mm,
            "minimum_wall_thickness_mm": min_wall_mm,
            "radial_wall_ok": radial_wall_mm >= min_wall_mm,
        },
        "stl_export_guard_returncode": export_guard.returncode,
        "stl_export_blocked_as_expected": export_guard.returncode == 2,
        "fabrication_ready": cfg["metadata"]["fabrication_ready"],
        "geometry_findings": geometry_findings,
        "render_commands": render_commands,
        "component_dimensions_summary": component_dimensions,
        "scad_audits": scad_audits,
    }
    print(json.dumps(report, indent=2))
    return 0 if report["all_scad_static_ok"] and report["stl_export_blocked_as_expected"] and radial_wall_mm >= min_wall_mm else 1


if __name__ == "__main__":
    sys.exit(main())
