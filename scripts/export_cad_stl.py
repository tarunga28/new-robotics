#!/usr/bin/env python3
"""Reproducible OpenSCAD STL export script for VISION-X 3D-printable components."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from validate_cad_geometry import find_openscad_cli

REPO_ROOT = Path(__file__).resolve().parent.parent
PRINT_CFG_PATH = REPO_ROOT / "robot" / "config" / "3d_printing.yaml"
OUTPUT_DIR = REPO_ROOT / "robot" / "meshes" / "printed"
MODULE_EXPORTS = {
    "electronics_enclosure_lid": "electronics_enclosure_lid",
    "camera_mast_lower": "camera_mast_lower",
    "camera_mast_upper": "camera_mast_upper",
    # Composite assembly STL retained for collision and visual verification;
    # the foot and printed clamps remain separate fabrication targets.
    "camera_mast": "camera_mast",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Export VISION-X OpenSCAD components to STL.")
    parser.add_argument(
        "--allow-provisional",
        action="store_true",
        help="Allow exporting STLs even when fabrication_ready is false.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Export destination (defaults to robot/meshes/printed).",
    )
    args = parser.parse_args()

    with PRINT_CFG_PATH.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    if not cfg.get("metadata", {}).get("fabrication_ready", False) and not args.allow_provisional:
        print(
            "Refusing to export fabrication STLs: fabrication_ready is false in robot/config/3d_printing.yaml. "
            "Verify physical dimensions first or pass --allow-provisional for preview meshes.",
            file=sys.stderr,
        )
        return 2

    openscad_bin = find_openscad_cli()
    if openscad_bin is None:
        print(
            "OpenSCAD CLI ('openscad') is not installed in this environment. "
            "Install OpenSCAD and rerun this script to generate STL files.",
            file=sys.stderr,
        )
        return 3

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    components = list(cfg.get("printable_components", []))
    components.extend(
        reference
        for reference in cfg.get("assembly_reference_components", [])
        if reference.get("export_for_collision_validation")
    )
    for comp in components:
        cid = comp["id"]
        src = REPO_ROOT / comp["cad_file"]
        dst = output_dir / f"{cid}.stl"
        wrapper = None
        if cid in MODULE_EXPORTS:
            wrapper = output_dir / f"_{cid}_export.scad"
            wrapper.write_text(f'use <{src.resolve().as_posix()}>\n{MODULE_EXPORTS[cid]}();\n', encoding="utf-8")
            src = wrapper
        try:
            subprocess.run([openscad_bin, "-o", str(dst), str(src)], check=True)
        finally:
            if wrapper is not None:
                wrapper.unlink(missing_ok=True)
        try:
            display_path = dst.relative_to(REPO_ROOT)
        except ValueError:
            display_path = dst
        print(f"Exported {display_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
