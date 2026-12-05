"""Automated regression tests for VISION-X full-range triangle-mesh collision clearance (PR #14)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_cad_geometry as geom_val
import validate_collision_clearance as coll_val


class _TriMesh:
    """Minimal triangle-mesh fixture for deterministic unit tests."""

    def __init__(self, vertices: np.ndarray, faces: np.ndarray) -> None:
        self.vertices = np.asarray(vertices, dtype=float)
        self.faces = np.asarray(faces, dtype=int)
        self.bounds = np.array([self.vertices.min(axis=0), self.vertices.max(axis=0)], dtype=float)

    def contains(self, pts: np.ndarray) -> np.ndarray:
        return np.zeros(len(pts), dtype=bool)


def _make_box_trimesh(sx: float, sy: float, sz: float) -> _TriMesh:
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    v = np.array(
        [
            [-hx, -hy, -hz], [hx, -hy, -hz], [hx, hy, -hz], [-hx, hy, -hz],
            [-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz],
        ],
        dtype=float,
    )
    f = np.array(
        [
            [0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7],
            [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6],
            [1, 2, 6], [1, 6, 5], [3, 0, 4], [3, 4, 7],
        ],
        dtype=int,
    )
    return _TriMesh(v, f)


def test_intersecting_thin_solids_with_zero_contained_vertices_detected() -> None:
    """Two thin crossed plates where NEITHER mesh has a single vertex inside the other.

    A vertex-containment-only detector returns False (0 contained vertices);
    Möller triangle-triangle surface intersection MUST catch this collision.
    """
    plate_a = _make_box_trimesh(40.0, 2.0, 2.0)  # long along X
    plate_b = _make_box_trimesh(2.0, 40.0, 2.0)  # long along Y, crosses A at origin
    T = np.eye(4, dtype=float)
    # Confirm neither mesh has any vertex inside the other's AABB
    assert not np.any(np.all((plate_b.vertices >= plate_a.bounds[0]) & (plate_b.vertices <= plate_a.bounds[1]), axis=1))
    assert not np.any(np.all((plate_a.vertices >= plate_b.bounds[0]) & (plate_a.vertices <= plate_b.bounds[1]), axis=1))

    hit = coll_val.check_transformed_mesh_pair_collision(
        "plate_a", plate_a, T, "plate_b", plate_b, T, {"base_joint": 0.0}
    )
    assert hit is not None
    assert hit["validation_method"] == "moller_triangle_triangle_intersection"
    assert hit["status"] == "FAIL"


def test_genuinely_separated_meshes_report_no_collision() -> None:
    box_a = _make_box_trimesh(20.0, 20.0, 20.0)
    box_b = _make_box_trimesh(20.0, 20.0, 20.0)
    T_a = np.eye(4, dtype=float)
    T_b = np.eye(4, dtype=float)
    T_b[0, 3] = 45.0
    assert coll_val.check_transformed_mesh_pair_collision("a", box_a, T_a, "b", box_b, T_b, {}) is None


def test_exact_openscad_assembly_world_transforms() -> None:
    c = geom_val.parse_scad_constants()
    t = coll_val.compute_component_world_transforms(
        {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.5, "gripper_joint": 0.2},
        c,
    )
    assert len(t) == len(coll_val.PARTICIPATING_COMPONENTS) == 19
    # Verify exact RPi 5 & ESP32 assembly coordinates from vision_x_assembly.scad
    assert np.allclose(
        t["raspberry_pi_case"][:3, 3],
        [c["BASE_FLANGE_R"] + c["TRAY_BRIDGE_LEN"] + c["RPI5_TRAY_X"], c["RPI5_TRAY_Y"], -c["BASE_FLANGE_H"] + c["TRAY_THICKNESS"]],
    )
    assert np.allclose(
        t["esp32_case"][:3, 3],
        [c["BASE_FLANGE_R"] + c["TRAY_BRIDGE_LEN"] + c["ESP32_TRAY_X"], c["ESP32_TRAY_Y"], -c["BASE_FLANGE_H"] + c["TRAY_THICKNESS"]],
    )
    # Verify camera mast lower & upper world Z transforms
    assert abs(t["camera_mast_lower"][2, 3] - (-c["BASE_FLANGE_H"])) < 1e-6
    assert abs(t["camera_mast_upper"][2, 3] - (-c["BASE_FLANGE_H"] + c["CAM_MAST_SEGMENT_H"])) < 1e-6
    # Verify protective_cover sits at base-to-shoulder seam (Z = BASE_HEIGHT), clear of upper_arm/spacer
    assert abs(t["protective_cover"][2, 3] - c["BASE_HEIGHT"]) < 1e-6
    # Verify camera mount X expression
    assert abs(t["camera_mount"][0, 3] - (-(c["BASE_FLANGE_R"] + c["CAM_MAST_BRIDGE_L"]) + c["CAM_MAST_ARM_LEN"] - 10.0)) < 1e-6
    # Verify elbow_housing shares elbow rotation with forearm
    assert np.allclose(t["elbow_housing"], t["forearm"])


def test_bidirectional_solid_containment_detected() -> None:
    """Small mesh completely inside large mesh must be detected in BOTH directions (A in B and B in A)."""
    class _SolidBox(_TriMesh):
        def contains(self, pts: np.ndarray) -> np.ndarray:
            return np.all((pts >= self.bounds[0]) & (pts <= self.bounds[1]), axis=1)

    big = _SolidBox(_make_box_trimesh(40.0, 40.0, 40.0).vertices, _make_box_trimesh(40.0, 40.0, 40.0).faces)
    small = _SolidBox(_make_box_trimesh(4.0, 4.0, 4.0).vertices, _make_box_trimesh(4.0, 4.0, 4.0).faces)
    T = np.eye(4, dtype=float)
    # Forward: small (B) inside big (A)
    h1 = coll_val.check_transformed_mesh_pair_collision("big", big, T, "small", small, T, {})
    assert h1 is not None and h1["validation_method"] == "solid_vertex_containment_bidirectional"
    # Reverse: small (A) inside big (B)
    h2 = coll_val.check_transformed_mesh_pair_collision("small", small, T, "big", big, T, {})
    assert h2 is not None and h2["validation_method"] == "solid_vertex_containment_bidirectional"


def test_full_urdf_limits_and_negative_mimic_desync(tmp_path: Path) -> None:
    limits = coll_val.parse_urdf_joint_limits()
    out = tmp_path / "collision_clearance_report.json"
    coll_val.validate_collision_clearance(stl_dir=None, output_path=out)
    loaded = json.loads(out.read_text(encoding="utf-8"))

    assert loaded["fabrication_ready"] is False
    assert loaded["summary"]["full_range_collision_status"] == "UNVERIFIED_NO_STL_MESHES_PROVIDED"
    sr = loaded["sampling_resolution"]
    assert abs(sr["base_rad"][0] - limits["base_joint"]["lower_rad"]) < 1e-3
    assert abs(sr["base_rad"][-1] - limits["base_joint"]["upper_rad"]) < 1e-3
    assert abs(sr["shoulder_rad"][0] - limits["shoulder_joint"]["lower_rad"]) < 1e-3
    assert abs(sr["shoulder_rad"][-1] - limits["shoulder_joint"]["upper_rad"]) < 1e-3

    errs = coll_val.validate_joint_configuration(
        {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": 0.3, "gripper_mimic_joint": 0.3},
        limits,
    )
    assert any("mimic desync" in e.lower() for e in errs)


def test_nonfinite_joint_or_mimic_rejected() -> None:
    limits = coll_val.parse_urdf_joint_limits()
    cfg = {"base_joint": float("nan"), "shoulder_joint": 0.0, "elbow_joint": 0.0,
           "gripper_joint": 0.0, "gripper_mimic_joint": float("nan")}
    errors = coll_val.validate_joint_configuration(cfg, limits)
    assert any("not finite" in e for e in errors)
    assert any("mimic desync" in e.lower() for e in errors)


def test_sampling_preserves_exact_urdf_endpoints() -> None:
    limits = coll_val.parse_urdf_joint_limits()
    report = coll_val.validate_collision_clearance()
    for joint, key in (("base_joint", "base_rad"), ("shoulder_joint", "shoulder_rad"),
                       ("elbow_joint", "elbow_rad"), ("gripper_joint", "gripper_rad")):
        samples = report["sampling_resolution"][key]
        assert samples[0] == limits[joint]["lower_rad"]
        assert samples[-1] == limits[joint]["upper_rad"]
