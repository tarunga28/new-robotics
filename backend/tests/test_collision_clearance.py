"""Automated regression tests for VISION-X full-range STL collision clearance (PR #14)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_cad_geometry as geom_val
import validate_collision_clearance as coll_val


def test_urdf_full_joint_limits_and_four_actuators_plus_mimic() -> None:
    limits = coll_val.parse_urdf_joint_limits()
    for j in ("base_joint", "shoulder_joint", "elbow_joint", "gripper_joint"):
        assert j in limits
        assert limits[j]["lower_rad"] is not None
        assert limits[j]["upper_rad"] is not None
    assert limits["gripper_mimic_joint"]["mimic_joint"] == "gripper_joint"
    assert limits["gripper_mimic_joint"]["mimic_multiplier"] == -1.0


def test_full_urdf_range_sampled_including_exact_lower_and_upper_limits(tmp_path: Path) -> None:
    limits = coll_val.parse_urdf_joint_limits()
    out = tmp_path / "collision_clearance_report.json"
    coll_val.validate_collision_clearance(stl_dir=None, output_path=out)
    loaded = json.loads(out.read_text(encoding="utf-8"))

    assert loaded["fabrication_ready"] is False
    # Without STL meshes, must honestly report UNVERIFIED (never PASS!)
    assert loaded["summary"]["full_range_collision_status"] == "UNVERIFIED_NO_STL_MESHES_PROVIDED"
    assert loaded["summary"]["limit_violation_count"] == 0
    # Exact lower & upper limits must be present in sampling grid
    sr = loaded["sampling_resolution"]
    assert abs(sr["base_rad"][0] - limits["base_joint"]["lower_rad"]) < 1e-3
    assert abs(sr["base_rad"][-1] - limits["base_joint"]["upper_rad"]) < 1e-3
    assert abs(sr["shoulder_rad"][0] - limits["shoulder_joint"]["lower_rad"]) < 1e-3
    assert abs(sr["shoulder_rad"][-1] - limits["shoulder_joint"]["upper_rad"]) < 1e-3
    assert abs(sr["elbow_rad"][0] - limits["elbow_joint"]["lower_rad"]) < 1e-3
    assert abs(sr["elbow_rad"][-1] - limits["elbow_joint"]["upper_rad"]) < 1e-3
    assert abs(sr["gripper_rad"][0] - limits["gripper_joint"]["lower_rad"]) < 1e-3
    assert abs(sr["gripper_rad"][-1] - limits["gripper_joint"]["upper_rad"]) < 1e-3


def test_actual_transformed_mesh_collision_and_non_adjacent_self_collision() -> None:
    class _UnitCubeMesh:
        def __init__(self, size: float = 20.0) -> None:
            half = size / 2.0
            self.vertices = np.array(
                [[x, y, z] for x in (-half, half) for y in (-half, half) for z in (-half, half)],
                dtype=float,
            )
            self.bounds = np.array([[-half, -half, -half], [half, half, half]], dtype=float)

        def contains(self, pts: np.ndarray) -> np.ndarray:
            return np.all((pts >= self.bounds[0]) & (pts <= self.bounds[1]), axis=1)

    m_a = _UnitCubeMesh(20.0)
    m_b = _UnitCubeMesh(20.0)
    # Overlapping transforms -> collision detected
    T_a = np.eye(4, dtype=float)
    T_b_hit = np.eye(4, dtype=float)
    T_b_hit[0, 3] = 10.0  # overlaps by 10mm along X
    hit = coll_val._check_transformed_mesh_pair_collision(
        "forearm", m_a, T_a, "camera_mast_upper", m_b, T_b_hit, {"base_joint": 180.0}
    )
    assert hit is not None
    assert hit["validation_method"] == "transformed_stl_mesh_containment"
    assert hit["estimated_penetration_mm"] == 10.0
    assert hit["status"] == "FAIL"

    # Separated transforms -> no collision
    T_b_clear = np.eye(4, dtype=float)
    T_b_clear[0, 3] = 50.0
    clear = coll_val._check_transformed_mesh_pair_collision(
        "forearm", m_a, T_a, "camera_mast_upper", m_b, T_b_clear, {"base_joint": 0.0}
    )
    assert clear is None


def test_negative_out_of_limit_joint_mimic_desync_and_missing_stls(tmp_path: Path) -> None:
    limits = coll_val.parse_urdf_joint_limits()
    errs = coll_val.validate_joint_configuration(
        {
            "base_joint": 0.0,
            "shoulder_joint": 9.99,
            "elbow_joint": 0.0,
            "gripper_joint": 0.2,
            "gripper_mimic_joint": -0.2,
        },
        limits,
    )
    assert any("shoulder_joint" in e for e in errs)

    errs_mimic = coll_val.validate_joint_configuration(
        {
            "base_joint": 0.0,
            "shoulder_joint": 0.0,
            "elbow_joint": 0.0,
            "gripper_joint": 0.3,
            "gripper_mimic_joint": 0.3,
        },
        limits,
    )
    assert any("mimic desync" in e.lower() for e in errs_mimic)

    # World transform sanity for all 14 participating components
    c = geom_val.parse_scad_constants()
    transforms = coll_val.compute_component_world_transforms(
        {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": 0.0},
        c,
    )
    for comp in coll_val.PARTICIPATING_COMPONENTS:
        assert comp in transforms and transforms[comp].shape == (4, 4)
