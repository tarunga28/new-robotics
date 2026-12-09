#!/usr/bin/env python3
"""VISION-X Full Mechanical Assembly, Mating-Interface & Tolerance Validator (PR #14).

Validates all 16 mechanical mating interfaces, orientation-aware XY/Z tolerance
stackups (min/max conditions), cable-routing channels, and electronics clearances.

Strict engineering honesty rules:
- Separates nominal_dimensions_mm, cad_derived_dimensions_mm, measured_mesh_dimensions_mm,
  designed_clearance_mm, assumed_tolerance_mm, and measured_physical_dimensions_mm.
- A negative worst-case minimum clearance NEVER produces status='PASS'.
- overall_cad_fit_status NEVER reports 'PASS' while worst-case tolerance interference
  remains unresolved.
- Preserves fabrication_ready: false.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_cad_geometry as geom_val

TOLERANCE_CONFIG = REPO_ROOT / "robot" / "config" / "mechanical_tolerances.yaml"


def load_tolerance_config(path: Path = TOLERANCE_CONFIG) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def evaluate_tolerance_stackup(
    designed_clearance_mm: float,
    half_band_a_mm: float,
    half_band_b_mm: float | None = None,
    axis_plane: str = "XY",
) -> dict[str, Any]:
    """Compute worst-case min/max clearance including both mating components."""
    hb_b = half_band_a_mm if half_band_b_mm is None else half_band_b_mm
    total_band = half_band_a_mm + hb_b
    min_c = round(designed_clearance_mm - total_band, 3)
    max_c = round(designed_clearance_mm + total_band, 3)
    return {
        "axis_plane": axis_plane,
        "designed_clearance_mm": round(designed_clearance_mm, 3),
        "component_a_tolerance_half_band_mm": round(half_band_a_mm, 3),
        "component_b_tolerance_half_band_mm": round(hb_b, 3),
        "worst_case_min_clearance_mm": min_c,
        "worst_case_max_clearance_mm": max_c,
        "possible_interference_at_worst_case": min_c < 0.0,
    }


def validate_mechanical_assembly(
    output_path: Path | None = None,
    c_override: dict[str, float] | None = None,
) -> dict[str, Any]:
    c = dict(geom_val.parse_scad_constants())
    if c_override:
        c.update(c_override)
    tol_cfg = load_tolerance_config()
    xy_band = float(tol_cfg["manufacturing_tolerance_assumption_mm"]["fdm_xy_half_band_mm"])
    z_band = float(tol_cfg["manufacturing_tolerance_assumption_mm"]["fdm_z_half_band_mm"])

    interfaces: list[dict[str, Any]] = []

    def add_iface(
        iface_id: str,
        components: list[str],
        iface_type: str,
        source_files: list[str],
        nominal_mm: float,
        cad_derived_mm: float,
        designed_clearance_mm: float,
        fit_ok: bool,
        hardware_verified: bool,
        physical_reqs: list[str],
        axis_plane: str = "XY",
        component_b_metal_tol_mm: float | None = None,
    ) -> None:
        hb_a = xy_band if axis_plane == "XY" else z_band
        hb_b = hb_a if component_b_metal_tol_mm is None else component_b_metal_tol_mm
        stackup = evaluate_tolerance_stackup(designed_clearance_mm, hb_a, hb_b, axis_plane=axis_plane)

        # Strict rule: negative worst-case minimum clearance NEVER produces PASS
        if not fit_ok:
            status = "FAIL"
            fit_note = "Nominal CAD clearance is non-positive or violates minimum wall requirement."
        elif not hardware_verified:
            status = "UNVERIFIED"
            fit_note = "Hardware datasheet dimensions are unverified; worst-case interference possible." if stackup["possible_interference_at_worst_case"] else "Hardware datasheet dimensions are unverified."
        elif stackup["possible_interference_at_worst_case"]:
            status = "UNVERIFIED"
            fit_note = (
                f"Possible worst-case interference ({stackup['worst_case_min_clearance_mm']} mm) under "
                f"unverified assumed FDM {axis_plane} tolerance band (+/-{hb_a} mm); requires printer calibration or reaming."
            )
        else:
            status = "PASS"
            fit_note = "Positive clearance maintained even under assumed worst-case tolerance stackup."

        interfaces.append(
            {
                "id": iface_id,
                "components": components,
                "interface_type": iface_type,
                "source_files": source_files,
                "nominal_dimensions_mm": round(nominal_mm, 3),
                "cad_derived_dimensions_mm": round(cad_derived_mm, 3),
                "measured_mesh_dimensions_mm": None,
                "designed_clearance_mm": round(designed_clearance_mm, 3),
                "assumed_tolerance_mm": {"axis_plane": axis_plane, "component_a_half_band_mm": hb_a, "component_b_half_band_mm": hb_b},
                "measured_physical_dimensions_mm": None,
                "tolerance_stackup": stackup,
                "cad_fit_result": "PASS" if fit_ok else "FAIL",
                "status": status,
                "status_reason": fit_note,
                "remaining_physical_verification": physical_reqs,
            }
        )

    # 1. Shaft & bearing diameter fit (printed bore vs metal 8mm shaft +/-0.02mm)
    shaft_bore = c["SHAFT_D"] + c["TOL_SHAFT_SLIDE"]
    add_iface(
        "shaft_to_bore_fit",
        ["shoulder_housing", "spacer", "hardware_8mm_shaft"],
        "cylindrical_sliding_fit",
        ["robot/cad/arm/shoulder_housing.scad", "robot/cad/accessories/spacer.scad"],
        c["SHAFT_D"],
        shaft_bore,
        c["TOL_SHAFT_SLIDE"],
        shaft_bore > c["SHAFT_D"],
        True,
        ["Verify 8mm metal shaft OD with micrometer and test-print bore"],
        axis_plane="XY",
        component_b_metal_tol_mm=0.02,
    )

    # 2. 608ZZ bearing seat fit (printed bore vs metal 22mm bearing +/-0.01mm)
    bearing_seat = c["BEARING_OD"] + c["TOL_BEARING_SEAT"]
    add_iface(
        "bearing_608zz_seat_fit",
        ["base_housing", "shoulder_housing", "upper_arm", "elbow_housing", "forearm"],
        "cylindrical_press_seat",
        ["robot/cad/base/base_housing.scad", "robot/cad/arm/shoulder_housing.scad"],
        c["BEARING_OD"],
        bearing_seat,
        c["TOL_BEARING_SEAT"],
        bearing_seat > c["BEARING_OD"],
        True,
        ["Test-fit physical 608ZZ bearing (22mm OD) in printed seat"],
        axis_plane="XY",
        component_b_metal_tol_mm=0.01,
    )

    # 3. Servo mounting-hole alignment (UNVERIFIED hardware)
    servo_hole = c["SERVO_STD_HOLE_D"] + c["TOL_FASTENER"]
    add_iface(
        "servo_mounting_hole_alignment",
        ["base_servo_holder", "elbow_housing", "servo_m1_m2_m3"],
        "fastener_hole_pattern",
        ["robot/cad/base/base_servo_holder.scad", "robot/cad/arm/elbow_housing.scad"],
        c["SERVO_STD_HOLE_D"],
        servo_hole,
        c["TOL_FASTENER"],
        servo_hole > c["SERVO_STD_HOLE_D"],
        False,
        ["Measure actual M1/M2/M3 servo flange hole spacing and diameter"],
    )

    # 4. Servo pocket dimensions (UNVERIFIED hardware)
    servo_pocket = c["SERVO_STD_L"] + c["TOL_XY"]
    add_iface(
        "servo_pocket_dimensions",
        ["base_servo_holder", "shoulder_housing", "elbow_housing", "gripper_body"],
        "rectangular_pocket",
        ["robot/cad/base/base_servo_holder.scad", "robot/cad/gripper/gripper_body.scad"],
        c["SERVO_STD_L"],
        servo_pocket,
        c["TOL_XY"],
        servo_pocket > c["SERVO_STD_L"],
        False,
        ["Measure actual M1–M4 servo body L/W/H and horn offsets"],
    )

    # 5. Screw holes & M3 heat-set insert positions
    m3_clear = c["M3_CLEARANCE_D"] - 3.0
    add_iface(
        "screw_and_insert_bosses",
        ["electronics_tray", "electronics_enclosure_lid"],
        "threaded_insert_and_clearance",
        ["robot/cad/electronics/electronics_tray.scad"],
        3.0,
        c["M3_CLEARANCE_D"],
        m3_clear,
        c["M3_CLEARANCE_D"] > 3.0 and (c["LID_BOSS_D"] - c["M3_INSERT_D"]) / 2.0 >= 2.0,
        True,
        ["Verify physical M3 heat-set insert OD and pull-out strength in PETG/PLA"],
        axis_plane="XY",
        component_b_metal_tol_mm=0.05,
    )

    # 6. Base housing & base mount flange alignment (4x M4 on R=66.5mm)
    base_wall_r = c["BASE_FLANGE_R"] - c["BASE_BOLT_CIRCLE_R"] - (c["M4_CLEARANCE_D"] / 2.0)
    add_iface(
        "base_flange_alignment",
        ["base_housing", "base_mount", "electronics_tray", "camera_mast_lower"],
        "coaxial_bolt_circle",
        ["robot/cad/base/base_housing.scad", "robot/cad/base/base_mount.scad"],
        c["BASE_BOLT_CIRCLE_R"],
        c["BASE_BOLT_CIRCLE_R"],
        c["M4_CLEARANCE_D"] - 4.0,
        base_wall_r >= 2.4 and c["M4_CLEARANCE_D"] > 4.0,
        True,
        ["Verify M4 bolt engagement across base flange, tray, and mast tabs"],
        axis_plane="XY",
        component_b_metal_tol_mm=0.05,
    )

    # 7. Shoulder pivot alignment (coaxial at Z=110mm, printed clevis vs printed upper_arm)
    shoulder_clevis_gap = 2.0 * c["TOL_XY"]
    add_iface(
        "shoulder_pivot_alignment",
        ["shoulder_housing", "upper_arm"],
        "coaxial_clevis_pivot",
        ["robot/cad/arm/shoulder_housing.scad", "robot/cad/arm/upper_arm.scad"],
        c["UPPER_ARM_W"],
        c["UPPER_ARM_W"] + shoulder_clevis_gap,
        shoulder_clevis_gap,
        shoulder_clevis_gap > 0.0,
        True,
        ["Verify printed clevis friction and bearing alignment at Z=110mm"],
    )

    # 8. Elbow pivot alignment (coaxial at Z=260mm)
    add_iface(
        "elbow_pivot_alignment",
        ["upper_arm", "elbow_housing", "forearm"],
        "coaxial_bearing_pivot",
        ["robot/cad/arm/upper_arm.scad", "robot/cad/arm/elbow_housing.scad", "robot/cad/arm/forearm.scad"],
        c["BEARING_OD"],
        bearing_seat,
        c["TOL_BEARING_SEAT"],
        bearing_seat > c["BEARING_OD"],
        True,
        ["Verify coaxial elbow shaft alignment across upper arm, elbow housing, and forearm"],
        axis_plane="XY",
        component_b_metal_tol_mm=0.01,
    )

    # 9. Forearm wrist mounting pattern
    add_iface(
        "forearm_wrist_mounting",
        ["forearm", "gripper_body"],
        "bolted_wrist_flange",
        ["robot/cad/arm/forearm.scad", "robot/cad/gripper/gripper_body.scad"],
        3.0,
        c["M3_CLEARANCE_D"],
        m3_clear,
        c["M3_CLEARANCE_D"] > 3.0,
        True,
        ["Verify wrist M3 fastener stackup and gripper body seating"],
        axis_plane="XY",
        component_b_metal_tol_mm=0.05,
    )

    # 10. Gripper pivot alignment (M4 + coupled mimic)
    add_iface(
        "gripper_pivot_alignment",
        ["gripper_body", "gripper_left_finger", "gripper_right_finger"],
        "dual_finger_pivot_mimic",
        ["robot/cad/gripper/gripper_body.scad", "robot/cad/gripper/gripper_left_finger.scad"],
        3.0,
        c["M3_CLEARANCE_D"],
        m3_clear,
        c["M3_CLEARANCE_D"] > 3.0,
        True,
        ["Verify physical gear/linkage mimic coupling between left and right fingers"],
        axis_plane="XY",
        component_b_metal_tol_mm=0.05,
    )

    # 11. Finger-to-gripper clearance
    finger_gap = 2.0 * c["GRIPPER_FINGER_Y_OFFSET"] - c["GRIPPER_FINGER_Y"]
    add_iface(
        "finger_to_gripper_clearance",
        ["gripper_left_finger", "gripper_right_finger", "gripper_body"],
        "moving_finger_clearance",
        ["robot/cad/gripper/gripper_left_finger.scad", "robot/cad/gripper/gripper_right_finger.scad"],
        c["GRIPPER_FINGER_Y"],
        2.0 * c["GRIPPER_FINGER_Y_OFFSET"],
        finger_gap,
        finger_gap > 0.0,
        True,
        ["Verify physical finger closing stop and TPU grip-pad thickness"],
    )

    # 12. Camera mounting interface (UNVERIFIED camera PCB)
    cam_hole = c["CAM_HOLE_D"] + c["TOL_FASTENER"]
    add_iface(
        "camera_mounting_interface",
        ["camera_mount", "camera_mast_upper", "hardware_camera_module"],
        "pcb_bracket_mount",
        ["robot/cad/electronics/camera_mount.scad", "robot/cad/electronics/camera_mast.scad"],
        c["CAM_HOLE_D"],
        cam_hole,
        c["TOL_FASTENER"],
        cam_hole > c["CAM_HOLE_D"],
        False,
        ["Measure actual camera module PCB hole spacing and lens clearance"],
    )

    # 13. Printed foot socket to purchased 20mm square camera post.
    post_socket = c["CAM_FRAME_POST_W"] + 2.0 * c["TOL_XY"]
    post_clearance = post_socket - c["CAM_FRAME_POST_W"]
    add_iface(
        "camera_post_foot_socket_fit",
        ["camera_mast_lower", "hardware_camera_post_20x20"],
        "square_post_foot_socket",
        ["robot/cad/electronics/camera_mast.scad"],
        c["CAM_FRAME_POST_W"],
        post_socket,
        post_clearance,
        post_clearance > 0.0,
        False,
        ["Measure selected post width, wall thickness, corner radius and foot retention before printing"],
        component_b_metal_tol_mm=0.05,
    )

    # 14. Printed clamp to the short nominal 20mm square camera bracket.
    beam_socket = c["CAMERA_BRACKET_W"] + 2.0 * c["TOL_XY"]
    add_iface(
        "camera_bracket_saddle_fit",
        ["camera_mast_upper", "hardware_camera_bracket_20x20"],
        "square_bracket_saddle",
        ["robot/cad/electronics/camera_mast.scad"],
        c["CAMERA_BRACKET_W"],
        beam_socket,
        beam_socket - c["CAMERA_BRACKET_W"],
        beam_socket > c["CAMERA_BRACKET_W"],
        False,
        ["Verify selected 20mm bracket section, fasteners and deflection with the actual camera mass"],
        component_b_metal_tol_mm=0.05,
    )

    # 15. One enclosure base and one removable lid.
    add_iface(
        "electronics_enclosure_lid_mating",
        ["electronics_tray", "electronics_enclosure_lid"],
        "single_lid_m3_screw_and_vent_interface",
        ["robot/cad/electronics/electronics_tray.scad"],
        c["TOL_XY"],
        c["TOL_XY"],
        c["TOL_XY"],
        c["TOL_XY"] > 0.0,
        True,
        ["Verify lid snap/screw seating and ventilation airflow with powered RPi 5"],
    )

    # 16. Pi 5 hole-pattern posts and adjustable ESP32 edge guides inside the box.
    add_iface(
        "electronics_board_mounting_provisions",
        ["electronics_tray", "hardware_raspberry_pi_5", "hardware_esp32_devkit"],
        "pi_hole_posts_and_configurable_esp32_edge_guides",
        ["robot/cad/electronics/electronics_tray.scad"],
        3.0,
        c["M3_CLEARANCE_D"],
        m3_clear,
        c["M3_CLEARANCE_D"] > 3.0,
        True,
        ["Verify exact ESP32 DevKit variant, connector dimensions and both board positions inside the enclosure"],
        axis_plane="XY",
        component_b_metal_tol_mm=0.05,
    )

    # 17. Enclosure mounting ears share the existing rear M4 base flange pair.
    add_iface(
        "electronics_enclosure_base_mounting",
        ["electronics_tray", "base_housing", "base_mount"],
        "two_point_existing_m4_base_bolt_mount",
        ["robot/cad/electronics/electronics_tray.scad", "robot/cad/config/print_dimensions.scad"],
        c["M4_CLEARANCE_D"],
        c["M4_CLEARANCE_D"],
        c["M4_CLEARANCE_D"] - 4.0,
        c["M4_CLEARANCE_D"] > 4.0,
        True,
        ["Verify M4 fastener stack-up and enclosure ear fit against the physical base flange"],
        component_b_metal_tol_mm=0.05,
    )

    cable_routing = {
        "upper_arm_ports_mm": {"port_diameter_mm": 8.0, "min_remaining_flange_mm": round((c["UPPER_ARM_W"] - 8.0) / 2.0, 3), "status": "PASS"},
        "forearm_ports_mm": {"port_diameter_mm": 8.0, "min_remaining_flange_mm": round((c["FOREARM_W"] - 8.0) / 2.0, 3), "status": "PASS"},
        "cable_bend_radius_and_flexibility": {
            "status": "UNVERIFIED",
            "reason": "Actual servo wire gauge, jacket stiffness, and minimum bend radius are unavailable.",
        },
        "electronics_enclosure_clearances": {
            "rpi5_board_clearance_mm": c["TOL_XY"],
            "esp32_board_clearance_mm": c["TOL_XY"],
            "status": "UNVERIFIED",
            "reason": "Documented nominal board outlines fit CAD pockets; physical USB/power connector clearance requires hardware test.",
        },
    }

    fail_count = sum(1 for i in interfaces if i["status"] == "FAIL")
    unverified_count = sum(1 for i in interfaces if i["status"] == "UNVERIFIED")
    pass_count = sum(1 for i in interfaces if i["status"] == "PASS")
    worst_case_interference_ids = [
        i["id"] for i in interfaces if i["tolerance_stackup"]["possible_interference_at_worst_case"]
    ]

    if fail_count > 0:
        overall_status = "FAIL"
    elif worst_case_interference_ids or unverified_count > 0:
        overall_status = "UNVERIFIED"
    else:
        overall_status = "PASS"

    report = {
        "schema_version": "1.1",
        "fabrication_ready": False,
        "cad_fuse_epsilon_note": tol_cfg["cad_fuse_epsilon_role"],
        "summary": {
            "total_interfaces": len(interfaces),
            "pass_count": pass_count,
            "unverified_count": unverified_count,
            "fail_count": fail_count,
            "worst_case_interference_interfaces": worst_case_interference_ids,
            "overall_cad_fit_status": overall_status,
        },
        "tolerance_assumptions": tol_cfg["manufacturing_tolerance_assumption_mm"],
        "interfaces": interfaces,
        "cable_routing_and_electronics": cable_routing,
    }

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate VISION-X mechanical assembly interfaces & tolerances.")
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "artifacts" / "mechanical_validation_report.json",
    )
    args = parser.parse_args()
    report = validate_mechanical_assembly(output_path=args.output)
    print(json.dumps(report["summary"], indent=2))
    return 0 if report["summary"]["fail_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
