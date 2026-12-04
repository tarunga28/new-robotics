"""Generic URDF-driven forward kinematics engine for VISION-X."""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping

import numpy as np

from app.kinematics.joint_transform import (
    SUPPORTED_JOINT_TYPES,
    compute_joint_transform,
    resolve_joint_positions,
)
from app.kinematics.kinematics_errors import (
    DisconnectedChainError,
    InvalidJointNameError,
    InvalidLinkNameError,
    InvalidURDFModelError,
)
from app.kinematics.kinematics_types import ForwardKinematicsResult, Pose
from app.kinematics.transformations import (
    identity_transform,
    multiply_transforms,
    rotation_matrix_to_quaternion,
    rotation_matrix_to_rpy,
)
from app.robot.joint_model import JointModel
from app.robot.robot_model import RobotModel


def _transform_to_pose(link_name: str, T: np.ndarray) -> Pose:
    R = T[:3, :3]
    quat = rotation_matrix_to_quaternion(R)
    roll, pitch, yaw = rotation_matrix_to_rpy(R)
    return Pose(
        link_name=link_name,
        transform=T.copy(),
        x=float(T[0, 3]),
        y=float(T[1, 3]),
        z=float(T[2, 3]),
        quaternion=quat,
        roll=roll,
        pitch=pitch,
        yaw=yaw,
    )


class ForwardKinematicsEngine:
    """Forward kinematics engine driven directly by a parsed RobotModel."""

    def __init__(self, model: RobotModel) -> None:
        if not model.links:
            raise InvalidURDFModelError("RobotModel contains no links.")
        root = model.root_link
        if root is None:
            raise InvalidURDFModelError(
                f"RobotModel '{model.name}' must have exactly one root link "
                f"(found {model.root_links})."
            )

        self._model = model
        self._root_link = root
        self._child_joints_by_parent: dict[str, list[JointModel]] = {
            link_name: [] for link_name in model.links
        }
        for joint in model.joints.values():
            if joint.parent in self._child_joints_by_parent and joint.child in model.links:
                self._child_joints_by_parent[joint.parent].append(joint)

        # Verify all links are reachable from root
        self._reachable_links = self._compute_reachable_links()
        self._default_end_effector_link = self._determine_default_end_effector()

    @property
    def model(self) -> RobotModel:
        return self._model

    @property
    def root_link(self) -> str:
        return self._root_link

    @property
    def default_end_effector_link(self) -> str:
        return self._default_end_effector_link

    @property
    def supported_joint_types(self) -> list[str]:
        return sorted(SUPPORTED_JOINT_TYPES)

    def _compute_reachable_links(self) -> set[str]:
        visited: set[str] = set()
        queue: deque[str] = deque([self._root_link])
        while queue:
            current = queue.popleft()
            if current in visited:
                continue
            visited.add(current)
            for joint in self._child_joints_by_parent.get(current, []):
                if joint.child not in visited:
                    queue.append(joint.child)
        return visited

    def _determine_default_end_effector(self) -> str:
        """Select the deepest link in the kinematic tree as the default end-effector."""
        deepest_link = self._root_link
        deepest_depth = 0
        queue: deque[tuple[str, int]] = deque([(self._root_link, 0)])
        visited: set[str] = {self._root_link}

        while queue:
            link, depth = queue.popleft()
            if depth > deepest_depth:
                deepest_depth = depth
                deepest_link = link
            for joint in self._child_joints_by_parent.get(link, []):
                if joint.child not in visited:
                    visited.add(joint.child)
                    queue.append((joint.child, depth + 1))

        return deepest_link

    def calculate_joint_transform(self, joint_name: str, position: float) -> np.ndarray:
        """Calculate T_parent_child for a single joint at the given position."""
        joint = self._model.get_joint(joint_name)
        if joint is None:
            raise InvalidJointNameError(
                f"Unknown joint '{joint_name}'. Available joints: {', '.join(self._model.joint_names)}."
            )
        return compute_joint_transform(joint, position)

    def calculate_all_link_transforms(
        self,
        joint_positions: Mapping[str, float],
        *,
        default_missing_to_zero: bool = False,
        check_limits: bool = True,
    ) -> dict[str, Pose]:
        """Calculate world-frame poses for every link reachable from the root link."""
        resolved = resolve_joint_positions(
            self._model,
            joint_positions,
            default_missing_to_zero=default_missing_to_zero,
            check_limits=check_limits,
        )

        transforms: dict[str, np.ndarray] = {self._root_link: identity_transform()}
        queue: deque[str] = deque([self._root_link])

        while queue:
            parent_link = queue.popleft()
            parent_T = transforms[parent_link]
            for joint in self._child_joints_by_parent.get(parent_link, []):
                if joint.child in transforms:
                    continue
                joint_T = compute_joint_transform(joint, resolved[joint.name])
                transforms[joint.child] = multiply_transforms(parent_T, joint_T)
                queue.append(joint.child)

        unreached = sorted(set(self._model.links.keys()) - set(transforms.keys()))
        if unreached:
            raise DisconnectedChainError(
                f"Disconnected link(s) not reachable from root '{self._root_link}': "
                f"{', '.join(unreached)}."
            )

        return {
            link_name: _transform_to_pose(link_name, T)
            for link_name, T in transforms.items()
        }

    def calculate_link_transform(
        self,
        target_link: str,
        joint_positions: Mapping[str, float],
        *,
        default_missing_to_zero: bool = False,
        check_limits: bool = True,
    ) -> Pose:
        """Calculate the pose of a specific link in the root frame."""
        if target_link not in self._model.links:
            raise InvalidLinkNameError(
                f"Unknown link '{target_link}'. Available links: {', '.join(self._model.link_names)}."
            )
        if target_link not in self._reachable_links:
            raise DisconnectedChainError(
                f"Link '{target_link}' is disconnected from root link '{self._root_link}'."
            )
        all_poses = self.calculate_all_link_transforms(
            joint_positions,
            default_missing_to_zero=default_missing_to_zero,
            check_limits=check_limits,
        )
        return all_poses[target_link]

    def calculate_end_effector_pose(
        self,
        joint_positions: Mapping[str, float],
        *,
        target_link: str | None = None,
        default_missing_to_zero: bool = False,
        check_limits: bool = True,
    ) -> Pose:
        """Calculate the end-effector (or specified target link) pose."""
        resolved_target = target_link or self._default_end_effector_link
        return self.calculate_link_transform(
            resolved_target,
            joint_positions,
            default_missing_to_zero=default_missing_to_zero,
            check_limits=check_limits,
        )

    def calculate_forward_kinematics(
        self,
        joint_positions: Mapping[str, float],
        *,
        target_link: str | None = None,
        default_missing_to_zero: bool = False,
        check_limits: bool = True,
    ) -> ForwardKinematicsResult:
        """Evaluate full forward kinematics and return all link poses plus end-effector pose."""
        resolved_target = target_link or self._default_end_effector_link
        if resolved_target not in self._model.links:
            raise InvalidLinkNameError(
                f"Unknown target link '{resolved_target}'. "
                f"Available links: {', '.join(self._model.link_names)}."
            )
        resolved_positions = resolve_joint_positions(
            self._model,
            joint_positions,
            default_missing_to_zero=default_missing_to_zero,
            check_limits=check_limits,
        )
        all_poses = self.calculate_all_link_transforms(
            joint_positions,
            default_missing_to_zero=default_missing_to_zero,
            check_limits=check_limits,
        )
        return ForwardKinematicsResult(
            robot_name=self._model.name,
            root_link=self._root_link,
            target_link=resolved_target,
            end_effector_pose=all_poses[resolved_target],
            link_poses=all_poses,
            resolved_joint_positions=resolved_positions,
        )
