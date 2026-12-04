"""Exception hierarchy for VISION-X camera calibration and coordinate transformation."""


class CalibrationError(Exception):
    """Base exception for all camera calibration errors."""


class NotCalibratedError(CalibrationError):
    """Raised when a coordinate conversion is requested without valid calibration."""


class InvalidCalibrationDataError(CalibrationError):
    """Raised when calibration inputs, correspondences, or stored files are invalid."""


class CalibrationValidationError(CalibrationError):
    """Raised when a calibration fails quality or numerical conditioning checks."""


class ResolutionMismatchError(CalibrationError):
    """Raised when image resolution does not match the calibrated camera resolution."""


class WorkspaceBoundaryError(CalibrationError):
    """Raised when a transformed coordinate lies outside configured workspace bounds."""
