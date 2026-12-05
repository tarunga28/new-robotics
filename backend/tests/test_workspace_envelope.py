"""Tests for the conservative sphere bound over the CAD joint hierarchy."""
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import analyze_workspace_envelope as envelope
import validate_cad_geometry as cad
import validate_collision_clearance as collision


def test_outer_bounds_contain_mesh_vertices_at_random_poses():
    rng = np.random.default_rng(918)
    meshes = {name: SimpleNamespace(vertices=rng.uniform(-35, 35, (40, 3))) for name in envelope.MOVING}
    constants = cad.parse_scad_constants()
    radius = envelope.bounds_for_moving_meshes(meshes, constants)
    pivot = np.array([0., 0., constants["BASE_HEIGHT"] + constants["TURRET_HEIGHT"]])
    for _ in range(200):
        # Deliberately wider than the URDF limits: the proof does not rely on them.
        b, s, e, g = rng.uniform(-np.pi, np.pi, 4)
        transforms = collision.compute_component_world_transforms({"base_joint": b, "shoulder_joint": s, "elbow_joint": e, "gripper_joint": g, "gripper_mimic_joint": -g}, constants)
        for name, mesh in meshes.items():
            matrix = transforms[name]
            world = mesh.vertices @ matrix[:3, :3].T + matrix[:3, 3]
            assert np.linalg.norm(world - pivot, axis=1).max() <= radius[name] + 1e-8, name
