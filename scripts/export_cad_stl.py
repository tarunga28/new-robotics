#!/usr/bin/env python3
"""Reproducible OpenSCAD STL export script for VISION-X 3D-printable components."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
PRINT_CFG_PATH = REPO_ROOT / "robot" / "config" / "3d_printing.yaml"
OUTPUT_DIR = REPO_ROOT / "robot" / "meshes" / "printed"


def main() -> int:
    parser = argparse.ArgumentParser(description="Export VISION-X OpenSCAD components to STL.")
    parser.add_argument(
        "--allow-provisional",
        action="store_true",
        help="Allow exporting STLs even when fabrication_ready is false.",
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

    openscad_bin = shutil.which("openscad")
    if openscad_bin is None:
        print(
            "OpenSCAD CLI ('openscad') is not installed in this environment. "
            "Install OpenSCAD and rerun this script to generate STL files.",
            file=sys.stderr,
        )
        return 3

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for comp in cfg.get("printable_components", []):
        cid = comp["id"]
        src = REPO_ROOT / comp["cad_file"]
        dst = OUTPUT_DIR / f"{cid}.stl"
        subprocess.run([openscad_bin, "-o", str(dst), str(src)], check=True)
        print(f"Exported {dst.relative_to(REPO_ROOT)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
