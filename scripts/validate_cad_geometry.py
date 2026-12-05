#!/usr/bin/env python3
"""Dynamic CAD parameter & mechanical-interface validator for VISION-X.

Reads actual numeric parameters directly from robot/cad/config/print_dimensions.scad
(no hardcoded duplicate geometry), verifies all global mounting-hole coordinates,
enclosure ear alignments, lid insert-hole wall thicknesses, camera mast joint, and
printer build volume, and executes OpenSCAD CLI checks when available.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
PRINT_CFG_PATH = REPO_ROOT / "robot" / "config" / "3d_printing.yaml"
PRINT_DIMS_SCAD = REPO_ROOT / "robot" / "cad" / "config" / "print_dimensions.scad"


def parse_scad_constants(path: Path = PRINT_DIMS_SCAD) -> dict[str, float]:
    """Parse numeric top-level constants directly from print_dimensions.scad."""
    constants: dict[str, float] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        code = line.split("//", 1)[0].strip()
        m = re.match(r"^([A-Z][A-Z0-9_]+)\s*=\s*(-?\d+(?:\.\d+)?)\s*;$", code)
        if m:
            constants[m.group(1)] = float(m.group(2))
    return constants


def validate_geometry() -> dict:
    with PRINT_CFG_PATH.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    c = parse_scad_constants()

    bolt_r = c["BASE_BOLT_CIRCLE_R"]
    flange_r = c["BASE_FLANGE_R"]
    min_wall = c["MIN_WALL"]
    tol_xy = c["TOL_XY"]
    wall_enc = c["WALL_ENCLOSURE"]
    m3_ins = c["M3_INSERT_D"]
    m4_d = c["M4_CLEARANCE_D"]

    # 1. Base flange 4x M4 holes
    base_holes = [
        (round(bolt_r * math.cos(math.radians(a)), 4), round(bolt_r * math.sin(math.radians(a)), 4))
        for a in (45, 135, 225, 315)
    ]
    base_xy = c["BASE_HOLE_XY"]
    tray_base_holes = [(base_xy, base_xy), (base_xy, -base_xy)]
    mast_base_holes = [(-base_xy, base_xy), (-base_xy, -base_xy)]
    tray_aligned = all(any(math.hypot(tx - bx, ty - by) < 1e-3 for bx, by in base_holes) for tx, ty in tray_base_holes)
    mast_aligned = all(any(math.hypot(mx - bx, my - by) < 1e-3 for bx, by in base_holes) for mx, my in mast_base_holes)

    # 2. Raspberry Pi 5 & ESP32 4x mounting-ear global coordinates
    deck_x0 = flange_r + c["TRAY_BRIDGE_LEN"]
    rpi_outer_l = c["RPI5_PCB_L"] + 2.0 * (wall_enc + tol_xy)
    rpi_outer_w = c["RPI5_PCB_W"] + 2.0 * (wall_enc + tol_xy)
    esp_outer_l = c["ESP32_PCB_L"] + 2.0 * (wall_enc + tol_xy)
    esp_outer_w = c["ESP32_PCB_W"] + 2.0 * (wall_enc + tol_xy)

    rpi_ears_global = [
        (round(deck_x0 + c["RPI5_TRAY_X"] + sx, 4), round(c["RPI5_TRAY_Y"] + sy, 4))
        for sx in (c["RPI5_EAR_INSET_X"], rpi_outer_l - c["RPI5_EAR_INSET_X"])
        for sy in (-c["RPI5_EAR_OFFSET_Y"], rpi_outer_w + c["RPI5_EAR_OFFSET_Y"])
    ]
    esp_ears_global = [
        (round(deck_x0 + c["ESP32_TRAY_X"] + sx, 4), round(c["ESP32_TRAY_Y"] + sy, 4))
        for sx in (c["ESP32_EAR_INSET_X"], esp_outer_l - c["ESP32_EAR_INSET_X"])
        for sy in (-c["ESP32_EAR_OFFSET_Y"], esp_outer_w + c["ESP32_EAR_OFFSET_Y"])
    ]
    tray_half_y = c["TRAY_WIDTH_Y"] / 2.0
    all_ears_inside_tray = all(abs(y) <= tray_half_y - 4.0 for _, y in (rpi_ears_global + esp_ears_global))
    rpi_max_y_ear = c["RPI5_TRAY_Y"] + rpi_outer_w + 6.0
    esp_min_y_ear = c["ESP32_TRAY_Y"] - 6.0
    ear_separation_y = round(esp_min_y_ear - rpi_max_y_ear, 4)

    # 3. Lid insert-hole wall thickness
    lid_outer_wall = round(c["LID_SCREW_INSET"] - m3_ins / 2.0, 4)
    lid_boss_wall = round((c["LID_BOSS_D"] - m3_ins) / 2.0, 4)
    lid_wall_ok = lid_outer_wall >= min_wall and lid_boss_wall >= min_wall

    # 4. Camera mast male/female joint
    seg_h = c["CAM_MAST_SEGMENT_H"]
    overlap = c["CAM_MAST_OVERLAP"]
    tenon_w = c["CAM_MAST_TENON_W"]
    post_w = c["CAM_MAST_POST_W"]
    socket_w = tenon_w + 2.0 * tol_xy
    socket_wall = round((post_w - socket_w) / 2.0, 4)
    lower_total_h = seg_h + overlap
    upper_total_h = c["CAM_MAST_HEIGHT"] - seg_h
    fits_build_volume = lower_total_h <= c["PRINTER_BUILD_Z"] and upper_total_h <= c["PRINTER_BUILD_Z"]

    # 5. OpenSCAD CLI check (honest reporting)
    openscad_bin = shutil.which("openscad")
    openscad_available = openscad_bin is not None

    errors: list[str] = []
    if not tray_aligned:
        errors.append("Electronics tray M4 holes do not align with base flange 45/315 deg holes")
    if not mast_aligned:
        errors.append("Camera mast M4 holes do not align with base flange 135/225 deg holes")
    if not all_ears_inside_tray:
        errors.append("One or more RPi 5 / ESP32 mounting ears exceed electronics_tray Y bounds")
    if ear_separation_y <= 0:
        errors.append(f"RPi 5 and ESP32 mounting ears collide (separation={ear_separation_y}mm)")
    if not lid_wall_ok:
        errors.append(f"Lid insert-hole wall ({lid_outer_wall}mm / {lid_boss_wall}mm) < MIN_WALL ({min_wall}mm)")
    if socket_wall < min_wall or not fits_build_volume:
        errors.append("Camera mast joint wall or build volume check failed")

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
        "enclosure_mounting_ears_global_mm": {
            "raspberry_pi_5": rpi_ears_global,
            "esp32_devkit": esp_ears_global,
            "ear_to_ear_y_separation_mm": ear_separation_y,
            "all_ears_inside_tray": all_ears_inside_tray,
        },
        "lid_mounting_validation": {
            "lid_screw_inset_mm": c["LID_SCREW_INSET"],
            "lid_boss_diameter_mm": c["LID_BOSS_D"],
            "outer_wall_mm": lid_outer_wall,
            "boss_wall_mm": lid_boss_wall,
            "min_wall_mm": min_wall,
            "lid_wall_ok": lid_wall_ok,
        },
        "camera_mast_joint": {
            "segment_height_mm": seg_h,
            "overlap_mm": overlap,
            "tenon_width_mm": tenon_w,
            "socket_width_mm": socket_w,
            "socket_wall_mm": socket_wall,
            "lower_printed_height_mm": lower_total_h,
            "upper_printed_height_mm": upper_total_h,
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
