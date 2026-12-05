#!/usr/bin/env python3
"""Conservative articulated-mesh reach bound for preliminary fixture placement.

The bound is a sphere around the CAD shoulder pivot. Triangle inequality and
rotation-invariance make it valid for *all* angles, not just grid poses, provided
these STL meshes and the current assembly hierarchy are correct. It is loose:
being inside the sphere says nothing about collision. It excludes wiring, tools,
reference hardware and deflection. It does not validate the robot's self-collisions.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import trimesh

import validate_cad_geometry as cad
import validate_collision_clearance as collision

MOVING = ("shoulder_housing", "protective_cover", "upper_arm", "cable_holder", "spacer",
          "elbow_housing", "forearm", "gripper_body", "gripper_left_finger", "gripper_right_finger")


def load_meshes(stl_dir: Path, names: tuple[str, ...]) -> dict:
    meshes = {}
    for name in names:
        mesh = trimesh.load_mesh(stl_dir / f"{name}.stl", force="mesh")
        if not len(mesh.vertices) or not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
            raise ValueError(f"Invalid STL: {name}")
        meshes[name] = mesh
    return meshes


def max_radius(mesh, offset=(0., 0., 0.)) -> float:
    return float(np.linalg.norm(np.asarray(mesh.vertices) + np.asarray(offset), axis=1).max())


def bounds_for_moving_meshes(meshes: dict, c: dict) -> dict[str, float]:
    """Radius bounds for each moving component around the fixed shoulder pivot.

    Nested joints use sum-of-lengths bounds; local fixed translations are applied
    before taking the vertex maximum. Rotating a mesh cannot change its norm.
    """
    upper = c["UPPER_ARM_LEN"]
    fore = c["FOREARM_LEN"]
    shoulder_offset = (0., 0., -c["TURRET_HEIGHT"])
    cable_offset = (c["UPPER_ARM_W"] / 2, -7., upper / 2)
    # Spacer is fixed to the upper arm with an X rotation of -90 degrees.
    spacer_v = np.asarray(meshes["spacer"].vertices) @ collision._T_rot_x(-math.pi / 2)[:3, :3].T
    spacer_v += [0., c["UPPER_ARM_D"] / 2 + 2., 0.]
    finger_offset = math.hypot(c["GRIPPER_FINGER_Y_OFFSET"], c["GRIPPER_BASE_Z"])
    return {
        "shoulder_housing": max_radius(meshes["shoulder_housing"], shoulder_offset),
        "protective_cover": max_radius(meshes["protective_cover"], shoulder_offset),
        "upper_arm": max_radius(meshes["upper_arm"]),
        "cable_holder": max_radius(meshes["cable_holder"], cable_offset),
        "spacer": float(np.linalg.norm(spacer_v, axis=1).max()),
        "elbow_housing": upper + max_radius(meshes["elbow_housing"]),
        "forearm": upper + max_radius(meshes["forearm"]),
        "gripper_body": upper + fore + max_radius(meshes["gripper_body"]),
        "gripper_left_finger": upper + fore + finger_offset + max_radius(meshes["gripper_left_finger"]),
        "gripper_right_finger": upper + fore + finger_offset + max_radius(meshes["gripper_right_finger"]),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stl-dir", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--margin-mm", type=float, default=50., help="Geometric design allowance, not a measured tolerance")
    a = p.parse_args()
    if not math.isfinite(a.margin_mm) or a.margin_mm < 0:
        p.error("margin must be finite and nonnegative")
    c = cad.parse_scad_constants()
    meshes = load_meshes(a.stl_dir, MOVING + ("electronics_tray", "raspberry_pi_case", "raspberry_pi_lid", "esp32_case", "esp32_lid"))
    radii = bounds_for_moving_meshes(meshes, c)
    radius = max(radii.values())
    pivot = [0., 0., c["BASE_HEIGHT"] + c["TURRET_HEIGHT"]]
    # A complete fixed assembly with min(X) beyond sphere+margin is separated
    # from all moving meshes. This does not prescribe a mount for it.
    t = collision.compute_component_world_transforms(dict(base_joint=0., shoulder_joint=0., elbow_joint=0., gripper_joint=0.), c)
    mins = []
    for n in ("electronics_tray", "raspberry_pi_case", "esp32_case"):
        mins.append(float(meshes[n].bounds[0, 0] + t[n][0, 3]))
    for lid, case in (("raspberry_pi_lid", "raspberry_pi_case"), ("esp32_lid", "esp32_case")):
        mins.append(float(meshes[lid].bounds[0, 0] + t[case][0, 3]))
    original_min_x = min(mins)
    translation = radius + a.margin_mm - original_min_x
    report = {
        "shoulder_pivot_mm": pivot,
        "component_outer_radius_bounds_mm": radii,
        "global_outer_radius_bound_mm": radius,
        "margin_mm": a.margin_mm,
        "hypothetical_electronics_translation_mm": [translation, 0., 0.],
        "hypothetical_electronics_min_world_x_mm": radius + a.margin_mm,
        "interpretation": "Conservative analytical mesh-vertex bound, valid for arbitrary rigid joint angles; not a workspace boundary or collision check between robot links.",
        "limitations": ["The bound assumes the CAD assembly hierarchy and supplied STLs are correct.", "Cables, tools, hardware, floor, fixtures, fasteners and deflection are excluded.", "Electronics support and base-flange attachment must be redesigned and verified; the suggested translation is not a mounting design.", "No visibility, optics, load, contact, manufacturing, or continuous self-collision proof is provided."],
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
