"""Joint data models representing URDF joint kinematics, limits, and mimic behavior."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from app.robot.link_model import Origin

VALID_JOINT_TYPES: frozenset[str] = frozenset(
    {"revolute", "continuous", "prismatic", "fixed", "floating", "planar"}
)
MOVABLE_JOINT_TYPES: frozenset[str] = frozenset(
    {"revolute", "continuous", "prismatic", "planar"}
)


@dataclass(frozen=True)
class JointLimit:
    """URDF joint limit specification."""

    lower: float | None = None
    upper: float | None = None
    effort: float | None = None
    velocity: float | None = None

    def to_dict(self) -> dict[str, float | None]:
        return {
            "lower": self.lower,
            "upper": self.upper,
            "effort": self.effort,
            "velocity": self.velocity,
        }


@dataclass(frozen=True)
class JointMimic:
    """URDF mimic specification coupling a passive joint to another joint."""

    joint: str
    multiplier: float = 1.0
    offset: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "joint": self.joint,
            "multiplier": self.multiplier,
            "offset": self.offset,
        }


@dataclass(frozen=True)
class JointModel:
    """Parsed representation of a URDF robot joint."""

    name: str
    joint_type: str
    parent: str
    child: str
    origin: Origin = field(default_factory=Origin)
    axis: tuple[float, float, float] | None = None
    limits: JointLimit | None = None
    mimic: JointMimic | None = None

    @property
    def is_mimic(self) -> bool:
        return self.mimic is not None

    @property
    def is_actuated(self) -> bool:
        """True if this joint is independently actuated (non-fixed and non-mimic)."""
        return self.joint_type != "fixed" and not self.is_mimic

    def has_valid_axis(self) -> bool:
        if self.joint_type not in MOVABLE_JOINT_TYPES:
            return True
        if self.axis is None:
            return False
        norm = math.sqrt(sum(component * component for component in self.axis))
        return norm > 1e-9

    def validate(self) -> list[str]:
        """Validate this joint's intrinsic configuration and return error messages."""
        errors: list[str] = []

        if self.joint_type not in VALID_JOINT_TYPES:
            errors.append(
                f"Joint '{self.name}' has unsupported joint type '{self.joint_type}'."
            )

        if not self.parent:
            errors.append(f"Joint '{self.name}' is missing a parent link.")
        if not self.child:
            errors.append(f"Joint '{self.name}' is missing a child link.")
        if self.parent and self.child and self.parent == self.child:
            errors.append(
                f"Joint '{self.name}' cannot have the same link '{self.parent}' as both parent and child."
            )

        if self.joint_type in MOVABLE_JOINT_TYPES and not self.has_valid_axis():
            errors.append(
                f"Joint '{self.name}' ({self.joint_type}) must define a non-zero axis vector."
            )

        if self.joint_type == "revolute":
            if self.limits is None:
                errors.append(
                    f"Revolute joint '{self.name}' is missing required <limit> definition."
                )
            else:
                if self.limits.lower is None or self.limits.upper is None:
                    errors.append(
                        f"Revolute joint '{self.name}' must define both lower and upper limits."
                    )
                elif self.limits.lower >= self.limits.upper:
                    errors.append(
                        f"Revolute joint '{self.name}' has invalid limits: "
                        f"lower ({self.limits.lower}) must be less than upper ({self.limits.upper})."
                    )
                if self.limits.effort is None or self.limits.effort <= 0.0:
                    errors.append(
                        f"Revolute joint '{self.name}' must define positive effort limit."
                    )
                if self.limits.velocity is None or self.limits.velocity <= 0.0:
                    errors.append(
                        f"Revolute joint '{self.name}' must define positive velocity limit."
                    )

        return errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.joint_type,
            "parent": self.parent,
            "child": self.child,
            "origin": self.origin.to_dict(),
            "axis": list(self.axis) if self.axis is not None else None,
            "limits": self.limits.to_dict() if self.limits is not None else None,
            "is_actuated": self.is_actuated,
            "mimic": self.mimic.to_dict() if self.mimic is not None else None,
        }
