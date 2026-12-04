"""Automated structural, kinematic, and hardware-architecture validator for RobotModel."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any

from app.robot.robot_config import RobotConfig, robot_config
from app.robot.robot_model import RobotModel


@dataclass(frozen=True)
class ValidationResult:
    """Structured result from validating a RobotModel."""

    valid: bool
    errors: tuple[str, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)
    summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "summary": self.summary,
        }


class ModelValidator:
    """Validates a parsed RobotModel against URDF and VISION-X constraints."""

    def __init__(self, config: RobotConfig = robot_config) -> None:
        self._config = config

    def validate(self, model: RobotModel) -> ValidationResult:
        errors: list[str] = []
        warnings: list[str] = []

        # 1. Non-empty robot definition
        if not model.name:
            errors.append("Robot model is missing a robot name.")
        if not model.links:
            errors.append("Robot model defines no links.")

        # 2. Unique link names
        for dup_link in model.duplicate_link_names:
            errors.append(f"Duplicate link name detected: '{dup_link}'.")

        # 3. Unique joint names
        for dup_joint in model.duplicate_joint_names:
            errors.append(f"Duplicate joint name detected: '{dup_joint}'.")

        # 4. Valid parent-child references & intrinsic joint validation (axes, limits, types)
        child_parent_count: dict[str, int] = {}
        for joint in model.joints.values():
            errors.extend(joint.validate())
            if joint.parent and joint.parent not in model.links:
                errors.append(
                    f"Joint '{joint.name}' references unknown parent link '{joint.parent}'."
                )
            if joint.child and joint.child not in model.links:
                errors.append(
                    f"Joint '{joint.name}' references unknown child link '{joint.child}'."
                )
            if joint.child:
                child_parent_count[joint.child] = child_parent_count.get(joint.child, 0) + 1

        for link_name, count in child_parent_count.items():
            if count > 1:
                errors.append(
                    f"Link '{link_name}' is referenced as child by {count} joints (expected at most 1)."
                )

        # 5 & 6. Valid root link and connected hierarchy
        roots = model.root_links
        if len(roots) == 0 and model.links:
            errors.append("No root link found (possible cycle in joint hierarchy).")
        elif len(roots) > 1:
            errors.append(
                f"Expected exactly 1 root link, found {len(roots)}: {', '.join(roots)}."
            )
        elif len(roots) == 1:
            root = roots[0]
            visited = self._traverse_from_root(model, root)
            unreached = sorted(set(model.links.keys()) - visited)
            if unreached:
                errors.append(
                    f"Disconnected links not reachable from root '{root}': {', '.join(unreached)}."
                )

        # 7. Exactly four independently controlled actuators (mimic joints excluded)
        actuated = model.actuated_joints
        expected_count = self._config.expected_actuator_count
        if len(actuated) != expected_count:
            actuated_names = ", ".join(j.name for j in actuated) or "none"
            errors.append(
                f"Expected exactly {expected_count} independently controlled actuators, "
                f"found {len(actuated)} ({actuated_names})."
            )

        # 8. Valid gripper mimic-joint references
        for joint in model.mimic_joints:
            assert joint.mimic is not None
            target_name = joint.mimic.joint
            if target_name == joint.name:
                errors.append(f"Mimic joint '{joint.name}' cannot mimic itself.")
            elif target_name not in model.joints:
                errors.append(
                    f"Mimic joint '{joint.name}' references unknown joint '{target_name}'."
                )
            else:
                target_joint = model.joints[target_name]
                if target_joint.joint_type == "fixed":
                    errors.append(
                        f"Mimic joint '{joint.name}' cannot mimic fixed joint '{target_name}'."
                    )
                if target_joint.is_mimic:
                    errors.append(
                        f"Mimic joint '{joint.name}' cannot mimic another mimic joint '{target_name}'."
                    )

        # 9. Existing mesh files & 10. Valid inertial properties
        for link in model.links.values():
            for mesh in link.mesh_geometries:
                if mesh.resolved_mesh_path is None:
                    errors.append(
                        f"Link '{link.name}' mesh '{mesh.filename}' could not be resolved to a file path."
                    )
                elif not mesh.resolved_mesh_path.is_file():
                    errors.append(
                        f"Link '{link.name}' references missing mesh file: '{mesh.filename}' "
                        f"(resolved: '{mesh.resolved_mesh_path}')."
                    )

            if link.inertial is None:
                warnings.append(f"Link '{link.name}' has no <inertial> properties defined.")
            else:
                if link.inertial.mass <= 0.0:
                    errors.append(
                        f"Link '{link.name}' has non-positive mass ({link.inertial.mass})."
                    )
                if not link.inertial.inertia.is_valid():
                    errors.append(
                        f"Link '{link.name}' has invalid diagonal inertia components "
                        f"(ixx={link.inertial.inertia.ixx}, iyy={link.inertial.inertia.iyy}, "
                        f"izz={link.inertial.inertia.izz}); all must be positive."
                    )

        valid = len(errors) == 0
        if valid:
            summary = (
                f"Robot model '{model.name}' is valid: "
                f"{len(model.links)} links, {len(model.joints)} joints, "
                f"{len(actuated)} independent actuators, {len(model.mimic_joints)} mimic joint(s)."
            )
        else:
            summary = (
                f"Robot model '{model.name}' failed validation with "
                f"{len(errors)} error(s) and {len(warnings)} warning(s)."
            )

        return ValidationResult(
            valid=valid,
            errors=tuple(errors),
            warnings=tuple(warnings),
            summary=summary,
        )

    @staticmethod
    def _traverse_from_root(model: RobotModel, root: str) -> set[str]:
        visited: set[str] = set()
        queue: deque[str] = deque([root])
        hierarchy = model.link_hierarchy
        while queue:
            current = queue.popleft()
            if current in visited:
                continue
            visited.add(current)
            for child in hierarchy.get(current, []):
                if child not in visited:
                    queue.append(child)
        return visited
