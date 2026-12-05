"""Automated regression tests for VISION-X assembly & motion-range collision clearance (PR #14)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_cad_geometry as geom_val
import validate_collision_clearance as coll_val


def test_urdf_joint_limits_and_four_actuators_plus_mimic() -> None:
    limits = coll_val.parse_urdf_joint_limits()
    for j in ("base_joint", "shoulder_joint", "elbow_joint", "gripper_joint"):
        assert j in limits
        assert limits[j]["lower_rad"] is not None
        assert limits[j]["upper_rad"] is not None
    assert limits["gripper_mimic_joint"]["mimic_joint"] == "gripper_joint"
    assert limits["gripper_mimic_joint"]["mimic_multiplier"] == -1.0


def test_deterministic_motion_range_passes_without_unexpected_collisions(tmp_path: Path) -> None:
    out = tmp_path / "collision_clearance_report.json"
    report = coll_val.validate_collision_clearance(output_path=out)
    assert out.is_file()
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["fabrication_ready"] is False
    assert loaded["summary"]["evaluated_poses"] == 81
    assert loaded["summary"]["limit_violation_count"] == 0
    assert loaded["summary"]["collision_count"] == 0
    assert loaded["summary"]["status"] == "PASS"


def test_negative_out_of_limit_joint_and_mimic_desync_detected() -> None:
    limits = coll_val.parse_urdf_joint_limits()
    # Out-of-range shoulder joint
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

    # Mimic desync error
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


def test_negative_unintended_collision_and_missing_stl_detected(tmp_path: Path) -> None:
    c = geom_val.parse_scad_constants()
    # Deliberately drive arm down into the electronics tray/enclosures (+X, deep shoulder+elbow)
    collisions = coll_val.check_pose_collisions(
        {
            "base_joint": 0.0,
            "shoulder_joint": 1.45,
            "elbow_joint": 1.15,
            "gripper_joint": 0.0,
            "gripper_mimic_joint": 0.0,
        },
        c,
    )
    assert len(collisions) >= 1
    assert collisions[0]["estimated_penetration_mm"] > 0.0
    assert collisions[0]["status"] == "FAIL"

    # Missing STL directory check must FAIL
    rep = coll_val.validate_collision_clearance(stl_dir=tmp_path)
    assert rep["summary"]["missing_stl_count"] == 22
    assert rep["summary"]["status"] == "FAIL"
