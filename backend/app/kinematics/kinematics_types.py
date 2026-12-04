"""Typed data structures for forward kinematics inputs and outputs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class Pose:
    """Calculated 6-DOF pose for a single robot link.

    Quaternion convention: [x, y, z, w] (scalar-last, unit-normalized).
    Euler angles (roll, pitch, yaw) are in radians following URDF convention:
    R = Rz(yaw) @ Ry(pitch) @ Rx(roll).
    Positions (x, y, z) are in metres.
    """

    link_name: str
    transform: np.ndarray
    x: float
    y: float
    z: float
    quaternion: tuple[float, float, float, float]
    roll: float
    pitch: float
    yaw: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "link_name": self.link_name,
            "transformation_matrix": self.transform.tolist(),
            "x": self.x,
            "y": self.y,
            "z": self.z,
            "quaternion": list(self.quaternion),
            "quaternion_convention": "xyzw",
            "roll": self.roll,
            "pitch": self.pitch,
            "yaw": self.yaw,
        }


@dataclass(frozen=True)
class ForwardKinematicsResult:
    """Complete output of a forward kinematics evaluation."""

    robot_name: str
    root_link: str
    target_link: str
    end_effector_pose: Pose
    link_poses: dict[str, Pose]
    resolved_joint_positions: dict[str, float]
