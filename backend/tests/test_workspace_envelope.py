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
    limits = collision.parse_urdf_joint_limits()
    assert limits["gripper_mimic_joint"]["mimic_multiplier"] == -1.0
    pivot = np.array([0., 0., constants["BASE_HEIGHT"] + constants["TURRET_HEIGHT"]])
    for _ in range(200):
        cfg = {name: rng.uniform(limits[name]["lower_rad"], limits[name]["upper_rad"])
               for name in ("base_joint", "shoulder_joint", "elbow_joint", "gripper_joint")}
        cfg["gripper_mimic_joint"] = cfg["gripper_joint"] * limits["gripper_mimic_joint"]["mimic_multiplier"]
        transforms = collision.compute_component_world_transforms(cfg, constants)
        for name, mesh in meshes.items():
            matrix = transforms[name]
            world = mesh.vertices @ matrix[:3, :3].T + matrix[:3, 3]
            assert np.linalg.norm(world - pivot, axis=1).max() <= radius[name] + 1e-8, name


def test_workspace_bound_rejects_missing_mesh_components():
    with pytest.raises(ValueError, match="missing required moving mesh"):
        envelope.bounds_for_moving_meshes({}, cad.parse_scad_constants())


def test_workspace_bound_rejects_invalid_mesh_vertices():
    meshes = {name: SimpleNamespace(vertices=np.zeros((4, 3))) for name in envelope.MOVING}
    meshes["upper_arm"].vertices[0, 0] = np.nan
    with pytest.raises(ValueError, match="invalid vertices"):
        envelope.bounds_for_moving_meshes(meshes, cad.parse_scad_constants())
