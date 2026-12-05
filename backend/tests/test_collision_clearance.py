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
    # Verify camera mount X expression
    assert abs(t["camera_mount"][0, 3] - (-(c["BASE_FLANGE_R"] + c["CAM_MAST_BRIDGE_L"]) + c["CAM_MAST_ARM_LEN"] - 10.0)) < 1e-6
    # Verify elbow_housing shares elbow rotation with forearm
    assert np.allclose(t["elbow_housing"], t["forearm"])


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
