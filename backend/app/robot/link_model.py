"""Link data models representing URDF geometry and inertial properties."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Origin:
    """3D pose offset (xyz in meters, rpy in radians)."""

    xyz: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rpy: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def to_dict(self) -> dict[str, list[float]]:
        return {"xyz": list(self.xyz), "rpy": list(self.rpy)}


@dataclass(frozen=True)
class Geometry:
    """URDF geometry primitive or mesh reference."""

    kind: str  # "box", "cylinder", "sphere", "mesh"
    size: tuple[float, float, float] | None = None
    radius: float | None = None
    length: float | None = None
    filename: str | None = None
    resolved_mesh_path: Path | None = None
    scale: tuple[float, float, float] | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"kind": self.kind}
        if self.size is not None:
            data["size"] = list(self.size)
        if self.radius is not None:
            data["radius"] = self.radius
        if self.length is not None:
            data["length"] = self.length
        if self.filename is not None:
            data["filename"] = self.filename
        if self.resolved_mesh_path is not None:
            data["resolved_mesh_path"] = str(self.resolved_mesh_path)
        if self.scale is not None:
            data["scale"] = list(self.scale)
        return data


@dataclass(frozen=True)
class Visual:
    """URDF visual element."""

    geometry: Geometry
    origin: Origin = field(default_factory=Origin)
    name: str | None = None
    material_name: str | None = None


@dataclass(frozen=True)
class Collision:
    """URDF collision element."""

    geometry: Geometry
    origin: Origin = field(default_factory=Origin)
    name: str | None = None


@dataclass(frozen=True)
class Inertia:
    """3x3 symmetric inertia tensor components."""

    ixx: float
    ixy: float
    ixz: float
    iyy: float
    iyz: float
    izz: float

    def is_valid(self) -> bool:
        return self.ixx > 0.0 and self.iyy > 0.0 and self.izz > 0.0


@dataclass(frozen=True)
class Inertial:
    """URDF inertial properties for a link."""

    mass: float
    inertia: Inertia
    origin: Origin = field(default_factory=Origin)


@dataclass(frozen=True)
class LinkModel:
    """Parsed representation of a URDF robot link."""

    name: str
    visuals: tuple[Visual, ...] = ()
    collisions: tuple[Collision, ...] = ()
    inertial: Inertial | None = None

    @property
    def mesh_geometries(self) -> tuple[Geometry, ...]:
        meshes: list[Geometry] = []
        for visual in self.visuals:
            if visual.geometry.kind == "mesh":
                meshes.append(visual.geometry)
        for collision in self.collisions:
            if collision.geometry.kind == "mesh":
                meshes.append(collision.geometry)
        return tuple(meshes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "visual_count": len(self.visuals),
            "collision_count": len(self.collisions),
            "has_inertial": self.inertial is not None,
            "mass": self.inertial.mass if self.inertial is not None else None,
        }
