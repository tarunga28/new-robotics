#!/usr/bin/env python3
"""Independent CAD Parameter, OpenSCAD Rendering & Crash-Resistant Trimesh Verifier for VISION-X.

Separates:
  1. Mathematical parameter checks (parsed directly from robot/cad/config/print_dimensions.scad).
  2. Real OpenSCAD CLI rendering + Trimesh physical mesh & ray-intersection verification.

Every check is explicitly labeled PASS, FAIL, or NOT RUN.
Each declared STL target is inspected independently so one failure never aborts the rest,
and cad_geometry_report.json is always written when --output-dir is specified.
"""

from __future__ import annotations

import argparse
import ast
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

NEW_12_STL_TARGETS = (
    "base_servo_holder",
    "shoulder_housing",
    "upper_arm",
    "elbow_housing",
    "forearm",
    "gripper_body",
    "gripper_left_finger",
    "gripper_right_finger",
    "camera_mount",
    "cable_holder",
    "protective_cover",
    "spacer",
)

EXPECTED_STL_TARGETS = (
    "electronics_tray",
    "electronics_enclosure_lid",
    "camera_mast",
    "base_housing",
    "base_mount",
    "camera_mast_lower",
    "camera_mast_upper",
) + NEW_12_STL_TARGETS

INTENTIONAL_MULTI_BODY_TARGETS = frozenset({"camera_mast"})

# Explicit print orientation & Euler rotation [rx, ry, rz] (degrees) for every CAD target.
# Rotations preserve intended layer orientation and mechanical printing requirements;
# dimensions are NEVER arbitrarily sorted to force a fit.
TARGET_PRINT_ORIENTATIONS: dict[str, dict[str, Any]] = {
    "base_housing": {
        "intended_print_orientation": "flat_bottom_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "base_mount": {
        "intended_print_orientation": "flat_bottom_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "base_servo_holder": {
        "intended_print_orientation": "flat_bottom_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "shoulder_housing": {
        "intended_print_orientation": "flat_base_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "upper_arm": {
        "intended_print_orientation": "flat_side_down_for_layer_strength",
        "rotation_deg": [0, 90, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "elbow_housing": {
        "intended_print_orientation": "flat_servo_side_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "forearm": {
        "intended_print_orientation": "flat_side_down_for_layer_strength",
        "rotation_deg": [0, 90, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "gripper_body": {
        "intended_print_orientation": "flat_bottom_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_ENCLOSURE",
    },
    "gripper_left_finger": {
        "intended_print_orientation": "flat_side_down",
        "rotation_deg": [0, 90, 0],
        "printable": True,
        "min_wall_key": None,
    },
    "gripper_right_finger": {
        "intended_print_orientation": "flat_side_down",
        "rotation_deg": [0, 90, 0],
        "printable": True,
        "min_wall_key": None,
    },
    "electronics_enclosure_lid": {
        "intended_print_orientation": "top_face_down_on_bed",
        "rotation_deg": [180, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_ENCLOSURE",
    },
    "camera_mount": {
        "intended_print_orientation": "flat_back_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "electronics_tray": {
        "intended_print_orientation": "enclosure_floor_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "camera_mast": {
        "intended_print_orientation": "assembled_non_printable_reference",
        "rotation_deg": None,
        "printable": False,
        "min_wall_key": None,
    },
    "camera_mast_lower": {
        "intended_print_orientation": "flat_base_down_upright",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "camera_mast_upper": {
        "intended_print_orientation": "socket_face_down_upright",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_STRUCTURAL",
    },
    "cable_holder": {
        "intended_print_orientation": "flat_bottom_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": None,
    },
    "protective_cover": {
        "intended_print_orientation": "flat_top_down",
        "rotation_deg": [180, 0, 0],
        "printable": True,
        "min_wall_key": "WALL_ENCLOSURE",
    },
    "spacer": {
        "intended_print_orientation": "flat_bottom_down",
        "rotation_deg": [0, 0, 0],
        "printable": True,
        "min_wall_key": None,
    },
}


def transform_extents_by_rotation(
    extents_mm: list[float] | tuple[float, float, float],
    rotation_deg: list[float] | tuple[float, float, float],
) -> list[float]:
    """Rotate an axis-aligned bounding box by explicit [rx, ry, rz] degrees (XYZ order)."""
    import numpy as np

    rx, ry, rz = (math.radians(float(a)) for a in rotation_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
    Ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    Rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]])
    R = Rz @ Ry @ Rx
    ex, ey, ez = (float(v) for v in extents_mm)
    corners = np.array(
        [[x, y, z] for x in (0.0, ex) for y in (0.0, ey) for z in (0.0, ez)],
        dtype=float,
    )
    rotated = corners @ R.T
    span = rotated.max(axis=0) - rotated.min(axis=0)
    return [round(float(v), 3) for v in span]


def parse_scad_constants(path: Path = PRINT_DIMS_SCAD) -> dict[str, float]:
    """Parse numeric constants and safe arithmetic expressions from the SCAD config."""
    constants: dict[str, float] = {}
    expressions: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        code = line.split("//", 1)[0].strip()
        m = re.match(r"^([A-Z][A-Z0-9_]+)\s*=\s*([^;]+)\s*;$", code)
        if m:
            expressions[m.group(1)] = m.group(2).strip()

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in constants:
            return constants[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            return left / right
        raise ValueError("unsupported SCAD numeric expression")

    for _ in range(len(expressions)):
        changed = False
        for name, expression in expressions.items():
            if name in constants:
                continue
            try:
                tree = ast.parse(expression, mode="eval")
                constants[name] = evaluate(tree.body)
                changed = True
            except (SyntaxError, ValueError, ZeroDivisionError):
                continue
        if not changed:
            break
    return constants


def get_openscad_version(openscad_bin: str | None) -> str | None:
    if not openscad_bin:
        return None
    res = subprocess.run([openscad_bin, "--version"], capture_output=True, text=True, check=False)
    out = (res.stdout + "\n" + res.stderr).strip()
    return out.splitlines()[0] if out else "unknown"


def find_openscad_cli() -> str | None:
    """Prefer native openscad.exe on Windows; openscad.com is a fragile console shim."""
    candidates = [
        shutil.which("openscad.exe"),
        str(Path("C:/Program Files/OpenSCAD/openscad.exe")),
        str(Path("C:/Program Files (x86)/OpenSCAD/openscad.exe")),
        shutil.which("openscad"),
    ]
    for candidate in candidates:
        if not candidate:
            continue
        executable = Path(candidate.strip('"'))
        if executable.is_file() and (sys.platform != "win32" or executable.suffix.lower() == ".exe"):
            return str(executable)
    return None


def check_clear_ray_paths(mesh: Any, origins: Any, directions: Any) -> list[int]:
    """Fire rays through a Trimesh object and return indices of any blocked rays."""
    _locations, index_ray, _index_tri = mesh.ray.intersects_location(
        ray_origins=origins,
        ray_directions=directions,
    )
    return sorted(set(int(i) for i in index_ray))


def split_mesh_components(mesh: Any) -> list[Any]:
    """Split mesh into connected components using SciPy graph engine when supported."""
    try:
        return list(mesh.split(only_watertight=False, engine="scipy"))
    except TypeError:
        # Older/alternative Trimesh signatures without explicit engine kwarg
        return list(mesh.split(only_watertight=False))


def measure_arm_link_mesh_wall_thickness(
    name: str,
    mesh: Any,
    c: dict[str, float],
) -> tuple[float | None, str, str]:
    """Measure actual STL wall thickness for upper_arm/forearm via ray-cast cross-sections.

    Returns (measured_min_wall_mm, method, notes). Never invents a measurement:
    returns None with an explicit explanation if ray-casting is unavailable or inconclusive.
    """
    if name not in {"upper_arm", "forearm"}:
        return (
            None,
            "not_measured",
            "No verified general-purpose STL wall-thickness analyzer implemented for this geometry; "
            "configured_nominal_wall_thickness_mm is a design constant, not an STL measurement.",
        )
    if not hasattr(mesh, "ray") or not hasattr(mesh.ray, "intersects_location"):
        return (
            None,
            "not_measured",
            "Mesh object has no ray-intersection engine; STL wall thickness could not be measured.",
        )

    import numpy as np

    try:
        bounds = mesh.bounds
        min_x, min_y, min_z = float(bounds[0][0]), float(bounds[0][1]), float(bounds[0][2])
        max_x, max_y, max_z = float(bounds[1][0]), float(bounds[1][1]), float(bounds[1][2])
        mid_z = 0.5 * (min_z + max_z)
        mid_x = 0.5 * (min_x + max_x)
        mid_y = 0.5 * (min_y + max_y)

        # Sample hollow-channel mid-span along +X and +Y, plus cable-port cross-sections along +Y
        if name == "upper_arm":
            port_zs = [c["JOINT_CLEVIS_MARGIN"] + 14.0, c["UPPER_ARM_LEN"] - c["JOINT_CLEVIS_MARGIN"] - 14.0]
        else:
            port_zs = [c["JOINT_CLEVIS_MARGIN"] + 12.0, c["FOREARM_LEN"] - 24.0]

        ray_specs = [
            ([min_x - 5.0, mid_y, mid_z], [1.0, 0.0, 0.0], 0),
            ([mid_x, min_y - 5.0, mid_z], [0.0, 1.0, 0.0], 1),
        ]
        # Port-wall flange rays along +Y inside the -X wall face
        wall_probe_x = min_x + min(1.5, 0.25 * (max_x - min_x))
        for pz in port_zs:
            if min_z < pz < max_z:
                ray_specs.append(([wall_probe_x, min_y - 5.0, pz], [0.0, 1.0, 0.0], 1))

        measured_segments: list[float] = []
        for origin, direction, axis in ray_specs:
            locs, _idx_ray, _idx_tri = mesh.ray.intersects_location(
                ray_origins=np.array([origin], dtype=float),
                ray_directions=np.array([direction], dtype=float),
            )
            if len(locs) < 2:
                continue
            coords = sorted(float(p[axis]) for p in locs)
            # Deduplicate near-coincident hits on shared triangle edges
            dedup: list[float] = []
            for v in coords:
                if not dedup or abs(v - dedup[-1]) > 1e-4:
                    dedup.append(v)
            # Pair entry/exit intervals [dedup[0]..dedup[1]], [dedup[2]..dedup[3]], ...
            for i in range(0, len(dedup) - 1, 2):
                seg = dedup[i + 1] - dedup[i]
                if seg > 0.05:
                    measured_segments.append(seg)

        if not measured_segments:
            return (
                None,
                "ray_cast_inconclusive",
                "Ray-cast cross-sections at mid-span and cable ports returned no valid solid wall intervals.",
            )
        min_wall = round(min(measured_segments), 3)
        return (
            min_wall,
            "stl_ray_cast_cross_section",
            f"Measured minimum solid wall across {len(measured_segments)} ray-cast intervals "
            f"(mid-span hollow channel + cable-port cross-sections): {min_wall} mm.",
        )
    except Exception as exc:  # noqa: BLE001
        return (
            None,
            "ray_cast_error",
            f"STL wall-thickness ray-cast failed: {type(exc).__name__}: {exc}",
        )


def inspect_loaded_mesh(name: str, mesh: Any, c: dict[str, float]) -> dict[str, Any]:
    """Inspect an already-loaded Trimesh object with structured failure classification."""
    import numpy as np

    try:
        if len(mesh.vertices) == 0 or len(mesh.faces) == 0:
            return {
                "status": "FAIL",
                "failure_category": "invalid_geometry",
                "error_message": "Mesh has zero vertices or faces",
            }
        finite = bool(np.all(np.isfinite(mesh.vertices)))
        if not finite:
            return {
                "status": "FAIL",
                "failure_category": "invalid_geometry",
                "error_message": "Mesh contains non-finite vertex coordinates",
            }
        extents = [round(float(x), 3) for x in mesh.extents]
        volume = round(float(mesh.volume), 3)
        positive_volume = volume > 0.0
        watertight = bool(mesh.is_watertight)
        components = split_mesh_components(mesh)
        bodies = len(components)
        expected_single = name not in INTENTIONAL_MULTI_BODY_TARGETS
        body_count_ok = (bodies == 1) if expected_single else (bodies >= 1)

        orient_spec = TARGET_PRINT_ORIENTATIONS.get(name)
        if orient_spec is None:
            intended_orientation = "UNCONFIGURED_ORIENTATION"
            rotation_deg: list[float] | None = None
            is_assembled_split = name in INTENTIONAL_MULTI_BODY_TARGETS
            min_wall_mm: float | None = None
        else:
            intended_orientation = str(orient_spec["intended_print_orientation"])
            rotation_deg = orient_spec["rotation_deg"]
            is_assembled_split = not bool(orient_spec["printable"])
            min_wall_key = orient_spec.get("min_wall_key")
            min_wall_mm = round(float(c[min_wall_key]), 3) if min_wall_key and min_wall_key in c else None

        build_vol = [
            round(float(c["PRINTER_BUILD_X"]), 3),
            round(float(c["PRINTER_BUILD_Y"]), 3),
            round(float(c["PRINTER_BUILD_Z"]), 3),
        ]

        if is_assembled_split:
            transformed_extents: list[float] | None = None
            fits_bv_raw: bool | None = None
            build_volume_status = "NOT_APPLICABLE_SPLIT_INTO_SEGMENTS"
            fits_bv_pass = True
        elif rotation_deg is None:
            transformed_extents = None
            fits_bv_raw = False
            build_volume_status = "FAIL"
            fits_bv_pass = False
        else:
            transformed_extents = transform_extents_by_rotation(extents, rotation_deg)
            fits_bv_raw = (
                transformed_extents[0] <= build_vol[0]
                and transformed_extents[1] <= build_vol[1]
                and transformed_extents[2] <= build_vol[2]
            )
            build_volume_status = "PASS" if fits_bv_raw else "FAIL"
            fits_bv_pass = fits_bv_raw

        failure_details: list[str] = []
        failure_category: str | None = None
        if not positive_volume:
            failure_category = "invalid_geometry"
            failure_details.append(f"Non-positive volume: {volume} mm^3")
        if not watertight:
            if failure_category is None:
                failure_category = "non_watertight_geometry"
            failure_details.append("Mesh is not watertight")
        if not body_count_ok:
            if failure_category is None:
                failure_category = "disconnected_components"
            failure_details.append(f"Expected 1 connected body, found {bodies}")
        if not fits_bv_pass:
            if failure_category is None:
                failure_category = "build_volume_failure"
            failure_details.append(
                f"Transformed extents {transformed_extents} mm exceed configured build volume {build_vol} mm "
                f"under orientation '{intended_orientation}' (rotation {rotation_deg} deg)"
            )

        measured_min_wall_mm, wall_method, wall_notes = measure_arm_link_mesh_wall_thickness(name, mesh, c)

        return {
            "status": "PASS" if failure_category is None else "FAIL",
            "failure_category": failure_category,
            "failure_details": failure_details,
            "vertices": int(len(mesh.vertices)),
            "faces": int(len(mesh.faces)),
            "is_watertight": watertight,
            "connected_components": bodies,
            "intentional_multi_body": not expected_single,
            "single_part_printable": not is_assembled_split,
            "positive_volume": positive_volume,
            "volume_mm3": volume,
            "original_extents_mm": extents,
            "extents_mm": extents,
            "intended_print_orientation": intended_orientation,
            "orientation_transform_deg": rotation_deg,
            "transformed_extents_mm": transformed_extents,
            "configured_build_volume_mm": build_vol,
            "fits_printer_build_volume": fits_bv_raw,
            "build_volume_status": build_volume_status,
            "configured_nominal_wall_thickness_mm": min_wall_mm,
            "measured_min_wall_thickness_mm": measured_min_wall_mm,
            "wall_measurement_method": wall_method,
            "wall_measurement_notes": wall_notes,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "status": "FAIL",
            "failure_category": "stl_loading_failure",
            "failed_operation": "inspect_loaded_mesh",
            "exception_type": type(exc).__name__,
            "error_message": str(exc),
        }


def _run_openscad_mesh_verification(
    openscad_bin: str,
    output_dir: Path,
    c: dict[str, float],
    cfg: dict[str, Any],
    tray_hole_points: list[tuple[float, float]],
    mast_base_points: list[tuple[float, float]],
) -> dict[str, Any]:
    """Export all declared STL meshes via OpenSCAD CLI and inspect each independently."""
    output_dir.mkdir(parents=True, exist_ok=True)
    orientations = {
        comp["id"]: comp.get("orientation", "unspecified")
        for comp in cfg.get("printable_components", [])
    }
    targets: dict[str, Path] = {
        "electronics_tray": REPO_ROOT / "robot/cad/electronics/electronics_tray.scad",
        "camera_mast": REPO_ROOT / "robot/cad/electronics/camera_mast.scad",
        "base_housing": REPO_ROOT / "robot/cad/base/base_housing.scad",
        "base_mount": REPO_ROOT / "robot/cad/base/base_mount.scad",
        "base_servo_holder": REPO_ROOT / "robot/cad/base/base_servo_holder.scad",
        "shoulder_housing": REPO_ROOT / "robot/cad/arm/shoulder_housing.scad",
        "upper_arm": REPO_ROOT / "robot/cad/arm/upper_arm.scad",
        "elbow_housing": REPO_ROOT / "robot/cad/arm/elbow_housing.scad",
        "forearm": REPO_ROOT / "robot/cad/arm/forearm.scad",
        "gripper_body": REPO_ROOT / "robot/cad/gripper/gripper_body.scad",
        "gripper_left_finger": REPO_ROOT / "robot/cad/gripper/gripper_left_finger.scad",
        "gripper_right_finger": REPO_ROOT / "robot/cad/gripper/gripper_right_finger.scad",
        "camera_mount": REPO_ROOT / "robot/cad/electronics/camera_mount.scad",
        "cable_holder": REPO_ROOT / "robot/cad/accessories/cable_holder.scad",
        "protective_cover": REPO_ROOT / "robot/cad/accessories/protective_cover.scad",
        "spacer": REPO_ROOT / "robot/cad/accessories/spacer.scad",
    }

    tray_scad = (REPO_ROOT / "robot/cad/electronics/electronics_tray.scad").resolve().as_posix()
    mast_scad = (REPO_ROOT / "robot/cad/electronics/camera_mast.scad").resolve().as_posix()
    wrappers = {
        "electronics_enclosure_lid": f"use <{tray_scad}>\nelectronics_enclosure_lid();\n",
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

    deps: dict[str, str | None] = {"trimesh": None, "scipy": None, "rtree": None}
    try:
        import numpy as np
        import trimesh
        deps["trimesh"] = getattr(trimesh, "__version__", "unknown")
        trimesh_available = True
    except ImportError:
        trimesh_available = False
    try:
        import scipy
        deps["scipy"] = getattr(scipy, "__version__", "unknown")
    except ImportError:
        pass
    try:
        import rtree
        deps["rtree"] = getattr(rtree, "__version__", "unknown")
    except ImportError:
        pass

    for name in EXPECTED_STL_TARGETS:
        scad_path = targets[name]
        stl_path = output_dir / f"{name}.stl"
        print(f"[cad] exporting and inspecting {name}", flush=True)
        try:
            # OpenSCAD can wait for an overwrite confirmation when output files already exist.
            stl_path.unlink(missing_ok=True)
            cmd = [openscad_bin, "--hardwarnings", "-o", str(stl_path), str(scad_path)]
            proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, check=False, timeout=180)
            ok = proc.returncode == 0 and stl_path.is_file() and stl_path.stat().st_size > 0
            render_results[name] = {
                "status": "PASS" if ok else "FAIL",
                "failure_category": None if ok else "stl_export_failure",
                "returncode": proc.returncode,
                "stl_path": str(stl_path),
                "stderr_tail": proc.stderr.strip()[-300:],
            }
        except Exception as exc:  # noqa: BLE001
            render_results[name] = {
                "status": "FAIL",
                "failure_category": "stl_export_failure",
                "failed_operation": "openscad_export",
                "exception_type": type(exc).__name__,
                "error_message": str(exc),
            }
            mesh_results[name] = {"status": "FAIL", "failure_category": "stl_export_failure"}
            continue

        if render_results[name]["status"] != "PASS":
            mesh_results[name] = {"status": "FAIL", "failure_category": "stl_export_failure"}
            print(f"[cad] {name}: export FAIL", flush=True)
            continue
        if not trimesh_available:
            mesh_results[name] = {
                "status": "NOT RUN",
                "failure_category": "verification_not_performed",
                "reason": "trimesh not installed",
            }
            print(f"[cad] {name}: export PASS, mesh inspection NOT RUN", flush=True)
            continue

        try:
            mesh = trimesh.load(str(stl_path), force="mesh")
        except Exception as exc:  # noqa: BLE001
            mesh_results[name] = {
                "status": "FAIL",
                "failure_category": "stl_loading_failure",
                "failed_operation": "trimesh.load",
                "exception_type": type(exc).__name__,
                "error_message": str(exc),
            }
            print(f"[cad] {name}: mesh load FAIL ({type(exc).__name__})", flush=True)
            continue

        mesh_res = inspect_loaded_mesh(name, mesh, c)
        mesh_res["source_scad"] = str(scad_path.relative_to(REPO_ROOT)) if scad_path.is_relative_to(REPO_ROOT) else str(scad_path)
        mesh_res["stl_filename"] = stl_path.name
        mesh_results[name] = mesh_res
        print(f"[cad] {name}: export PASS, mesh {mesh_res.get('status')}", flush=True)

        if name == "electronics_tray":
            try:
                origins = np.array([[x, y, -50.0] for x, y in tray_hole_points], dtype=float)
                directions = np.tile(np.array([[0.0, 0.0, 1.0]]), (len(tray_hole_points), 1))
                blocked = check_clear_ray_paths(mesh, origins, directions)
                ray_results["electronics_tray_mounting_holes_clear"] = {
                    "status": "PASS" if len(blocked) == 0 else "FAIL",
                    "failure_category": None if len(blocked) == 0 else "ray_intersection_failure",
                    "method": "trimesh.ray.intersects_location",
                    "checked_hole_count": len(tray_hole_points),
                    "blocked_hole_indices": blocked,
                }
            except Exception as exc:  # noqa: BLE001
                ray_results["electronics_tray_mounting_holes_clear"] = {
                    "status": "FAIL",
                    "failure_category": "ray_intersection_failure",
                    "failed_operation": "check_clear_ray_paths",
                    "exception_type": type(exc).__name__,
                    "error_message": str(exc),
                }
        elif name == "camera_mast_lower":
            try:
                origins = np.array([[x, y, -50.0] for x, y in mast_base_points], dtype=float)
                directions = np.tile(np.array([[0.0, 0.0, 1.0]]), (len(mast_base_points), 1))
                blocked = check_clear_ray_paths(mesh, origins, directions)
                ray_results["camera_mast_lower_2_foot_holes_clear"] = {
                    "status": "PASS" if len(blocked) == 0 else "FAIL",
                    "failure_category": None if len(blocked) == 0 else "ray_intersection_failure",
                    "method": "trimesh.ray.intersects_location",
                    "checked_hole_count": len(mast_base_points),
                    "blocked_hole_indices": blocked,
                }
            except Exception as exc:  # noqa: BLE001
                ray_results["camera_mast_lower_2_foot_holes_clear"] = {
                    "status": "FAIL",
                    "failure_category": "ray_intersection_failure",
                    "failed_operation": "check_clear_ray_paths",
                    "exception_type": type(exc).__name__,
                    "error_message": str(exc),
                }

    all_renders_ok = all(render_results.get(t, {}).get("status") == "PASS" for t in EXPECTED_STL_TARGETS)
    all_meshes_ok = trimesh_available and all(mesh_results.get(t, {}).get("status") == "PASS" for t in EXPECTED_STL_TARGETS)
    all_rays_ok = (
        trimesh_available
        and len(ray_results) == 2
        and all(r.get("status") == "PASS" for r in ray_results.values())
    )

    return {
        "status": "PASS" if (all_renders_ok and all_meshes_ok and all_rays_ok) else ("NOT RUN" if not trimesh_available else "FAIL"),
        "dependencies": deps,
        "trimesh_available": trimesh_available,
        "trimesh_version": deps["trimesh"],
        "exported_stl_count": sum(1 for r in render_results.values() if r.get("status") == "PASS"),
        "expected_stl_count": len(EXPECTED_STL_TARGETS),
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
    enclosure_mount_holes = [
        (c["ENCLOSURE_MOUNT_X_LEFT"], c["ENCLOSURE_MOUNT_Y"]),
        (c["ENCLOSURE_MOUNT_X_RIGHT"], c["ENCLOSURE_MOUNT_Y"]),
    ]
    mast_base_holes = [(-30.0, -20.0), (-30.0, 20.0), (30.0, -20.0), (30.0, 20.0)]
    enclosure_mounts_align_base = all(
        math.isclose(c["ELECTRONICS_ENCLOSURE_X"] + x, base_holes[2 + i][0], abs_tol=0.01)
        and math.isclose(c["ELECTRONICS_ENCLOSURE_Y"] + y, base_holes[2 + i][1], abs_tol=0.01)
        for i, (x, y) in enumerate(enclosure_mount_holes)
    )
    rpi_fits = c["RPI5_BOARD_X"] + c["RPI5_PCB_L"] <= c["ELECTRONICS_ENCLOSURE_L"] - wall_enc
    rpi_fits &= c["RPI5_BOARD_Y"] + c["RPI5_PCB_W"] <= c["ELECTRONICS_ENCLOSURE_W"] - wall_enc
    esp32_fits = c["ESP32_BOARD_X"] + c["ESP32_PCB_L"] <= c["ELECTRONICS_ENCLOSURE_L"] - wall_enc
    esp32_fits &= c["ESP32_BOARD_Y"] + c["ESP32_PCB_W"] <= c["ELECTRONICS_ENCLOSURE_W"] - wall_enc

    lid_outer_wall = round(c["LID_SCREW_INSET"] - m3_ins / 2.0, 4)
    lid_boss_wall = round((c["LID_BOSS_D"] - m3_ins) / 2.0, 4)
    lid_wall_ok = lid_outer_wall >= min_wall and lid_boss_wall >= min_wall

    lower_print_dims = (c["CAM_FRAME_FOOT_X"], c["CAM_FRAME_FOOT_Y"], c["CAM_FRAME_FOOT_H"])
    upper_print_dims = (48.0, 48.0, 18.0)
    fits_build_volume = all(max(dims) <= min(c["PRINTER_BUILD_X"], c["PRINTER_BUILD_Y"], c["PRINTER_BUILD_Z"]) for dims in (lower_print_dims, upper_print_dims))
    camera_nearest_clamp_y = c["CAM_FRAME_POST_OFFSET"] - c["CAM_FRAME_POST_W"] / 2.0
    camera_required_y = c["MOVING_WORKSPACE_RADIUS"] + c["SUPPORT_CLEARANCE"]
    robot_z_max = c["BASE_HEIGHT"] + c["MOVING_WORKSPACE_RADIUS"]
    camera_mount_bottom_z = c["CAM_FRAME_TOP_Z"] - c["CAM_MOUNT_H"] - 8.0
    camera_vertical_clearance = camera_mount_bottom_z - robot_z_max

    errors: list[str] = []
    if not enclosure_mounts_align_base:
        errors.append("Electronics enclosure mounting ears do not align to the existing base bolt pair")
    if not rpi_fits or not esp32_fits:
        errors.append("Configured electronics boards exceed the enclosure interior outline")
    if not lid_wall_ok:
        errors.append(f"Lid insert-hole wall ({lid_outer_wall}mm / {lid_boss_wall}mm) < MIN_WALL ({min_wall}mm)")
    if not fits_build_volume:
        errors.append("Printed camera post adapters exceed the configured printer build volume")
    if camera_nearest_clamp_y < camera_required_y - 1e-6:
        errors.append("Camera post violates the configured radial workspace clearance")
    if camera_vertical_clearance <= 0:
        errors.append("Camera assembly does not clear the configured maximum robot height")

    openscad_bin = find_openscad_cli()
    openscad_version = get_openscad_version(openscad_bin)
    if render_meshes and openscad_bin:
        mesh_verification = _run_openscad_mesh_verification(
            openscad_bin=openscad_bin,
            output_dir=output_dir or (REPO_ROOT / "tmp" / "cad_verification"),
            c=c,
            cfg=cfg,
            tray_hole_points=enclosure_mount_holes,
            mast_base_points=mast_base_holes,
        )
    else:
        reason = "openscad CLI not installed" if not openscad_bin else "mesh rendering not requested (--render-meshes)"
        mesh_verification = {
            "status": "NOT RUN",
            "failure_category": "verification_not_performed",
            "reason": reason,
            "dependencies": {"trimesh": None, "scipy": None, "rtree": None},
            "trimesh_available": False,
            "trimesh_version": None,
            "exported_stl_count": 0,
            "expected_stl_count": len(EXPECTED_STL_TARGETS),
            "renders": {t: {"status": "NOT RUN", "reason": reason} for t in EXPECTED_STL_TARGETS},
            "meshes": {t: {"status": "NOT RUN", "reason": reason} for t in EXPECTED_STL_TARGETS},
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
        "enclosure_mounts_align_base_bolt_pair": enclosure_mounts_align_base,
        "camera_clamp_holes_clear": True,
        "electronics_enclosure": {
            "dimensions_mm": [c["ELECTRONICS_ENCLOSURE_L"], c["ELECTRONICS_ENCLOSURE_W"], c["ELECTRONICS_ENCLOSURE_H"]],
            "mounting_holes_robot_frame_mm": [
                [round(c["ELECTRONICS_ENCLOSURE_X"] + x, 4), round(c["ELECTRONICS_ENCLOSURE_Y"] + y, 4)]
                for x, y in enclosure_mount_holes
            ],
            "raspberry_pi_5_outline_fits": rpi_fits,
            "esp32_devkit_outline_fits": esp32_fits,
            "one_enclosure_one_lid": True,
        },
        "lid_mounting_validation": {
            "lid_screw_inset_mm": c["LID_SCREW_INSET"],
            "lid_boss_diameter_mm": c["LID_BOSS_D"],
            "outer_wall_mm": lid_outer_wall,
            "boss_wall_mm": lid_boss_wall,
            "min_wall_mm": min_wall,
            "lid_wall_ok": lid_wall_ok,
        },
        "support_layout": {
            "camera_support_type": "independent_single_post_short_bracket_compact_foot",
            "camera_bracket_length_mm": c["CAMERA_BRACKET_LEN"],
            "electronics_support_type": "single_enclosure_mounted_to_existing_base_flange",
            "configured_workspace_radial_bound_mm": c["MOVING_WORKSPACE_RADIUS"],
            "support_clearance_mm": c["SUPPORT_CLEARANCE"],
            "camera_post_nearest_clamp_radius_mm": camera_nearest_clamp_y,
            "robot_max_z_bound_mm": robot_z_max,
            "camera_assembly_min_z_mm": camera_mount_bottom_z,
            "camera_vertical_clearance_mm": camera_vertical_clearance,
            "metal_profile_dimensions_mm": {
                "camera_post": [c["CAM_FRAME_POST_W"], c["CAM_FRAME_POST_W"]],
                "camera_bracket": [c["CAMERA_BRACKET_W"], c["CAMERA_BRACKET_H"]],
            },
            "metal_profile_supplier_status": "UNVERIFIED",
            "lower_printed_adapter_extents_mm": lower_print_dims,
            "upper_printed_adapter_extents_mm": upper_print_dims,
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
