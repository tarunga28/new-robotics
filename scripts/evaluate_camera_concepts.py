#!/usr/bin/env python3
"""Evaluate study concept STLs against moving meshes; not a fabrication test."""
import argparse
import itertools
import json
import math
from pathlib import Path

import numpy as np
import trimesh

import analyze_workspace_envelope as workspace
import validate_cad_geometry as cad
import validate_collision_clearance as collision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--robot-stl-dir', type=Path, required=True)
    parser.add_argument('--concept-stl-dir', type=Path, required=True, help='Directory containing A.stl, B.stl, C.stl')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    meshes = workspace.load_meshes(args.robot_stl_dir, workspace.MOVING)
    constants = cad.parse_scad_constants()
    radius = max(workspace.bounds_for_moving_meshes(meshes, constants).values())
    pivot = np.array([0, 0, constants['BASE_HEIGHT'] + constants['TURRET_HEIGHT']])
    limits = collision.parse_urdf_joint_limits()
    keys = ['base_joint', 'shoulder_joint', 'elbow_joint', 'gripper_joint']
    samples = [np.linspace(limits[k]['lower_rad'], limits[k]['upper_rad'], n) for k, n in zip(keys, [5, 5, 5, 3])]
    results = {}
    for name in 'ABC':
        mesh = trimesh.load_mesh(args.concept_stl_dir / f'{name}.stl', force='mesh')
        if not len(mesh.faces) or not mesh.is_watertight:
            raise ValueError(f'Invalid or non-watertight concept mesh {name}')
        _, distance, _ = trimesh.proximity.closest_point_naive(mesh, pivot.reshape(1, 3))
        inside = bool(mesh.contains(pivot.reshape(1, 3))[0])
        detections = []
        for angles in itertools.product(*samples):
            config = dict(zip(keys, angles))
            config['gripper_mimic_joint'] = -config['gripper_joint']
            transforms = collision.compute_component_world_transforms(config, constants)
            degrees = {k: math.degrees(v) for k, v in config.items()}
            for component in workspace.MOVING:
                hit = collision.check_transformed_mesh_pair_collision(component, meshes[component], transforms[component], name, mesh, np.eye(4), degrees)
                if hit is not None:
                    detections.append(hit)
        results[name] = {
            'nearest_surface_distance_from_shoulder_mm': float(distance[0]),
            'shoulder_inside_mesh': inside,
            'sphere_separation_lower_bound_mm': float(distance[0] - radius) if not inside else None,
            'sampled_collisions': detections,
            'sampled_pose_count': 375,
            'mesh_bounds_mm': mesh.bounds.tolist(),
            'watertight': bool(mesh.is_watertight),
            'mesh_connected_components': len(mesh.split()),
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
