"""Reusable 3D rigid-body transformation utilities for VISION-X kinematics.

Conventions:
- Distances in metres, angles in radians.
- URDF RPY convention: R = Rz(yaw) @ Ry(pitch) @ Rx(roll).
- Quaternion convention: [x, y, z, w] (scalar-last, unit length).
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from app.kinematics.kinematics_errors import InvalidTransformError


def identity_transform() -> np.ndarray:
    """Return a 4x4 identity homogeneous transformation matrix."""
    return np.eye(4, dtype=np.float64)


def translation_matrix(x: float, y: float, z: float) -> np.ndarray:
    """Return a 4x4 pure translation homogeneous matrix."""
    vals = (float(x), float(y), float(z))
    if not all(math.isfinite(v) for v in vals):
        raise InvalidTransformError(f"Translation contains non-finite value: {vals}")
    T = np.eye(4, dtype=np.float64)
    T[0, 3], T[1, 3], T[2, 3] = vals
    return T


def rotation_x(angle_rad: float) -> np.ndarray:
    """Return a 3x3 rotation matrix about the X axis."""
    if not math.isfinite(angle_rad):
        raise InvalidTransformError(f"Non-finite X rotation angle: {angle_rad}")
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    return np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, c, -s],
            [0.0, s, c],
        ],
        dtype=np.float64,
    )


def rotation_y(angle_rad: float) -> np.ndarray:
    """Return a 3x3 rotation matrix about the Y axis."""
    if not math.isfinite(angle_rad):
        raise InvalidTransformError(f"Non-finite Y rotation angle: {angle_rad}")
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    return np.array(
        [
            [c, 0.0, s],
            [0.0, 1.0, 0.0],
            [-s, 0.0, c],
        ],
        dtype=np.float64,
    )


def rotation_z(angle_rad: float) -> np.ndarray:
    """Return a 3x3 rotation matrix about the Z axis."""
    if not math.isfinite(angle_rad):
        raise InvalidTransformError(f"Non-finite Z rotation angle: {angle_rad}")
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    return np.array(
        [
            [c, -s, 0.0],
            [s, c, 0.0],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )


def normalize_axis(axis: Sequence[float]) -> np.ndarray:
    """Validate and normalize a 3D axis vector."""
    arr = np.asarray(axis, dtype=np.float64)
    if arr.shape != (3,) or not np.all(np.isfinite(arr)):
        raise InvalidTransformError(f"Joint axis must be 3 finite numbers, got {axis!r}.")
    norm = float(np.linalg.norm(arr))
    if norm <= 1e-9:
        raise InvalidTransformError(f"Joint axis cannot be zero vector: {axis!r}.")
    return arr / norm


def rotation_axis_angle(axis: Sequence[float], angle_rad: float) -> np.ndarray:
    """Return a 3x3 rotation matrix about an arbitrary axis via Rodrigues' formula."""
    if not math.isfinite(angle_rad):
        raise InvalidTransformError(f"Non-finite rotation angle: {angle_rad}")
    u = normalize_axis(axis)
    ux, uy, uz = float(u[0]), float(u[1]), float(u[2])
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    one_minus_c = 1.0 - c

    return np.array(
        [
            [c + ux * ux * one_minus_c, ux * uy * one_minus_c - uz * s, ux * uz * one_minus_c + uy * s],
            [uy * ux * one_minus_c + uz * s, c + uy * uy * one_minus_c, uy * uz * one_minus_c - ux * s],
            [uz * ux * one_minus_c - uy * s, uz * uy * one_minus_c + ux * s, c + uz * uz * one_minus_c],
        ],
        dtype=np.float64,
    )


def rpy_to_rotation_matrix(roll: float, pitch: float, yaw: float) -> np.ndarray:
    """Convert URDF roll-pitch-yaw (radians) to a 3x3 rotation matrix: Rz(yaw) @ Ry(pitch) @ Rx(roll)."""
    return rotation_z(yaw) @ rotation_y(pitch) @ rotation_x(roll)


def rotation_matrix_to_rpy(R: np.ndarray) -> tuple[float, float, float]:
    """Extract (roll, pitch, yaw) in radians from a valid 3x3 rotation matrix (ZYX convention)."""
    if not validate_rotation_matrix(R):
        raise InvalidTransformError("Cannot extract RPY from an invalid rotation matrix.")

    sy = -float(R[2, 0])
    # Clamp for numerical stability near +/-1
    sy_clamped = max(-1.0, min(1.0, sy))
    pitch = math.asin(sy_clamped)

    if abs(abs(sy_clamped) - 1.0) > 1e-9:
        roll = math.atan2(float(R[2, 1]), float(R[2, 2]))
        yaw = math.atan2(float(R[1, 0]), float(R[0, 0]))
    else:
        # Gimbal lock: set roll = 0 and solve yaw
        roll = 0.0
        yaw = math.atan2(-float(R[0, 1]), float(R[1, 1]))

    return (roll, pitch, yaw)


def homogeneous_transform(rotation: np.ndarray, translation: Sequence[float]) -> np.ndarray:
    """Construct a 4x4 homogeneous transformation matrix from 3x3 R and 3-vector p."""
    R = np.asarray(rotation, dtype=np.float64)
    if not validate_rotation_matrix(R):
        raise InvalidTransformError("Invalid 3x3 rotation matrix provided to homogeneous_transform.")
    p = np.asarray(translation, dtype=np.float64)
    if p.shape != (3,) or not np.all(np.isfinite(p)):
        raise InvalidTransformError(f"Translation must be 3 finite numbers, got {translation!r}.")

    T = np.eye(4, dtype=np.float64)
    T[:3, :3] = R
    T[:3, 3] = p
    return T


def multiply_transforms(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Multiply two 4x4 homogeneous transformation matrices."""
    result = np.asarray(a, dtype=np.float64) @ np.asarray(b, dtype=np.float64)
    if not validate_transform_matrix(result):
        raise InvalidTransformError("Matrix multiplication produced an invalid transform.")
    return result


def validate_rotation_matrix(R: np.ndarray, atol: float = 1e-6) -> bool:
    """Verify R is a finite 3x3 orthogonal matrix with determinant +1."""
    arr = np.asarray(R, dtype=np.float64)
    if arr.shape != (3, 3) or not np.all(np.isfinite(arr)):
        return False
    if not np.allclose(arr.T @ arr, np.eye(3, dtype=np.float64), atol=atol):
        return False
    det = float(np.linalg.det(arr))
    return abs(det - 1.0) <= atol


def validate_transform_matrix(T: np.ndarray, atol: float = 1e-6) -> bool:
    """Verify T is a valid 4x4 homogeneous transformation matrix."""
    arr = np.asarray(T, dtype=np.float64)
    if arr.shape != (4, 4) or not np.all(np.isfinite(arr)):
        return False
    if not np.allclose(arr[3, :], np.array([0.0, 0.0, 0.0, 1.0]), atol=atol):
        return False
    return validate_rotation_matrix(arr[:3, :3], atol=atol)


def rotation_matrix_to_quaternion(R: np.ndarray) -> tuple[float, float, float, float]:
    """Convert a 3x3 rotation matrix to a unit quaternion [x, y, z, w] using Shepperd's method."""
    if not validate_rotation_matrix(R):
        raise InvalidTransformError("Cannot convert invalid rotation matrix to quaternion.")

    trace = float(R[0, 0] + R[1, 1] + R[2, 2])
    if trace > 0.0:
        s = 2.0 * math.sqrt(trace + 1.0)
        w = 0.25 * s
        x = float(R[2, 1] - R[1, 2]) / s
        y = float(R[0, 2] - R[2, 0]) / s
        z = float(R[1, 0] - R[0, 1]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = 2.0 * math.sqrt(1.0 + float(R[0, 0] - R[1, 1] - R[2, 2]))
        w = float(R[2, 1] - R[1, 2]) / s
        x = 0.25 * s
        y = float(R[0, 1] + R[1, 0]) / s
        z = float(R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = 2.0 * math.sqrt(1.0 + float(R[1, 1] - R[0, 0] - R[2, 2]))
        w = float(R[0, 2] - R[2, 0]) / s
        x = float(R[0, 1] + R[1, 0]) / s
        y = 0.25 * s
        z = float(R[1, 2] + R[2, 1]) / s
    else:
        s = 2.0 * math.sqrt(1.0 + float(R[2, 2] - R[0, 0] - R[1, 1]))
        w = float(R[1, 0] - R[0, 1]) / s
        x = float(R[0, 2] + R[2, 0]) / s
        y = float(R[1, 2] + R[2, 1]) / s
        z = 0.25 * s

    norm = math.sqrt(x * x + y * y + z * z + w * w)
    if norm <= 1e-12:
        raise InvalidTransformError("Degenerate quaternion norm.")
    return (x / norm, y / norm, z / norm, w / norm)
