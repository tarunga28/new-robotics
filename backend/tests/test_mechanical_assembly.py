"""Automated regression tests for VISION-X mechanical assembly, interfaces & tolerances (PR #14)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_mechanical_assembly as mech_val


def test_all_17_interfaces_separate_six_dimension_fields_and_honest_statuses(tmp_path: Path) -> None:
    out = tmp_path / "mechanical_validation_report.json"
    mech_val.validate_mechanical_assembly(output_path=out)
    loaded = json.loads(out.read_text(encoding="utf-8"))

    assert loaded["fabrication_ready"] is False
    expected_ids = {
        "shaft_to_bore_fit", "bearing_608zz_seat_fit", "servo_mounting_hole_alignment",
        "servo_pocket_dimensions", "screw_and_insert_bosses", "base_flange_alignment",
        "shoulder_pivot_alignment", "elbow_pivot_alignment", "forearm_wrist_mounting",
        "gripper_pivot_alignment", "finger_to_gripper_clearance", "camera_mounting_interface",
        "camera_post_foot_socket_fit", "camera_bracket_saddle_fit", "electronics_enclosure_lid_mating",
        "electronics_board_mounting_provisions", "electronics_enclosure_base_mounting",
    }
    assert loaded["summary"]["total_interfaces"] == 17
    assert loaded["summary"]["fail_count"] == 0
    # Overall status MUST NOT be PASS while worst-case tolerance interference or unverified hardware exists
    assert loaded["summary"]["overall_cad_fit_status"] == "UNVERIFIED"
    assert len(loaded["summary"]["worst_case_interference_interfaces"]) >= 1

    by_id = {i["id"]: i for i in loaded["interfaces"]}
    assert len(by_id) == 17
    assert set(by_id) == expected_ids
    for iface in loaded["interfaces"]:
        for field in (
            "nominal_dimensions_mm",
            "cad_derived_dimensions_mm",
            "measured_mesh_dimensions_mm",
            "designed_clearance_mm",
            "assumed_tolerance_mm",
            "measured_physical_dimensions_mm",
        ):
            assert field in iface
        assert iface["measured_physical_dimensions_mm"] is None
        # Critical rule: negative worst-case minimum clearance must NEVER be marked PASS
        if iface["tolerance_stackup"]["possible_interference_at_worst_case"]:
            assert iface["status"] != "PASS", f"{iface['id']} has negative worst-case clearance but was marked PASS"

    # Specific known worst-case interference interfaces must not be PASS
    assert by_id["bearing_608zz_seat_fit"]["status"] == "UNVERIFIED"
    assert by_id["elbow_pivot_alignment"]["status"] == "UNVERIFIED"
    assert by_id["electronics_enclosure_lid_mating"]["status"] == "UNVERIFIED"
    assert by_id["servo_pocket_dimensions"]["status"] == "UNVERIFIED"
    assert by_id["camera_mounting_interface"]["status"] == "UNVERIFIED"
    assert by_id["camera_post_foot_socket_fit"]["cad_derived_dimensions_mm"] == 20.5
    assert by_id["camera_bracket_saddle_fit"]["cad_derived_dimensions_mm"] == 20.5


def test_tolerance_config_separates_cad_fuse_epsilon_and_xy_z_bands() -> None:
    cfg = mech_val.load_tolerance_config()
    assert cfg["fabrication_ready"] is False
    assert cfg["cad_fuse_epsilon_role"] == "OPENSCAD_CSG_FUSION_ONLY_NOT_MATING_CLEARANCE"
    assert len(cfg["interfaces"]) == 9
    for iface in cfg["interfaces"].values():
        assert iface["measured_physical_mm"] is None

    # Worst-case stackup with two printed parts (+/-0.15 each)
    stack_xy = mech_val.evaluate_tolerance_stackup(0.25, 0.15, 0.15, axis_plane="XY")
    assert stack_xy["worst_case_min_clearance_mm"] == -0.05
    assert stack_xy["possible_interference_at_worst_case"] is True

    # Worst-case stackup with Z band (+/-0.10 each)
    stack_z = mech_val.evaluate_tolerance_stackup(0.25, 0.10, 0.10, axis_plane="Z")
    assert stack_z["worst_case_min_clearance_mm"] == 0.05
    assert stack_z["possible_interference_at_worst_case"] is False


def test_negative_bearing_servo_lid_and_shaft_interference_failures() -> None:
    # Negative shaft clearance -> FAIL
    bad_shaft = mech_val.validate_mechanical_assembly(c_override={"TOL_SHAFT_SLIDE": -0.1})
    assert {i["id"]: i for i in bad_shaft["interfaces"]}["shaft_to_bore_fit"]["status"] == "FAIL"

    # Negative bearing clearance -> FAIL
    bad_bearing = mech_val.validate_mechanical_assembly(c_override={"TOL_BEARING_SEAT": -0.05})
    assert {i["id"]: i for i in bad_bearing["interfaces"]}["bearing_608zz_seat_fit"]["status"] == "FAIL"

    # Negative lid / servo-pocket clearance -> FAIL
    bad_xy = mech_val.validate_mechanical_assembly(c_override={"TOL_XY": -0.05})
    by_id = {i["id"]: i for i in bad_xy["interfaces"]}
    assert by_id["electronics_enclosure_lid_mating"]["status"] == "FAIL"
    assert by_id["servo_pocket_dimensions"]["status"] == "FAIL"
    assert bad_xy["summary"]["overall_cad_fit_status"] == "FAIL"
