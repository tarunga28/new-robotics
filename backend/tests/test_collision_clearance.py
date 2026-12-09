"""Automated regression tests for VISION-X full-range triangle-mesh collision clearance (PR #14)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import trimesh

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_cad_geometry as geom_val
import validate_collision_clearance as coll_val


class _TriMesh(trimesh.Trimesh):
    """Minimal triangle-mesh fixture for deterministic unit tests."""

    def __init__(self, vertices: np.ndarray, faces: np.ndarray) -> None:
        super().__init__(vertices=np.asarray(vertices, dtype=float), faces=np.asarray(faces, dtype=int), process=False)


def _make_box_trimesh(sx: float, sy: float, sz: float) -> _TriMesh:
    box = trimesh.creation.box(extents=(sx, sy, sz))
    return _TriMesh(box.vertices, box.faces)


def test_intersecting_thin_solids_with_zero_contained_vertices_detected() -> None:
    """Two thin crossed plates where NEITHER mesh has a single vertex inside the other.

    A vertex-containment-only detector returns False (0 contained vertices);
    Closed-solid intersection MUST catch this collision.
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
    assert hit["validation_method"] == "manifold_solid_boolean"
    assert hit["intersection_class"] == "PENETRATION"
    assert hit["status"] == "FAIL"


def test_genuinely_separated_meshes_report_no_collision() -> None:
    box_a = _make_box_trimesh(20.0, 20.0, 20.0)
    box_b = _make_box_trimesh(20.0, 20.0, 20.0)
    T_a = np.eye(4, dtype=float)
    T_b = np.eye(4, dtype=float)
    T_b[0, 3] = 45.0
    assert coll_val.check_transformed_mesh_pair_collision("a", box_a, T_a, "b", box_b, T_b, {}) is None


def test_zero_volume_touching_surfaces_are_classified_as_contact() -> None:
    box_a = _make_box_trimesh(20.0, 20.0, 20.0)
    box_b = _make_box_trimesh(20.0, 20.0, 20.0)
    T_a = np.eye(4, dtype=float)
    T_b = np.eye(4, dtype=float)
    T_b[0, 3] = 20.0
    result = coll_val.check_transformed_mesh_pair_collision("a", box_a, T_a, "b", box_b, T_b, {})
    assert result is not None
    assert result["intersection_class"] == "CONTACT"
    assert result["intersection_volume_mm3"] == 0.0
    assert result["intersection_volume_status"] == "ZERO_VOLUME_SURFACE_CONTACT"
    assert result["status"] == "CONTACT"


def test_boolean_sliver_below_volume_tolerance_is_contact() -> None:
    box_a = _make_box_trimesh(1.0, 1.0, 1.0)
    box_b = _make_box_trimesh(1.0, 1.0, 1.0)
    T_a = np.eye(4, dtype=float)
    T_b = np.eye(4, dtype=float)
    T_b[0, 3] = 0.995  # 0.005 mm^3 positive sliver
    result = coll_val.check_transformed_mesh_pair_collision("a", box_a, T_a, "b", box_b, T_b, {})
    assert result is not None
    assert result["intersection_volume_mm3"] < coll_val.BOOLEAN_VOLUME_TOLERANCE_MM3
    assert result["intersection_class"] == "CONTACT"
    assert result["intersection_volume_status"] == "SUB_TOLERANCE_POSITIVE_VOLUME"
    assert result["status"] == "CONTACT"


def test_nonwatertight_boolean_output_is_indeterminate_not_contact(monkeypatch) -> None:
    box_a = _make_box_trimesh(10.0, 10.0, 10.0)
    box_b = _make_box_trimesh(10.0, 10.0, 10.0)
    open_mesh = trimesh.Trimesh(
        vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]],
        faces=[[0, 1, 2]],
        process=False,
    )
    assert not open_mesh.is_watertight
    monkeypatch.setattr(trimesh.boolean, "intersection", lambda *args, **kwargs: open_mesh)
    result = coll_val.check_transformed_mesh_pair_collision(
        "a", box_a, np.eye(4), "b", box_b, np.eye(4), {}
    )
    assert result is not None
    assert result["intersection_class"] == "INDETERMINATE"
    assert result["status"] == "FAIL"


def test_positive_penetration_above_volume_tolerance_fails() -> None:
    box_a = _make_box_trimesh(1.0, 1.0, 1.0)
    box_b = _make_box_trimesh(1.0, 1.0, 1.0)
    T_a = np.eye(4, dtype=float)
    T_b = np.eye(4, dtype=float)
    T_b[0, 3] = 0.98  # 0.02 mm^3 positive intersection
    result = coll_val.check_transformed_mesh_pair_collision("a", box_a, T_a, "b", box_b, T_b, {})
    assert result is not None
    assert result["intersection_volume_mm3"] > coll_val.BOOLEAN_VOLUME_TOLERANCE_MM3
    assert result["intersection_class"] == "PENETRATION"
    assert result["status"] == "FAIL"


def test_exact_openscad_assembly_world_transforms() -> None:
    c = geom_val.parse_scad_constants()
    t = coll_val.compute_component_world_transforms(
        {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.5, "gripper_joint": 0.2},
        c,
    )
    assert set(coll_val.PARTICIPATING_COMPONENTS).issubset(t)
    assert set(coll_val.FIXED_SUPPORT_COMPONENTS).issubset(t)
    assert set(geom_val.EXPECTED_STL_TARGETS).issubset(t)
    assert len(t) == len(coll_val.PARTICIPATING_COMPONENTS) + len(coll_val.FIXED_SUPPORT_COMPONENTS) + 1
    assert all(np.isfinite(matrix).all() for matrix in t.values())
    assert all(np.allclose(matrix[3], [0, 0, 0, 1]) for matrix in t.values())
    # One enclosure base and one lid are located directly on the existing rear base flange.
    box = coll_val._T_trans(c["ELECTRONICS_ENCLOSURE_X"], c["ELECTRONICS_ENCLOSURE_Y"], c["ELECTRONICS_ENCLOSURE_Z"])
    assert np.allclose(t["electronics_tray"], box)
    assert np.allclose(t["electronics_enclosure_lid"], box @ coll_val._T_trans(0, 0, c["ELECTRONICS_ENCLOSURE_H"]))
    assert c["ELECTRONICS_ENCLOSURE_Z"] + c["ELECTRONICS_ENCLOSURE_H"] <= c["BASE_HEIGHT"]
    # Camera foot, bracket saddle, and mount share one independent 20mm post.
    assert abs(t["camera_mast_lower"][2, 3] - (-c["BASE_FLANGE_H"])) < 1e-6
    assert abs(t["camera_mast_lower"][1, 3] - c["CAM_FRAME_POST_OFFSET"]) < 1e-6
    assert abs(t["camera_mast_upper"][1, 3] - (c["CAM_FRAME_POST_OFFSET"] - c["CAMERA_BRACKET_LEN"])) < 1e-6
    assert abs(t["camera_mast_upper"][2, 3] - (c["CAM_FRAME_TOP_Z"] - 18.0)) < 1e-6
    # Verify protective_cover sits at base-to-shoulder seam (Z = BASE_HEIGHT), clear of upper_arm/spacer
    assert abs(t["protective_cover"][2, 3] - c["BASE_HEIGHT"]) < 1e-6
    expected_camera = coll_val._T_trans(0.0, c["CAM_FRAME_POST_OFFSET"] - c["CAMERA_BRACKET_LEN"], c["CAM_FRAME_TOP_Z"] - 8.0) @ coll_val._T_rot_z(np.pi / 2) @ coll_val._T_rot_y(np.deg2rad(c["CAM_TILT_DEG"])) @ coll_val._T_rot_x(np.pi)
    assert np.allclose(t["camera_mount"], expected_camera)
    # M3 stator remains proximal while its output/forearm rotates.
    assert not np.allclose(t["elbow_housing"], t["forearm"])


def test_gripper_finger_transforms_align_cad_pivots_with_preserved_urdf_origins() -> None:
    c = geom_val.parse_scad_constants()
    cfg = {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": np.pi / 4}
    t = coll_val.compute_component_world_transforms(cfg, c)
    body_t = t["gripper_body"]
    expected_left = body_t @ coll_val._T_trans(c["GRIPPER_FINGER_STACK_OFFSET_X"], c["GRIPPER_FINGER_Y_OFFSET"], c["GRIPPER_PIVOT_Z"]) @ coll_val._T_rot_x(np.pi / 4)
    expected_right = body_t @ coll_val._T_trans(-c["GRIPPER_FINGER_STACK_OFFSET_X"], -c["GRIPPER_FINGER_Y_OFFSET"], c["GRIPPER_PIVOT_Z"]) @ coll_val._T_rot_x(-np.pi / 4)
    assert np.allclose(t["gripper_left_finger"], expected_left)
    assert np.allclose(t["gripper_right_finger"], expected_right)
    urdf = coll_val.URDF_PATH.read_text(encoding="utf-8")
    assert 'origin xyz="0 0.018 0.03"' in urdf
    assert 'origin xyz="0 -0.018 0.03"' in urdf
    assert 'mimic joint="gripper_joint" multiplier="-1.0"' in urdf
    assert c["GRIPPER_PIVOT_Z"] == 30.0
    assert c["GRIPPER_FINGER_PIVOT_LOCAL_Z"] == 0.0


def test_elbow_stator_housing_stays_on_proximal_upper_arm() -> None:
    c = geom_val.parse_scad_constants()
    base = {"base_joint": 0.2, "shoulder_joint": -0.3, "elbow_joint": 0.0, "gripper_joint": 0.1}
    bent = {**base, "elbow_joint": 0.8}
    t0 = coll_val.compute_component_world_transforms(base, c)
    t1 = coll_val.compute_component_world_transforms(bent, c)
    assert np.allclose(t0["elbow_housing"], t0["upper_arm"] @ coll_val._T_trans(0, 0, c["UPPER_ARM_LEN"]))
    assert np.allclose(t1["elbow_housing"], t1["upper_arm"] @ coll_val._T_trans(0, 0, c["UPPER_ARM_LEN"]))
    assert np.allclose(t0["elbow_housing"], t1["elbow_housing"])
    assert not np.allclose(t0["forearm"], t1["forearm"])
    assert np.allclose(t0["forearm"][:3, 3], t1["forearm"][:3, 3])
    assert not np.allclose(t0["forearm"][:3, :3], t1["forearm"][:3, :3])


def test_collision_scene_models_all_stls_and_camera_composite_explicitly() -> None:
    c = geom_val.parse_scad_constants()
    transforms = coll_val.compute_component_world_transforms(
        {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": 0.0}, c
    )
    instances = coll_val.build_collision_instances(transforms)
    scene_meshes = {item["mesh_name"] for item in instances}
    assert set(geom_val.EXPECTED_STL_TARGETS) - scene_meshes == set(coll_val.CAMERA_COMPOSITE_PARTS)
    assert len(instances) == 16  # 15 robot/base/electronics instances plus the camera support composite.
    assert coll_val.DOCUMENTED_MATING_CONTACTS  # annotations only; no pair is excluded from penetration checks.


def test_component_transform_rejects_missing_joint_and_invalid_constants() -> None:
    c = geom_val.parse_scad_constants()
    cfg = {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": 0.0}
    with np.testing.assert_raises_regex(ValueError, "missing required joints"):
        coll_val.compute_component_world_transforms({"base_joint": 0.0}, c)
    with np.testing.assert_raises_regex(ValueError, "missing required values"):
        coll_val.compute_component_world_transforms(cfg, {"BASE_HEIGHT": c["BASE_HEIGHT"]})
    cfg["shoulder_joint"] = float("nan")
    with np.testing.assert_raises_regex(ValueError, "invalid joint configuration"):
        coll_val.compute_component_world_transforms(cfg, c)


def test_homogeneous_transform_rejects_nonrigid_matrices() -> None:
    bad = np.eye(4)
    bad[0, 0] = 2.0
    with np.testing.assert_raises_regex(ValueError, "not orthonormal"):
        coll_val.validate_homogeneous_transform(bad, "bad_fixture")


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
    assert h1 is not None and h1["intersection_class"] == "PENETRATION"
    # Reverse: small (A) inside big (B)
    h2 = coll_val.check_transformed_mesh_pair_collision("small", small, T, "big", big, T, {})
    assert h2 is not None and h2["intersection_class"] == "PENETRATION"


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
