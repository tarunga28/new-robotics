"""Automated regression tests for VISION-X mechanical assembly, interfaces & tolerances (PR #14)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_mechanical_assembly as mech_val


def test_all_16_mechanical_interfaces_and_honest_statuses(tmp_path: Path) -> None:
    out = tmp_path / "mechanical_validation_report.json"
    report = mech_val.validate_mechanical_assembly(output_path=out)
    assert out.is_file()
    loaded = json.loads(out.read_text(encoding="utf-8"))

    assert loaded["fabrication_ready"] is False
    assert loaded["summary"]["total_interfaces"] == 16
    assert loaded["summary"]["fail_count"] == 0
    # Unverified physical hardware (servos, camera PCB) must NEVER be falsely marked PASS
    assert loaded["summary"]["unverified_count"] >= 3
    by_id = {i["id"]: i for i in loaded["interfaces"]}
    assert by_id["servo_pocket_dimensions"]["status"] == "UNVERIFIED"
    assert by_id["servo_mounting_hole_alignment"]["status"] == "UNVERIFIED"
    assert by_id["camera_mounting_interface"]["status"] == "UNVERIFIED"
    assert loaded["cable_routing_and_electronics"]["cable_bend_radius_and_flexibility"]["status"] == "UNVERIFIED"


def test_tolerance_config_separates_cad_fuse_epsilon_from_mating_clearance() -> None:
    cfg = mech_val.load_tolerance_config()
    assert cfg["fabrication_ready"] is False
    assert cfg["cad_fuse_epsilon_role"] == "OPENSCAD_CSG_FUSION_ONLY_NOT_MATING_CLEARANCE"
    assert len(cfg["interfaces"]) == 9
    for iface in cfg["interfaces"].values():
        assert iface["measured_physical_mm"] is None

    # Worst-case stackup math
    stack = mech_val.evaluate_tolerance_stackup(designed_clearance_mm=0.25, half_band_mm=0.15)
    assert stack["worst_case_min_clearance_mm"] == -0.05
    assert stack["worst_case_max_clearance_mm"] == 0.55
    assert stack["possible_interference_at_worst_case"] is True


def test_negative_mating_clearance_and_misaligned_flange_fail() -> None:
    # Negative shaft clearance must FAIL
    bad_shaft = mech_val.validate_mechanical_assembly(c_override={"TOL_SHAFT_SLIDE": -0.1})
    by_id = {i["id"]: i for i in bad_shaft["interfaces"]}
    assert by_id["shaft_to_bore_fit"]["status"] == "FAIL"
    assert bad_shaft["summary"]["fail_count"] >= 1

    # Insufficient tenon-to-socket clearance must FAIL
    bad_tenon = mech_val.validate_mechanical_assembly(c_override={"TOL_XY": 0.05})
    by_id2 = {i["id"]: i for i in bad_tenon["interfaces"]}
    assert by_id2["camera_mast_tenon_socket_fit"]["status"] == "FAIL"
