"""Main RobotModel interface exposing links, joints, hierarchy, and actuators."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.robot.joint_model import JointModel
from app.robot.link_model import LinkModel


@dataclass
class RobotModel:
    """In-memory representation of a parsed URDF robot model."""

    name: str
    links: dict[str, LinkModel]
    joints: dict[str, JointModel]
    urdf_path: Path | None = None
    duplicate_link_names: tuple[str, ...] = ()
    duplicate_joint_names: tuple[str, ...] = ()
    _hierarchy_cache: dict[str, list[str]] | None = field(default=None, repr=False, compare=False)

    def get_link(self, name: str) -> LinkModel | None:
        return self.links.get(name)

    def get_joint(self, name: str) -> JointModel | None:
        return self.joints.get(name)

    @property
    def link_names(self) -> list[str]:
        return list(self.links.keys())

    @property
    def joint_names(self) -> list[str]:
        return list(self.joints.keys())

    @property
    def actuated_joints(self) -> list[JointModel]:
        """Independently controlled actuator joints (excludes fixed and mimic joints)."""
        return [joint for joint in self.joints.values() if joint.is_actuated]

    @property
    def mimic_joints(self) -> list[JointModel]:
        """Passive joints mechanically coupled via URDF <mimic>."""
        return [joint for joint in self.joints.values() if joint.is_mimic]

    @property
    def root_links(self) -> list[str]:
        """Links that never appear as a child of any joint."""
        child_links = {joint.child for joint in self.joints.values() if joint.child}
        return [link_name for link_name in self.links if link_name not in child_links]

    @property
    def root_link(self) -> str | None:
        """Primary root link if uniquely defined, otherwise None."""
        roots = self.root_links
        return roots[0] if len(roots) == 1 else None

    @property
    def link_hierarchy(self) -> dict[str, list[str]]:
        """Mapping from parent link name to ordered list of child link names."""
        if self._hierarchy_cache is None:
            hierarchy: dict[str, list[str]] = {link_name: [] for link_name in self.links}
            for joint in self.joints.values():
                if joint.parent in hierarchy and joint.child in self.links:
                    hierarchy[joint.parent].append(joint.child)
            self._hierarchy_cache = hierarchy
        return self._hierarchy_cache

    def get_info(self, status: str | None = None) -> dict[str, Any]:
        """Return structured summary information for API responses."""
        return {
            "name": self.name,
            "link_count": len(self.links),
            "joint_count": len(self.joints),
            "actuator_count": len(self.actuated_joints),
            "root_link": self.root_link,
            "status": status if status is not None else "loaded",
        }
