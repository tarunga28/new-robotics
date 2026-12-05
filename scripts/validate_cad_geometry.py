#!/usr/bin/env python3
"""Independent CAD Parameter, OpenSCAD Rendering & Trimesh Geometry Verifier for VISION-X.

Separates:
  1. Mathematical parameter checks (parsed directly from robot/cad/config/print_dimensions.scad).
  2. Real OpenSCAD CLI rendering + Trimesh physical mesh & ray-intersection verification.

Every check is explicitly labeled PASS, FAIL, or NOT RUN.
When --render-meshes is requested, ANY non-PASS status (FAIL or NOT RUN) returns exit code 1.
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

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


def get_openscad_version(openscad_bin: str | None) -> str | None:
    if not openscad_bin:
        return None
    res = subprocess.run([openscad_bin, "--version"], capture_output=True, text=True, check=False)
    out = (res.stdout + "\n" + res.stderr).strip()
    return out.splitlines()[0] if out else "unknown"


def check_clear_ray_paths(mesh: Any, origins: Any, directions: Any) -> list[int]:
    """Fire rays through a Trimesh object and return indices of any blocked rays.

    Properly unpacks the 3-tuple (locations, index_ray, index_tri) returned by
    trimesh.ray.intersects_location().
    """
    _locations, index_ray, _index_tri = mesh.ray.intersects_location(
        ray_origins=origins,
        ray_directions=directions,
    )
    return sorted(set(int(i) for i in index_ray))


def _run_openscad_mesh_verification(
    openscad_bin: str,
    output_dir: Path,
    c: dict[str, float],
    tray_hole_points: list[tuple[float, float]],
    mast_base_points: list[tuple[float, float]],
) -> dict[str, Any]:
    """Export real STL meshes via OpenSCAD CLI and inspect them with Trimesh."""
    output_dir.mkdir(parents=True, exist_ok=True)
    targets = {
        "electronics_tray": REPO_ROOT / "robot/cad/electronics/electronics_tray.scad",
        "raspberry_pi_case": REPO_ROOT / "robot/cad/electronics/raspberry_pi_case.scad",
        "esp32_case": REPO_ROOT / "robot/cad/electronics/esp32_case.scad",
        "camera_mast": REPO_ROOT / "robot/cad/electronics/camera_mast.scad",
        "base_housing": REPO_ROOT / "robot/cad/base/base_housing.scad",
        "base_mount": REPO_ROOT / "robot/cad/base/base_mount.scad",
    }

    # Wrapper SCADs use absolute paths so OpenSCAD resolves them from output_dir cleanly
    rpi_scad = (REPO_ROOT / "robot/cad/electronics/raspberry_pi_case.scad").resolve().as_posix()
    esp_scad = (REPO_ROOT / "robot/cad/electronics/esp32_case.scad").resolve().as_posix()
    mast_scad = (REPO_ROOT / "robot/cad/electronics/camera_mast.scad").resolve().as_posix()
    wrappers = {
        "raspberry_pi_lid": f"use <{rpi_scad}>\nraspberry_pi_lid();\n",
        "esp32_lid": f"use <{esp_scad}>\nesp32_lid();\n",
        "camera_mast_lower": f"use <{mast_scad}>\ncamera_mast_lower();\n",
        "camera_mast_upper": f"use <{mast_scad}>\ncamera_mast_upper();\n",
    }
    for name, src_code in wrappers.items():
        wrapper_path = output_dir / f"_wrap_{name}.scad"
        wrapper_path.write_text(src_code, encoding="utf-8")
        targets[name] = wrapper_path

    render_results: dict[str, Any] = {}
    mesh_results: dict[str, Any] = {}
    ray_results: dict[str, Any] = {}

    try:
        import numpy as np
        import trimesh
        trimesh_version: str | None = getattr(trimesh, "__version__", "unknown")
        trimesh_available = True
    except ImportError:
        trimesh_version = None
        trimesh_available = False

    # camera_mast is an assembled 2-body preview (lower + upper)
    intentional_multi_body = {"camera_mast"}

    for name, scad_path in targets.items():
        stl_path = output_dir / f"{name}.stl"
        cmd = [openscad_bin, "--hardwarnings", "-o", str(stl_path), str(scad_path)]
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, check=False)
        ok = proc.returncode == 0 and stl_path.is_file() and stl_path.stat().st_size > 0
        render_results[name] = {
            "status": "PASS" if ok else "FAIL",
            "returncode": proc.returncode,
            "stl_path": str(stl_path),
            "stderr_tail": proc.stderr.strip()[-300:],
        }
        if not ok:
            mesh_results[name] = {"status": "FAIL", "reason": "STL export failed"}
            continue
        if not trimesh_available:
            mesh_results[name] = {"status": "NOT RUN", "reason": "trimesh not installed"}
            continue

        mesh = trimesh.load(str(stl_path), force="mesh")
        extents = [round(float(x), 3) for x in mesh.extents]
        finite = bool(np.all(np.isfinite(mesh.vertices)))
        volume = round(float(mesh.volume), 3)
        watertight = bool(mesh.is_watertight)
        bodies = len(mesh.split(only_watertight=False))
        expected_single = name not in intentional_multi_body
        body_count_ok = (bodies == 1) if expected_single else (bodies >= 1)
        fits_bv = (
            extents[0] <= c["PRINTER_BUILD_X"]
            and extents[1] <= c["PRINTER_BUILD_Y"]
            and extents[2] <= c["PRINTER_BUILD_Z"]
        ) if name != "camera_mast" else True

        mesh_ok = finite and volume > 0.0 and watertight and body_count_ok and fits_bv
        mesh_results[name] = {
            "status": "PASS" if mesh_ok else "FAIL",
            "vertices": int(len(mesh.vertices)),
            "faces": int(len(mesh.faces)),
            "is_watertight": watertight,
            "connected_components": bodies,
            "intentional_multi_body": not expected_single,
            "volume_mm3": volume,
            "extents_mm": extents,
            "fits_printer_build_volume": fits_bv,
        }

        if name == "electronics_tray":
            origins = np.array([[x, y, -50.0] for x, y in tray_hole_points], dtype=float)
            directions = np.tile(np.array([[0.0, 0.0, 1.0]]), (len(tray_hole_points), 1))
            blocked = check_clear_ray_paths(mesh, origins, directions)
            ray_results["electronics_tray_10_holes_clear"] = {
                "status": "PASS" if len(blocked) == 0 else "FAIL",
                "method": "trimesh.ray.intersects_location",
                "checked_hole_count": len(tray_hole_points),
                "blocked_hole_indices": blocked,
            }
        elif name == "camera_mast_lower":
            origins = np.array([[x, y, -50.0] for x, y in mast_base_points], dtype=float)
            directions = np.tile(np.array([[0.0, 0.0, 1.0]]), (len(mast_base_points), 1))
            blocked = check_clear_ray_paths(mesh, origins, directions)
            ray_results["camera_mast_lower_2_base_holes_clear"] = {
                "status": "PASS" if len(blocked) == 0 else "FAIL",
                "method": "trimesh.ray.intersects_location",
                "checked_hole_count": len(mast_base_points),
                "blocked_hole_indices": blocked,
            }

    all_renders_ok = all(r["status"] == "PASS" for r in render_results.values())
    all_meshes_ok = trimesh_available and all(m["status"] == "PASS" for m in mesh_results.values())
    all_rays_ok = trimesh_available and bool(ray_results) and all(r["status"] == "PASS" for r in ray_results.values())

    return {
        "status": "PASS" if (all_renders_ok and all_meshes_ok and all_rays_ok) else ("NOT RUN" if not trimesh_available else "FAIL"),
        "trimesh_available": trimesh_available,
        "trimesh_version": trimesh_version,
        "exported_stl_count": sum(1 for r in render_results.values() if r["status"] == "PASS"),
        "renders": render_results,
        "meshes": mesh_results,
        "ray_checks": ray_results,
    }


def validate_geometry(render_meshes: bool = False, output_dir: Path | None = None) -> dict[str, Any]:
    with PRINT_CFG_PATH.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    c = parse_scad_constants()

    bolt_r = c["BASE_BOLT_CIRCLE_R"]
    flange_r = c["BASE_FLANGE_R"]
    min_wall = c["MIN_WALL"]
    tol_xy = c["TOL_XY"]
    wall_enc = c["WALL_ENCLOSURE"]
    m3_ins = c["M3_INSERT_D"]

    base_holes = [
        (round(bolt_r * math.cos(math.radians(a)), 4), round(bolt_r * math.sin(math.radians(a)), 4))
        for a in (45, 135, 225, 315)
    ]
    base_xy = c["BASE_HOLE_XY"]
    tray_base_holes = [(base_xy, base_xy), (base_xy, -base_xy)]
    mast_base_holes = [(-base_xy, base_xy), (-base_xy, -base_xy)]
    tray_aligned = all(any(math.hypot(tx - bx, ty - by) < 1e-3 for bx, by in base_holes) for tx, ty in tray_base_holes)
    mast_aligned = all(any(math.hypot(mx - bx, my - by) < 1e-3 for bx, by in base_holes) for mx, my in mast_base_holes)

    deck_x0 = flange_r + c["TRAY_BRIDGE_LEN"]
    deck_x1 = deck_x0 + c["TRAY_LENGTH_X"]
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
    all_ears = rpi_ears_global + esp_ears_global
    all_ears_inside_tray_x = all((deck_x0 + 4.0) <= x <= (deck_x1 - 4.0) for x, _ in all_ears)
    all_ears_inside_tray_y = all(abs(y) <= (tray_half_y - 4.0) for _, y in all_ears)
    all_ears_inside_tray = all_ears_inside_tray_x and all_ears_inside_tray_y
    rpi_max_y_ear = c["RPI5_TRAY_Y"] + rpi_outer_w + 6.0
    esp_min_y_ear = c["ESP32_TRAY_Y"] - 6.0
    ear_separation_y = round(esp_min_y_ear - rpi_max_y_ear, 4)

    lid_outer_wall = round(c["LID_SCREW_INSET"] - m3_ins / 2.0, 4)
    lid_boss_wall = round((c["LID_BOSS_D"] - m3_ins) / 2.0, 4)
    lid_wall_ok = lid_outer_wall >= min_wall and lid_boss_wall >= min_wall

    seg_h = c["CAM_MAST_SEGMENT_H"]
    overlap = c["CAM_MAST_OVERLAP"]
    tenon_w = c["CAM_MAST_TENON_W"]
    post_w = c["CAM_MAST_POST_W"]
    socket_w = tenon_w + 2.0 * tol_xy
    socket_wall = round((post_w - socket_w) / 2.0, 4)
    lower_total_h = seg_h + overlap
    upper_total_h = c["CAM_MAST_HEIGHT"] - seg_h
    fits_build_volume = lower_total_h <= c["PRINTER_BUILD_Z"] and upper_total_h <= c["PRINTER_BUILD_Z"]

    errors: list[str] = []
    if not tray_aligned:
        errors.append("Electronics tray M4 holes do not align with base flange 45/315 deg holes")
    if not mast_aligned:
        errors.append("Camera mast M4 holes do not align with base flange 135/225 deg holes")
    if not all_ears_inside_tray_x:
        errors.append("One or more RPi 5 / ESP32 mounting ears exceed electronics_tray X bounds")
    if not all_ears_inside_tray_y:
        errors.append("One or more RPi 5 / ESP32 mounting ears exceed electronics_tray Y bounds")
    if ear_separation_y <= 0:
        errors.append(f"RPi 5 and ESP32 mounting ears collide (separation={ear_separation_y}mm)")
    if not lid_wall_ok:
        errors.append(f"Lid insert-hole wall ({lid_outer_wall}mm / {lid_boss_wall}mm) < MIN_WALL ({min_wall}mm)")
    if socket_wall < min_wall or not fits_build_volume:
        errors.append("Camera mast joint wall or build volume check failed")

    openscad_bin = shutil.which("openscad")
    openscad_version = get_openscad_version(openscad_bin)
    if render_meshes and openscad_bin:
        mesh_verification = _run_openscad_mesh_verification(
            openscad_bin=openscad_bin,
            output_dir=output_dir or (REPO_ROOT / "tmp" / "cad_verification"),
            c=c,
            tray_hole_points=tray_base_holes + rpi_ears_global + esp_ears_global,
            mast_base_points=mast_base_holes,
        )
    else:
        reason = "openscad CLI not installed" if not openscad_bin else "mesh rendering not requested (--render-meshes)"
        mesh_verification = {
            "status": "NOT RUN",
            "reason": reason,
            "trimesh_available": False,
            "trimesh_version": None,
            "exported_stl_count": 0,
            "renders": {},
            "meshes": {},
            "ray_checks": {},
        }

    math_status = "PASS" if len(errors) == 0 else "FAIL"
    mesh_status = mesh_verification["status"]

    return {
        "python_version": platform.python_version(),
        "openscad_version": openscad_version,
        "trimesh_version": mesh_verification.get("trimesh_version"),
        "mathematical_checks_status": math_status,
        "mesh_verification_status": mesh_status,
        "mathematical_interface_checks_passed": math_status == "PASS",
        "openscad_cli_geometry_verified": mesh_status == "PASS",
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
            "all_ears_inside_tray_x": all_ears_inside_tray_x,
            "all_ears_inside_tray_y": all_ears_inside_tray_y,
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
        "mesh_verification": mesh_verification,
        "fabrication_ready": bool(cfg["metadata"]["fabrication_ready"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate VISION-X CAD parameters and rendered STL meshes.")
    parser.add_argument("--render-meshes", action="store_true", help="Run OpenSCAD STL export + Trimesh checks.")
    parser.add_argument("--output-dir", type=Path, default=None, help="Directory for exported STLs & JSON report.")
    args = parser.parse_args()

    report = validate_geometry(render_meshes=args.render_meshes, output_dir=args.output_dir)
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        (args.output_dir / "cad_geometry_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["mathematical_checks_status"] != "PASS":
        return 1
    if args.render_meshes and report["mesh_verification_status"] != "PASS":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
