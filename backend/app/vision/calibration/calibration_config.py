"""Configuration defaults for VISION-X camera calibration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def _default_calibration_file() -> Path:
    return Path(__file__).resolve().parents[4] / "captures" / "calibration.json"


@dataclass(frozen=True)
class CalibrationConfig:
    """Configurable acceptance thresholds and storage settings for calibration."""

    storage_path: Path = _default_calibration_file()
    min_intrinsic_views: int = 3
    min_planar_points: int = 4
    max_intrinsic_reprojection_error_px: float = 2.0
    max_planar_rmse_m: float = 0.01  # 10 mm
    min_inlier_ratio: float = 0.75
    max_condition_number: float = 1e8
    default_workspace_z_m: float = 0.0
    calibration_version: str = "1.0.0"
