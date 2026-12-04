"""Exception hierarchy for the VISION-X forward kinematics engine."""


class KinematicsError(Exception):
    """Base exception for all kinematics errors."""


class InvalidJointNameError(KinematicsError):
    """Raised when a requested joint name does not exist in the robot model."""


class InvalidLinkNameError(KinematicsError):
    """Raised when a requested link name does not exist in the robot model."""


class MissingJointPositionError(KinematicsError):
    """Raised when required actuated joint positions are omitted."""


class InvalidJointPositionError(KinematicsError):
    """Raised when a joint position is non-numeric, NaN, or infinite."""


class JointLimitViolationError(KinematicsError):
    """Raised when a joint position falls outside its URDF limits."""


class InvalidURDFModelError(KinematicsError):
    """Raised when the loaded URDF model cannot be used for kinematics."""


class DisconnectedChainError(KinematicsError):
    """Raised when a link is not connected to the robot root link."""


class UnsupportedJointTypeError(KinematicsError):
    """Raised when a joint has a type unsupported by the kinematics engine."""


class InvalidTransformError(KinematicsError):
    """Raised when a rotation or homogeneous transformation matrix is invalid."""


class MimicCycleError(KinematicsError):
    """Raised when mimic joint definitions form a cycle."""
