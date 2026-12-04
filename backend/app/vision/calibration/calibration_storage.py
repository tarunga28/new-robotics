"""Persistent JSON storage for VISION-X camera calibration bundles."""

from __future__ import annotations

import json
from pathlib import Path

from app.vision.calibration.calibration_errors import InvalidCalibrationDataError
from app.vision.calibration.calibration_types import (
    CalibrationBundle,
    IntrinsicCalibrationData,
    PlanarCalibrationData,
)


def save_calibration_bundle(bundle: CalibrationBundle, path: Path | str) -> Path:
    dest = Path(path).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(bundle.to_dict(), indent=2), encoding="utf-8")
    return dest


def load_calibration_bundle(path: Path | str) -> CalibrationBundle:
    src = Path(path).resolve()
    if not src.is_file():
        raise InvalidCalibrationDataError(f"Calibration file not found: {src}")
    try:
        raw = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InvalidCalibrationDataError(f"Corrupted calibration file '{src}': {exc}") from exc

    try:
        intrinsic = None
        if raw.get("intrinsic") is not None:
            idata = raw["intrinsic"]
            intrinsic = IntrinsicCalibrationData(
                camera_matrix=tuple(tuple(float(v) for v in row) for row in idata["camera_matrix"]),
                dist_coeffs=tuple(float(v) for v in idata["dist_coeffs"]),
                image_width=int(idata["image_width"]),
                image_height=int(idata["image_height"]),
                pattern_cols=int(idata["pattern_size"][0]),
                pattern_rows=int(idata["pattern_size"][1]),
                square_size_m=float(idata["square_size_m"]),
                view_count=int(idata["view_count"]),
                reprojection_error_px=float(idata["reprojection_error_px"]),
                timestamp=str(idata["timestamp"]),
            )

        planar = None
        if raw.get("planar") is not None:
            pdata = raw["planar"]
            planar = PlanarCalibrationData(
                homography=tuple(tuple(float(v) for v in row) for row in pdata["homography"]),
                inverse_homography=tuple(
                    tuple(float(v) for v in row) for row in pdata["inverse_homography"]
                ),
                image_width=int(pdata["image_width"]),
                image_height=int(pdata["image_height"]),
                workspace_z_m=float(pdata["workspace_z_m"]),
                point_count=int(pdata["point_count"]),
                inlier_count=int(pdata["inlier_count"]),
                inlier_ratio=float(pdata["inlier_ratio"]),
                mean_reprojection_error_m=float(pdata["mean_reprojection_error_m"]),
                rmse_m=float(pdata["rmse_m"]),
                condition_number=float(pdata["condition_number"]),
                operates_on_undistorted=bool(pdata["operates_on_undistorted"]),
                timestamp=str(pdata["timestamp"]),
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidCalibrationDataError(f"Invalid calibration schema in '{src}': {exc}") from exc

    return CalibrationBundle(
        intrinsic=intrinsic,
        planar=planar,
        version=str(raw.get("version", "1.0.0")),
        coordinate_frame=str(raw.get("coordinate_frame", "robot_base")),
        units=str(raw.get("units", "metres")),
    )
