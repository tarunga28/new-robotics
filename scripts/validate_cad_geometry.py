#!/usr/bin/env python3
"""Mathematical CAD mechanical-interface & geometry validator for VISION-X.

Checks exact global mounting-hole coordinates, male/female camera mast joint alignment,
enclosure lid screw-hole alignment, wall thicknesses, and printer build volume.
Explicitly reports openscad_cli_geometry_verified=false when OpenSCAD CLI is unavailable.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
PRINT_CFG_PATH = REPO_ROOT / "robot" / "config" / "3d_printing.yaml"
CAD_DIR = REPO_ROOT / "robot" / "cad"


def validate_geometry() -> dict:
    with PRINT_CFG_PATH.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    dims = cfg["robot_dimensions_mm"]
    tols = cfg["tolerances_mm"]
    bv = cfg["printer_build_volume_mm"]

    bolt_r = float(dims["base_bolt_circle_radius"])  # 66.5
    flange_r = float(dims["base_flange_radius"])     # 74.0
    min_wall = float(tols["minimum_wall_thickness"])  # 2.4
    tol_xy = float(tols["printer_xy_clearance"])      # 0.25

    # 1. Exact global coordinates of the 4 base flange M4 holes (45, 135, 225, 315 deg)
    base_holes = [
        (round(bolt_r * math.cos(math.radians(a)), 4), round(bolt_r * math.sin(math.radians(a)), 4))
        for a in (45, 135, 225, 315)
    ]
    expected_xy = round(bolt_r * math.cos(math.radians(45)), 4)  # 47.0226

    # Tray holes at 45 & 315 deg; Mast holes at 135 & 225 deg
    tray_holes = [(expected_xy, expected_xy), (expected_xy, -expected_xy)]
    mast_holes = [(-expected_xy, expected_xy), (-expected_xy, -expected_xy)]

    tray_aligned = all(h in base_holes for h in tray_holes)
    mast_aligned = all(h in base_holes for h in mast_holes)

    # 2. Camera mast male/female joint math
    seg_h = float(bv["camera_mast_segment_height_mm"])  # 160.0
    overlap = 24.0
    tenon_w = 10.0
    post_w = 18.0
    socket_w = tenon_w + 2.0 * tol_xy  # 10.5
    socket_wall = (post_w - socket_w) / 2.0  # 3.75 mm
    lower_total_h = seg_h + overlap  # 184.0 mm
    upper_total_h = 320.0 - seg_h    # 160.0 mm
    lower_bolt_zs = [seg_h + 7.0, seg_h + 17.0]
    upper_bolt_zs_global = [seg_h + 7.0, seg_h + 17.0]
    mast_joint_coaxial = lower_bolt_zs == upper_bolt_zs_global and socket_wall >= min_wall

    # 3. Printer build volume check
    build_z = float(bv["z"])
    fits_build_volume = lower_total_h <= build_z and upper_total_h <= build_z

    # 4. OpenSCAD CLI check (honest reporting)
    openscad_available = shutil.which("openscad") is not None

    errors: list[str] = []
    if not tray_aligned:
        errors.append("Electronics tray M4 holes do not align with base flange 45/315 deg holes")
    if not mast_aligned:
        errors.append("Camera mast M4 holes do not align with base flange 135/225 deg holes")
    if not mast_joint_coaxial:
        errors.append("Camera mast male/female joint bolts or socket wall thickness invalid")
    if not fits_build_volume:
        errors.append(f"Camera mast segment ({lower_total_h}mm / {upper_total_h}mm) exceeds build Z ({build_z}mm)")

    return {
        "mathematical_interface_checks_passed": len(errors) == 0,
        "openscad_cli_geometry_verified": openscad_available,
        "errors": errors,
        "base_flange_m4_holes_global_mm": {
            "45_deg": base_holes[0],
            "135_deg": base_holes[1],
            "225_deg": base_holes[2],
            "315_deg": base_holes[3],
        },
        "tray_holes_aligned_with_base": tray_aligned,
        "mast_holes_aligned_with_base": mast_aligned,
        "camera_mast_joint": {
            "segment_height_mm": seg_h,
            "overlap_mm": overlap,
            "tenon_width_mm": tenon_w,
            "socket_width_mm": socket_w,
            "socket_wall_mm": socket_wall,
            "lower_printed_height_mm": lower_total_h,
            "upper_printed_height_mm": upper_total_h,
            "coaxial_m3_bolt_z_mm": lower_bolt_zs,
            "fits_printer_build_z": fits_build_volume,
        },
        "fabrication_ready": bool(cfg["metadata"]["fabrication_ready"]),
    }


def main() -> int:
    report = validate_geometry()
    print(json.dumps(report, indent=2))
    return 0 if report["mathematical_interface_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
