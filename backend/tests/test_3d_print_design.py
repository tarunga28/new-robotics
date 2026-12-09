"""Automated tests for VISION-X 3D-printable robot design, CAD, BOM, URDF/MJCF, and regression."""

from __future__ import annotations

import copy
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_3d_print_design as validator  # noqa: E402


def test_3d_print_config_and_full_validation_passes() -> None:
    report = validator.validate_all()
    assert report["valid"] is True
    assert report["errors"] == []
    assert report["printable_component_count"] == 18
    assert report["fabrication_ready"] is False
    assert report["bom_counts"] == {
        "3D_PRINT": 18,
        "PURCHASE_ELECTRONICS": 8,
        "PURCHASE_METAL_HARDWARE": 5,
        "OPTIONAL": 2,
    }


def test_invalid_dimensions_and_fits_are_caught(tmp_path: Path) -> None:
    cfg = validator.load_yaml(validator.PRINT_CFG_PATH)
    bad = copy.deepcopy(cfg)
    bad["robot_dimensions_mm"]["upper_arm_length"] = -10.0
    bad["robot_dimensions_mm"]["structural_wall_thickness"] = 0.5
    bad["hardware_interfaces_mm"]["bearing_main"]["outer_diameter"] = 6.0
    bad["hardware_interfaces_mm"]["shaft_main"]["diameter"] = 12.0
    bad["hardware_interfaces_mm"]["fasteners"]["m3_clearance_diameter"] = 2.0
    bad["hardware_interfaces_mm"]["servo_standard"]["flange_length"] = 20.0
    bad["metadata"]["fabrication_ready"] = True

    bad_cfg_path = tmp_path / "bad_3d_printing.yaml"
    bad_cfg_path.write_text(yaml.safe_dump(bad), encoding="utf-8")

    report = validator.validate_all(print_cfg_path=bad_cfg_path)
    assert report["valid"] is False
    joined = "\n".join(report["errors"])
    assert "upper_arm_length" in joined
    assert "structural_wall_thickness" in joined
    assert "bearing_main" in joined
    assert "shaft_main" in joined
    assert "m3_clearance_diameter" in joined
    assert "flange_length" in joined
    assert "fabrication_ready" in joined


def test_cad_source_files_and_shared_parameters_exist() -> None:
    cfg = validator.load_yaml(validator.PRINT_CFG_PATH)
    shared_scad = REPO_ROOT / "robot" / "cad" / "config" / "print_dimensions.scad"
    assert shared_scad.is_file()
    assembly_scad = REPO_ROOT / "robot" / "cad" / "assembly" / "vision_x_assembly.scad"
    assert assembly_scad.is_file()
    for comp in cfg["printable_components"]:
        cad_file = REPO_ROOT / comp["cad_file"]
        assert cad_file.is_file(), f"Missing CAD file: {cad_file}"
        assert "print_dimensions.scad" in cad_file.read_text(encoding="utf-8")


def test_structural_moments_and_incomplete_status() -> None:
    cfg = validator.load_yaml(validator.PRINT_CFG_PATH)
    s = validator.compute_provisional_static_moments(cfg)
    assert s["status"] == "INCOMPLETE"
    assert s["payload_rating_kg"] == "TBD"
    assert s["shoulder_static_gravity_moment_nm_no_payload"] > s["elbow_static_gravity_moment_nm_no_payload"] > 0.0
    assert len(s["missing_inputs"]) >= 4


def test_export_script_refuses_unverified_fabrication_export() -> None:
    res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "export_cad_stl.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 2
    assert "fabrication_ready is false" in res.stderr


def test_base_flange_radial_wall_thickness_meets_minimum() -> None:
    cfg = validator.load_yaml(validator.PRINT_CFG_PATH)
    dims = cfg["robot_dimensions_mm"]
    m4_d = float(cfg["hardware_interfaces_mm"]["fasteners"]["m4_clearance_diameter"])
    min_wall = float(cfg["tolerances_mm"]["minimum_wall_thickness"])
    radial_wall = float(dims["base_flange_radius"]) - (float(dims["base_bolt_circle_radius"]) + m4_d / 2.0)
    assert dims["base_flange_radius"] >= 74.0
    assert dims["base_bolt_circle_radius"] == 66.5
    assert abs(radial_wall - 5.35) < 1e-6
    assert radial_wall >= min_wall


def test_all_scad_constants_defined_in_print_dimensions() -> None:
    import audit_cad_manufacturing as auditor

    dims_path = REPO_ROOT / "robot" / "cad" / "config" / "print_dimensions.scad"
    defined = auditor.extract_defined_constants(dims_path)
    assert "BASE_FLANGE_R" in defined
    assert "BASE_BOLT_CIRCLE_R" in defined
    for scad_path in sorted((REPO_ROOT / "robot" / "cad").rglob("*.scad")):
        res = auditor.audit_scad_file(scad_path, defined)
        assert res["static_ok"] is True, f"SCAD audit failed for {scad_path}: {res['issues']}"
        assert res["undefined_constants"] == []


def test_coaxial_shoulder_and_elbow_joint_alignment_in_cad() -> None:
    shoulder_txt = (REPO_ROOT / "robot" / "cad" / "arm" / "shoulder_housing.scad").read_text(encoding="utf-8")
    upper_txt = (REPO_ROOT / "robot" / "cad" / "arm" / "upper_arm.scad").read_text(encoding="utf-8")
    elbow_txt = (REPO_ROOT / "robot" / "cad" / "arm" / "elbow_housing.scad").read_text(encoding="utf-8")
    forearm_txt = (REPO_ROOT / "robot" / "cad" / "arm" / "forearm.scad").read_text(encoding="utf-8")
    assembly_txt = (REPO_ROOT / "robot" / "cad" / "assembly" / "vision_x_assembly.scad").read_text(encoding="utf-8")

    # Shoulder coaxial at local Z = TURRET_HEIGHT (shoulder_housing) and local Z = 0 (upper_arm)
    assert "translate([0, TURRET_RADIUS + 1, TURRET_HEIGHT])" in shoulder_txt
    assert "translate([0, UPPER_ARM_D / 2 + 1, 0])" in upper_txt
    assert "ELBOW_BEAM_END_SETBACK" in upper_txt
    assert "UPPER_ARM_LEN - ELBOW_BEAM_END_SETBACK" in upper_txt
    # Elbow axis remains at the unchanged upper-arm link datum; bearing, shaft
    # passage and moving-root bores are coaxial at local z=0 in the new carrier.
    assert "translate([0, carrier_y0, 0])" in elbow_txt
    assert "cylinder(d = ELBOW_BEARING_SEAT_D" in elbow_txt
    assert "cylinder(d = ELBOW_SHAFT_BORE_D" in forearm_txt
    assert "ELBOW_FOREARM_ROOT_Z" in forearm_txt
    # Assembly integrates electronics_tray and camera_mast + visibility toggles
    assert "electronics_tray()" in assembly_txt
    assert "camera_mast()" in assembly_txt
    assert "SHOW_BASE" in assembly_txt and "EXPLODED_VIEW" in assembly_txt


def test_articulated_preview_pose_and_clearances() -> None:
    import math

    assembly_txt = (REPO_ROOT / "robot" / "cad" / "assembly" / "vision_x_assembly.scad").read_text(encoding="utf-8")
    assert "base_angle_deg     = 0;" in assembly_txt
    assert "shoulder_angle_deg = 30;" in assembly_txt
    assert "elbow_angle_deg    = 45;" in assembly_txt
    assert "gripper_angle_deg  = 15;" in assembly_txt

    # Verify clearance above electronics enclosures at (0, 30 deg, 45 deg, 15 deg)
    sh = math.radians(30.0)
    el = math.radians(45.0)
    elbow_z = 110.0 + 150.0 * math.cos(sh)
    wrist_z = elbow_z + 130.0 * math.cos(sh + el)
    electronics_top_z = 30.0  # approximate max Z of RPi/ESP32 enclosures on tray
    assert wrist_z > electronics_top_z + 200.0


def test_printed_camera_adapters_fit_printer_build_volume() -> None:
    cfg = validator.load_yaml(validator.PRINT_CFG_PATH)
    bv = cfg["printer_build_volume_mm"]
    assert bv["status"] == "UNVERIFIED"
    assert bv["camera_printed_adapter_max_extent_mm"] <= min(bv["x"], bv["y"], bv["z"])
    mast_txt = (REPO_ROOT / "robot" / "cad" / "electronics" / "camera_mast.scad").read_text(encoding="utf-8")
    assert "module camera_mast_lower()" in mast_txt
    assert "module camera_mast_upper()" in mast_txt


def test_mechanical_interface_geometry_validation() -> None:
    import validate_cad_geometry as geom_val

    res = geom_val.validate_geometry(render_meshes=False)
    assert res["mathematical_checks_status"] == "PASS"
    assert res["mesh_verification_status"] == "NOT RUN"
    assert res["openscad_cli_geometry_verified"] is False
    assert res["enclosure_mounts_align_base_bolt_pair"] is True
    assert res["camera_clamp_holes_clear"] is True
    assert res["electronics_enclosure"]["raspberry_pi_5_outline_fits"] is True
    assert res["electronics_enclosure"]["esp32_devkit_outline_fits"] is True
    assert res["electronics_enclosure"]["one_enclosure_one_lid"] is True
    assert res["lid_mounting_validation"]["lid_wall_ok"] is True
    assert res["lid_mounting_validation"]["outer_wall_mm"] == 2.5
    assert res["support_layout"]["camera_post_nearest_clamp_radius_mm"] >= (
        res["support_layout"]["configured_workspace_radial_bound_mm"]
        + res["support_layout"]["support_clearance_mm"]
    )
    assert res["support_layout"]["camera_vertical_clearance_mm"] > 0.0
    assert res["support_layout"]["camera_support_type"] == "independent_single_post_short_bracket_compact_foot"
    assert res["support_layout"]["camera_bracket_length_mm"] == 100.0
    assert res["support_layout"]["fits_printer_build_z"] is True
    assert res["fabrication_ready"] is False


def test_find_openscad_cli_accepts_native_posix_executable(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import validate_cad_geometry as geom_val

    executable = tmp_path / "openscad"
    executable.write_text("test executable placeholder", encoding="utf-8")
    monkeypatch.setattr(geom_val.shutil, "which", lambda name: str(executable) if name == "openscad" else None)
    monkeypatch.setattr(geom_val.sys, "platform", "linux")
    monkeypatch.setattr(Path, "is_file", lambda path: path == executable)

    assert geom_val.find_openscad_cli() == str(executable)


def test_ray_intersection_unpacks_three_tuple_and_exit_code_fails_on_not_run() -> None:
    import validate_cad_geometry as geom_val

    class _FakeRay:
        def intersects_location(self, ray_origins, ray_directions):
            # Trimesh returns a 3-tuple: (locations, index_ray, index_tri)
            return ([[0.0, 0.0, 0.0]], [2], [0])

    class _FakeMesh:
        ray = _FakeRay()

    blocked = geom_val.check_clear_ray_paths(_FakeMesh(), [[0, 0, -10]], [[0, 0, 1]])
    assert blocked == [2]

    # When --render-meshes is requested without OpenSCAD installed, exit code MUST be 1 (never 0)
    res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "validate_cad_geometry.py"), "--render-meshes"],
        capture_output=True,
        text=True,
        check=False,
    )
    if geom_val.find_openscad_cli() is None:
        assert res.returncode == 1


def test_crash_resistant_mesh_inspection_and_all_19_targets(tmp_path: Path) -> None:
    import numpy as np
    import validate_cad_geometry as geom_val

    c = geom_val.parse_scad_constants()
    assert len(geom_val.EXPECTED_STL_TARGETS) == 19
    assert len(geom_val.NEW_12_STL_TARGETS) == 12

    class _FakeMesh:
        def __init__(self, watertight: bool, volume: float, bodies: int, extents=(20.0, 20.0, 20.0), fail_split=False):
            self.vertices = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
            self.faces = np.array([[0, 1, 2]])
            self.is_watertight = watertight
            self.volume = volume
            self.extents = np.array(extents)
            self._bodies = bodies
            self._fail_split = fail_split

        def split(self, only_watertight=False, engine="scipy"):
            if self._fail_split:
                raise ImportError("no graph engines available!")
            return [object()] * self._bodies

    # Single-body watertight passes
    ok = geom_val.inspect_loaded_mesh("electronics_tray", _FakeMesh(True, 100.0, 1), c)
    assert ok["status"] == "PASS"

    # Non-watertight fails with explicit category
    nw = geom_val.inspect_loaded_mesh("electronics_tray", _FakeMesh(False, 100.0, 1), c)
    assert nw["status"] == "FAIL" and nw["failure_category"] == "non_watertight_geometry"

    # Unexpected 2 bodies fails for single-body target, but passes for intentional multi-body camera_mast
    disc = geom_val.inspect_loaded_mesh("electronics_tray", _FakeMesh(True, 100.0, 2), c)
    assert disc["status"] == "FAIL" and disc["failure_category"] == "disconnected_components"
    multi_ok = geom_val.inspect_loaded_mesh("camera_mast", _FakeMesh(True, 100.0, 2, extents=(180.0, 110.0, 320.0)), c)
    assert multi_ok["status"] == "PASS" and multi_ok["intentional_multi_body"] is True
    assert multi_ok["single_part_printable"] is False
    assert multi_ok["fits_printer_build_volume"] is None
    assert multi_ok["build_volume_status"] == "NOT_APPLICABLE_SPLIT_INTO_SEGMENTS"

    # Missing graph backend is caught cleanly without crashing
    no_graph = geom_val.inspect_loaded_mesh("electronics_tray", _FakeMesh(True, 100.0, 1, fail_split=True), c)
    assert no_graph["status"] == "FAIL" and no_graph["exception_type"] == "ImportError"

    # All current production targets are represented even when NOT RUN.
    assert len(geom_val.EXPECTED_STL_TARGETS) == 19
    report = geom_val.validate_geometry(render_meshes=False, output_dir=tmp_path)
    assert set(report["mesh_verification"]["renders"].keys()) == set(geom_val.EXPECTED_STL_TARGETS)
    assert set(report["mesh_verification"]["meshes"].keys()) == set(geom_val.EXPECTED_STL_TARGETS)


def test_unified_electronics_enclosure_and_board_mounting(tmp_path: Path) -> None:
    import shutil
    import validate_cad_geometry as geom_val

    c = geom_val.parse_scad_constants()
    assert c["CAD_FUSE_EPSILON"] == 0.2
    # Pi 5 known hole pattern is built into the combined enclosure; ESP32 uses adjustable edge rails.
    assert c["WALL_ENCLOSURE"] >= c["MIN_WALL"]
    assert c["RPI5_STANDOFF_H"] == 5.0
    assert c["RPI5_HOLE_D"] == 2.75
    box_txt = (REPO_ROOT / "robot" / "cad" / "electronics" / "electronics_tray.scad").read_text(encoding="utf-8")
    assert "module electronics_enclosure_base()" in box_txt
    assert "module electronics_enclosure_lid()" in box_txt
    assert "RPI5_HOLE_X" in box_txt and "RPI5_HOLE_Y" in box_txt
    assert "ESP32_BOARD_X" in box_txt and "ESP32_RAIL_CLEARANCE" in box_txt
    assert "ENCLOSURE_SERVICE_W" in box_txt and "ENCLOSURE_CABLE_SLOT_W" in box_txt
    assert "ENCLOSURE_VENT_SLOT_W" in box_txt

    import validate_cad_geometry as geom_val
    openscad_bin = geom_val.find_openscad_cli()
    if openscad_bin is not None:
        import numpy as np
        import trimesh

        stl_path = tmp_path / "electronics_enclosure_base.stl"
        proc = subprocess.run(
            [openscad_bin, "--hardwarnings", "-o", str(stl_path), str(REPO_ROOT / "robot/cad/electronics/electronics_tray.scad")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        mesh = trimesh.load(str(stl_path), force="mesh")
        assert mesh.is_watertight
        assert mesh.volume > 0.0
        parts = mesh.split(only_watertight=False, engine="scipy")
        assert len(parts) == 1, f"Expected 1 fused component, got {len(parts)}"


def test_urdf_mujoco_kinematics_and_simulation_compatibility() -> None:
    from app.kinematics.forward_kinematics import ForwardKinematicsEngine
    from app.robot import load_urdf
    from app.simulation import shared_simulation_engine

    model = load_urdf(validator.URDF_PATH)
    assert len(model.actuated_joints) == 4

    fk = ForwardKinematicsEngine(model)
    pose = fk.calculate_link_transform(
        "gripper_base_link",
        {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": 0.0},
    )
    # 0.05 + 0.06 + 0.15 + 0.13 = 0.39 m
    assert abs(pose.z - 0.39) < 1e-6

    shared_simulation_engine.initialize()
    shared_simulation_engine.reset()
    shared_simulation_engine.step()


def test_all_consolidated_targets_have_explicit_non_generic_orientations() -> None:
    import validate_cad_geometry as geom_val

    assert len(geom_val.EXPECTED_STL_TARGETS) == 19
    config = validator.load_yaml(validator.PRINT_CFG_PATH)
    print_ids = {component["id"] for component in config["printable_components"]}
    assert len(print_ids) == 18
    assert set(geom_val.EXPECTED_STL_TARGETS) - print_ids == {"camera_mast"}
    assert {item["id"] for item in config["assembly_reference_components"]} == {"camera_mast"}
    forbidden = {"split_or_subcomponent", "unspecified", "UNCONFIGURED_ORIENTATION", ""}
    for target in geom_val.EXPECTED_STL_TARGETS:
        assert target in geom_val.TARGET_PRINT_ORIENTATIONS, f"Missing orientation for {target}"
        spec = geom_val.TARGET_PRINT_ORIENTATIONS[target]
        orient = spec["intended_print_orientation"]
        assert orient not in forbidden, f"Generic/invalid orientation '{orient}' for {target}"
        if target == "camera_mast":
            assert orient == "assembled_non_printable_reference"
            assert spec["printable"] is False
            assert spec["rotation_deg"] is None
        else:
            assert spec["printable"] is True
            assert isinstance(spec["rotation_deg"], list) and len(spec["rotation_deg"]) == 3


def test_orientation_aware_build_volume_validation() -> None:
    import numpy as np
    import validate_cad_geometry as geom_val

    class _FakeBoxMesh:
        def __init__(self, extents: list[float]) -> None:
            self.extents = np.array(extents, dtype=float)
            self.vertices = np.array([[0.0, 0.0, 0.0], extents], dtype=float)
            self.faces = np.array([[0, 1, 0]], dtype=int)
            self.volume = float(extents[0] * extents[1] * extents[2])
            self.is_watertight = True

        def split(self, only_watertight: bool = False, engine: str | None = None) -> list[Any]:
            return [self]

    c = geom_val.parse_scad_constants()
    # 1) Fits in original orientation (base_housing: rotation [0, 0, 0])
    m_fit = _FakeBoxMesh([120.0, 120.0, 50.0])
    res_fit = geom_val.inspect_loaded_mesh("base_housing", m_fit, c)
    assert res_fit["status"] == "PASS"
    assert res_fit["orientation_transform_deg"] == [0, 0, 0]
    assert res_fit["original_extents_mm"] == [120.0, 120.0, 50.0]
    assert res_fit["transformed_extents_mm"] == [120.0, 120.0, 50.0]
    assert res_fit["fits_printer_build_volume"] is True

    # 2) Fits ONLY after allowed rotation (upper_arm: [0, 90, 0] lays Z onto X)
    c_tight_z = dict(c, PRINTER_BUILD_X=220.0, PRINTER_BUILD_Y=220.0, PRINTER_BUILD_Z=150.0)
    m_rot = _FakeBoxMesh([35.0, 35.0, 174.0])
    res_rot = geom_val.inspect_loaded_mesh("upper_arm", m_rot, c_tight_z)
    assert res_rot["status"] == "PASS"
    assert res_rot["orientation_transform_deg"] == [0, 90, 0]
    assert res_rot["original_extents_mm"] == [35.0, 35.0, 174.0]
    assert res_rot["transformed_extents_mm"] == [174.0, 35.0, 35.0]
    assert res_rot["fits_printer_build_volume"] is True

    # 3) Fails when permitted orientation does NOT fit (must NOT sort dimensions!)
    m_no_sort = _FakeBoxMesh([35.0, 35.0, 174.0])
    res_fail_orient = geom_val.inspect_loaded_mesh("base_housing", m_no_sort, c_tight_z)
    assert res_fail_orient["status"] == "FAIL"
    assert res_fail_orient["failure_category"] == "build_volume_failure"
    assert res_fail_orient["fits_printer_build_volume"] is False

    # 4) Fails when oversized in all axes
    m_huge = _FakeBoxMesh([260.0, 260.0, 260.0])
    res_huge = geom_val.inspect_loaded_mesh("upper_arm", m_huge, c)
    assert res_huge["status"] == "FAIL"
    assert res_huge["failure_category"] == "build_volume_failure"
    assert res_huge["fits_printer_build_volume"] is False


def test_upper_arm_and_forearm_closed_tube_cable_ports_and_min_wall() -> None:
    import validate_cad_geometry as geom_val

    c = geom_val.parse_scad_constants()
    port_d = 8.0
    # Remaining face material around Ø8mm cable port on upper_arm (35mm) and forearm (30mm)
    upper_arm_flange = (c["UPPER_ARM_W"] - port_d) / 2.0
    forearm_flange = (c["FOREARM_W"] - port_d) / 2.0
    assert upper_arm_flange == 13.5 and upper_arm_flange >= c["WALL_STRUCTURAL"]
    assert forearm_flange == 11.0 and forearm_flange >= c["WALL_STRUCTURAL"]
    assert c["WALL_STRUCTURAL"] >= c["MIN_WALL"]

    upper_txt = (REPO_ROOT / "robot" / "cad" / "arm" / "upper_arm.scad").read_text(encoding="utf-8")
    forearm_txt = (REPO_ROOT / "robot" / "cad" / "arm" / "forearm.scad").read_text(encoding="utf-8")
    assert "cylinder(d = 8.0, h = WALL_STRUCTURAL + 2)" in upper_txt
    assert "cylinder(d = 8.0, h = WALL_STRUCTURAL + 2)" in forearm_txt
    assert "Side cable-routing access slot" not in upper_txt
    assert "Side cable-routing access slot" not in forearm_txt


def test_elbow_joint_parametric_clearances_and_shoulder_bearing_ligament() -> None:
    import validate_cad_geometry as geom_val

    c = geom_val.parse_scad_constants()
    assert c["ELBOW_BEAM_END_SETBACK"] - c["ELBOW_PIVOT_BOSS_D"] / 2 >= c["MIN_WALL"]
    assert c["ELBOW_FOREARM_ROOT_Z"] > 0
    # At +/-90 degrees, root half-width remains distal to the proximal beam end.
    assert c["ELBOW_BEAM_END_SETBACK"] - c["FOREARM_W"] / 2 > 0
    carrier_gap = c["UPPER_ARM_D"] / 2 + c["ELBOW_CARRIER_CLEARANCE"] - c["FOREARM_D"] / 2
    assert carrier_gap >= c["ELBOW_CARRIER_CLEARANCE"]
    assert c["ELBOW_BEARING_SEAT_D"] > c["BEARING_OD"]
    assert c["ELBOW_SHAFT_BORE_D"] > c["SHAFT_D"]
    assert c["ELBOW_BEARING_CARRIER_D"] > c["ELBOW_RETENTION_GROOVE_D"]
    assert (c["ELBOW_BEARING_CARRIER_D"] - c["ELBOW_RETENTION_GROOVE_D"]) / 2 >= c["MIN_WALL"]
    assert c["ELBOW_RETENTION_GROOVE_W"] > 0
    assert c["ELBOW_CARRIER_WALL"] >= c["MIN_WALL"]
    servo_case_z = max(
        c["SERVO_STD_L"] + 2 * c["WALL_STRUCTURAL"],
        c["SERVO_STD_HOLE_X"] + c["SERVO_STD_HOLE_D"]
        + c["TOL_FASTENER"] + 2 * c["MIN_WALL"],
    )
    stator_hole_ligament = (
        servo_case_z - c["SERVO_STD_HOLE_X"]
        - (c["SERVO_STD_HOLE_D"] + c["TOL_FASTENER"])
    ) / 2
    assert stator_hole_ligament + 1e-9 >= c["MIN_WALL"]
    bearing_envelope = c["BEARING_OD"] + c["TOL_BEARING_SEAT"]
    shoulder_ligament = (c["SHOULDER_CLEVIS_HEIGHT"] - bearing_envelope) / 2
    assert shoulder_ligament >= c["MIN_WALL"]


def test_gripper_fingers_rib_fusion_pivot_bore_and_grip_pad_recess() -> None:
    import validate_cad_geometry as geom_val

    c = geom_val.parse_scad_constants()
    assert c["CAD_FUSE_EPSILON"] == 0.2
    # Pivot bore is centered on the preserved URDF link origin; the outer boss
    # carries material below that origin while clearing the mating body sweep.
    assert c["GRIPPER_FINGER_PIVOT_LOCAL_Z"] == 0.0
    assert c["GRIPPER_PIVOT_BOSS_D"] > c["M3_CLEARANCE_D"]
    left_txt = (REPO_ROOT / "robot" / "cad" / "gripper" / "gripper_left_finger.scad").read_text(encoding="utf-8")
    right_txt = (REPO_ROOT / "robot" / "cad" / "gripper" / "gripper_right_finger.scad").read_text(encoding="utf-8")
    for txt in (left_txt, right_txt):
        assert "2.5 + CAD_FUSE_EPSILON" in txt
        assert "cylinder(d = M3_CLEARANCE_D, h = GRIPPER_FINGER_X + 2)" in txt
        assert "GRIPPER_PIVOT_BOSS_D" in txt
        assert "GRIPPER_PAD_RECESS" in txt


def test_nominal_vs_measured_wall_thickness_separation() -> None:
    import numpy as np
    import validate_cad_geometry as geom_val

    class _FakeRayEngine:
        def __init__(self, actual_wall: float) -> None:
            self._w = actual_wall

        def intersects_location(self, ray_origins: Any, ray_directions: Any) -> tuple[Any, Any, Any]:
            # Simulate a hollow 35x35 box with actual wall thickness = self._w (e.g. 2.5mm != nominal 3.2mm)
            d = ray_directions[0]
            if d[0] > 0.5:
                pts = np.array([[0.0, 17.5, 87.0], [self._w, 17.5, 87.0], [35.0 - self._w, 17.5, 87.0], [35.0, 17.5, 87.0]])
            else:
                pts = np.array([[17.5, 0.0, 87.0], [17.5, self._w, 87.0], [17.5, 35.0 - self._w, 87.0], [17.5, 35.0, 87.0]])
            return pts, np.zeros(len(pts), dtype=int), np.zeros(len(pts), dtype=int)

    class _FakeRayBoxMesh:
        def __init__(self, extents: list[float], actual_wall: float | None = None) -> None:
            self.extents = np.array(extents, dtype=float)
            self.bounds = np.array([[0.0, 0.0, 0.0], extents], dtype=float)
            self.vertices = np.array([[0.0, 0.0, 0.0], extents], dtype=float)
            self.faces = np.array([[0, 1, 0]], dtype=int)
            self.volume = float(extents[0] * extents[1] * extents[2])
            self.is_watertight = True
            if actual_wall is not None:
                self.ray = _FakeRayEngine(actual_wall)

        def split(self, only_watertight: bool = False, engine: str | None = None) -> list[Any]:
            return [self]

    c = geom_val.parse_scad_constants()
    # 1) Non-arm part: nominal is 3.2mm, measured MUST be None (never invented)
    res_base = geom_val.inspect_loaded_mesh("base_housing", _FakeRayBoxMesh([120.0, 120.0, 50.0]), c)
    assert "min_wall_thickness_mm" not in res_base
    assert res_base["configured_nominal_wall_thickness_mm"] == 3.2
    assert res_base["measured_min_wall_thickness_mm"] is None
    assert res_base["wall_measurement_method"] == "not_measured"

    # 2) upper_arm with actual mesh wall 2.5mm != nominal 3.2mm -> reports 2.5mm measured, 3.2mm nominal
    res_arm = geom_val.inspect_loaded_mesh("upper_arm", _FakeRayBoxMesh([35.0, 35.0, 174.0], actual_wall=2.5), c)
    assert res_arm["configured_nominal_wall_thickness_mm"] == 3.2
    assert res_arm["measured_min_wall_thickness_mm"] == 2.5
    assert res_arm["wall_measurement_method"] == "stl_ray_cast_cross_section"
