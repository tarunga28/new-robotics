#!/usr/bin/env python3
"""Assemble a conservative VISION-X prototype print package from verified outputs."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import trimesh

ROOT = Path(__file__).resolve().parents[1]
SOURCE_EXPORTS = ROOT / "artifacts/cad_verification/elbow_geometry_validation_2026-12-09"
SOURCE_MANIFEST = ROOT / "robot/meshes/printed/first_test_batch/manifest.csv"
SOURCE_MANIFEST_JSON = ROOT / "robot/meshes/printed/first_test_batch/manifest.json"
ASSEMBLY_STL = ROOT / "artifacts/cad_verification/vision_x_assembly_preview.stl"
COLLISION_REPORT = ROOT / "artifacts/cad_verification/collision_after_elbow_design.json"
DEST = ROOT / "robot/meshes/printed/release_candidate"
FIT_TEST_IDS = {"electronics_enclosure_lid", "electronics_tray", "protective_cover"}


def main() -> None:
    rows = list(csv.DictReader(SOURCE_MANIFEST.open(encoding="utf-8", newline="")))
    source_manifest_json = json.loads(SOURCE_MANIFEST_JSON.read_text(encoding="utf-8"))
    ids = {Path(row["stl"]).stem for row in rows}
    if len(rows) != 19 or ids != {
        "base_housing", "base_mount", "base_servo_holder", "cable_holder", "camera_mast",
        "camera_mast_lower", "camera_mast_upper", "camera_mount", "elbow_housing",
        "electronics_enclosure_lid", "electronics_tray", "forearm", "gripper_body",
        "gripper_left_finger", "gripper_right_finger", "protective_cover",
        "shoulder_housing", "spacer", "upper_arm",
    }:
        raise SystemExit("Expected the current 19 export identifiers; refusing to produce a partial inventory.")

    for row in rows:
        part_id = Path(row["stl"]).stem
        row["status"] = "FIT_TEST_ONLY" if part_id in FIT_TEST_IDS else "NOT_APPROVED"
        if part_id == "gripper_body":
            row["reason"] = "Sampled gripper collision pairs cleared, but the pivot/horn/coupler dimensions remain provisional and have not been physically verified."
        elif part_id in {"gripper_left_finger", "gripper_right_finger"}:
            row["reason"] = "No sampled gripper penetration in the current 1,715-pose grid; pivot pin, horn/coupler and physical travel remain unverified."
        elif part_id == "elbow_housing":
            row["reason"] = "No sampled elbow penetration in the 1,715-pose grid; servo body, horn, bearing and output reach remain provisional, and stator/bearing structural strength is unverified. NOT APPROVED."
        elif part_id == "forearm":
            row["reason"] = "No sampled elbow penetration in the 1,715-pose grid; moving root, horn interface, shaft retention and structural strength require physical fit/load validation. NOT APPROVED."
        elif part_id == "upper_arm":
            row["reason"] = "No sampled elbow penetration in the 1,715-pose grid; relieved beam end and stator mounting holes are nominal CAD only, and structural strength/fastener fit are unverified. NOT APPROVED."
        elif part_id == "shoulder_housing":
            row["reason"] = "Nominal shoulder-bearing ligament is increased to 4.925 mm and the through-slot clears the configured sweep; structural strength and servo/bearing fit remain unverified. NOT APPROVED."
        elif part_id in FIT_TEST_IDS:
            row["reason"] += " FIT TEST ONLY; does not establish physical fit or production readiness."
        else:
            row["reason"] += " NOT APPROVED for printing in this package."

    fit_dir = DEST / "fit_test_only"
    fit_dir.mkdir(parents=True, exist_ok=True)
    included: list[str] = []
    for part_id in sorted(FIT_TEST_IDS):
        source = SOURCE_EXPORTS / f"{part_id}.stl"
        if not source.is_file():
            raise SystemExit(f"Missing verified source export: {source}")
        shutil.copy2(source, fit_dir / source.name)
        included.append(f"fit_test_only/{source.name}")

    csv_path = DEST / "manifest.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    mesh = trimesh.load(ASSEMBLY_STL, force="mesh")
    collision = json.loads(COLLISION_REPORT.read_text(encoding="utf-8"))
    dims = [round(float(x), 3) for x in mesh.extents]
    bounds = [[round(float(x), 3) for x in axis] for axis in mesh.bounds]
    release = {
        "mechanical_print_status": "PARTIAL PRINT RELEASE",
        "robot_assembly_status": "BLOCKED",
        "fabrication_ready": False,
        "inventory_export_count": 19,
        "prior_22_to_current_19_consolidation": source_manifest_json.get(
            "prior_22_to_current_19_consolidation"
        ),
        "classification_counts": {
            "PRINT_RELEASE_CANDIDATE": 0,
            "FIT_TEST_ONLY": len(FIT_TEST_IDS),
            "NOT_APPROVED": len(rows) - len(FIT_TEST_IDS),
        },
        "included_stls": included,
        "full_19_export_inventory": [row["stl"] for row in rows],
        "assembly_preview_dimensions_mm": dims,
        "assembly_preview_dimensions_cm": [round(x / 10, 3) for x in dims],
        "assembly_preview_bounds_mm": bounds,
        "assembly_preview_stl_watertight": bool(mesh.is_watertight),
        "collision_result": {
            "sampled_poses": collision["summary"]["evaluated_poses"],
            "penetration_events": collision["summary"]["collision_count"],
            "contact_records": collision["summary"]["contact_count"],
            "result": collision["summary"]["full_range_collision_status"],
        },
        "note": "Dimensions are for the current default CAD display pose and include the modeled camera assembly and electronics enclosure. They are not a swept envelope or a physical measurement.",
    }
    (DEST / "manifest.json").write_text(json.dumps(release, indent=2) + "\n", encoding="utf-8")
    (DEST / "README.md").write_text(
        "# VISION-X prototype release candidate\n\n"
        "**Mechanical status: PARTIAL PRINT RELEASE (fit-check samples only); complete robot assembly: BLOCKED. `fabrication_ready: false`.** This package contains only three `FIT_TEST_ONLY` samples. It contains no production-approved structural parts. Do not use these files as evidence of assembled fit or safety.\n\n"
        "Included: `fit_test_only/electronics_tray.stl`, `fit_test_only/electronics_enclosure_lid.stl`, and `fit_test_only/protective_cover.stl`. These are non-load-bearing dimensional/fit samples only. The remaining 16 of the 19 current export identifiers are `NOT_APPROVED` and are listed in the manifest but intentionally not included as printable files.\n\n"
        "All 19 native OpenSCAD exports and mesh inspections passed. The latest 375-pose solid-intersection test reports the value recorded in `manifest.json`; an additional denser discrete sampling run is recorded in the verification artifacts. These checks do not establish continuous swept clearance, physical strength, tolerance fit, or compatibility with unmeasured purchased hardware. CAD board, fastener and actuator interfaces remain physically unverified.\n\n"
        "The original 22-name export inventory was consolidated to these 19 identifiers as recorded in `manifest.json`; this package retains all 19 current identifiers. Interface coupons are withheld until exact hardware dimensions and interfaces are selected, to avoid encoding guessed fits.\n\n"
        "See `assembly_order.md`, `hardware_bom.md`, `component_dimensions.md`, and `inspection_checklist.md`.\n",
        encoding="utf-8",
    )
    (DEST / "assembly_order.md").write_text(
        "# Prototype sample assembly / inspection order\n\n"
        "The files are fit-check coupons, not a complete printable robot. Do not assemble or load the arm.\n\n"
        "1. Compare the empty electronics tray against the exact Raspberry Pi 5, ESP32 DevKit, connectors, cable bends and selected base fasteners. Do not force-fit boards.\n"
        "2. Compare the lid against the tray and intended screws/inserts; check for interference and enclosure closure by hand.\n"
        "3. Check the protective cover against the base interface without attaching it to a powered or loaded mechanism.\n"
        "4. Record measured deviations and printer/material/process before changing any configurable interface values.\n"
        "5. Do not print/assemble the NOT_APPROVED arm, elbow, forearm, gripper, or camera parts from this package.\n",
        encoding="utf-8",
    )
    (DEST / "hardware_bom.md").write_text(
        "# Hardware and fastener BOM status\n\n"
        "No hardware is included or assumed to be owned. The three fit-check samples require no fasteners for the initial bench comparison. The complete robot BOM remains provisional: exact M1-M4 servo models/horns, 608ZZ bearing, Ø8 shaft and retainers, pivot pins, M3/M4 fasteners/inserts, 20 mm camera-post profile and camera module must be selected and physically checked against configurable CAD interfaces.\n\n"
        "Use quantities and patterns in `robot/config/manufacturing_bom.yaml` as configured design data only; they are not purchase approval.\n",
        encoding="utf-8",
    )
    (DEST / "component_dimensions.md").write_text(
        "# CAD component dimensions\n\n"
        f"The complete default-pose assembly preview STL bounds are {dims[0]} × {dims[1]} × {dims[2]} mm ({dims[0]/10:.3f} × {dims[1]/10:.3f} × {dims[2]/10:.3f} cm), with bounds {bounds} mm. This native OpenSCAD visual assembly includes the modeled camera post/bracket and one electronics enclosure with board placeholders. It describes the current demonstration pose, not the swept workspace, a packed shipping size, or measured hardware. The assembly STL itself is a verification composite, not a print target.\n\n"
        "Each exported part's current configured dimensions and status are listed in `manifest.csv`; dimensions are mesh bounds, not metrology.\n",
        encoding="utf-8",
    )
    (DEST / "inspection_checklist.md").write_text(
        "# Prototype inspection checklist\n\n"
        "- [ ] Log printer, nozzle, layer height, material brand/lot, orientation, wall count and infill.\n"
        "- [ ] Measure each sample's bounding dimensions and critical holes/slots with calipers; compare against the matching manifest row.\n"
        "- [ ] Check tray/board outline, connector access, cable bends, lid closure and screw/insert fit without forcing.\n"
        "- [ ] Check cover clearance and retention on the base sample.\n"
        "- [ ] Record defects, photos, measured deltas and settings.\n"
        "- [ ] Keep `fabrication_ready: false`; physical fit checks do not certify arm movement, collision clearance, load capacity or safety.\n",
        encoding="utf-8",
    )
    (DEST / "print_profile.md").write_text(
        "# Configurable default FDM starting profile\n\n"
        "The source manifest lists provisional PETG orientation, walls and infill for fit samples. No printer is specified, so these are starting values only, not validated slicer settings. Use the printer/material manufacturer's recommended nozzle and bed temperatures, cooling and flow calibration. Supports should be decided in the slicer for the actual printer; no universal support setting is certified here. Filament mass is not estimated because density, slicer paths, supports and process settings are unspecified.\n",
        encoding="utf-8",
    )
    print(f"Prepared {DEST}; included {len(included)} FIT_TEST_ONLY STLs; production candidates: 0.")


if __name__ == "__main__":
    main()
