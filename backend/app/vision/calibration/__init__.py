"""VISION-X camera calibration and pixel-to-world coordinate transformation package."""

from app.vision.calibration.calibration_config import CalibrationConfig
from app.vision.calibration.calibration_errors import (
    CalibrationError,
    CalibrationValidationError,
    InvalidCalibrationDataError,
    NotCalibratedError,
    ResolutionMismatchError,
    WorkspaceBoundaryError,
)
from app.vision.calibration.calibration_storage import (
    load_calibration_bundle,
    save_calibration_bundle,
)
from app.vision.calibration.calibration_types import (
    CalibrationBundle,
    IntrinsicCalibrationData,
    PlanarCalibrationData,
    WorldCoordinateResult,
)
from app.vision.calibration.calibration_validator import validate_calibration_bundle
from app.vision.calibration.camera_calibration import (
    CalibrationManager,
    shared_calibration_manager,
)
from app.vision.calibration.distortion_correction import undistort_image, undistort_point
from app.vision.calibration.homography import estimate_homography
from app.vision.calibration.intrinsic_calibration import (
    calibrate_intrinsics,
    generate_chessboard_object_points,
)
from app.vision.calibration.pixel_to_world import (
    pixel_to_robot_base,
    pixel_to_workspace,
    transform_detection,
    transform_detections,
    workspace_to_pixel,
)
from app.vision.calibration.planar_calibration import calibrate_workspace_plane
from app.vision.calibration.reprojection import compute_homography_errors

__all__ = [
    "CalibrationBundle",
    "CalibrationConfig",
    "CalibrationError",
    "CalibrationManager",
    "CalibrationValidationError",
    "IntrinsicCalibrationData",
    "InvalidCalibrationDataError",
    "NotCalibratedError",
    "PlanarCalibrationData",
    "ResolutionMismatchError",
    "WorkspaceBoundaryError",
    "WorldCoordinateResult",
    "calibrate_intrinsics",
    "calibrate_workspace_plane",
    "compute_homography_errors",
    "estimate_homography",
    "generate_chessboard_object_points",
    "load_calibration_bundle",
    "pixel_to_robot_base",
    "pixel_to_workspace",
    "save_calibration_bundle",
    "shared_calibration_manager",
    "transform_detection",
    "transform_detections",
    "undistort_image",
    "undistort_point",
    "validate_calibration_bundle",
    "workspace_to_pixel",
]
