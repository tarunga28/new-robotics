"""Safe URDF XML parser and loader for VISION-X."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from app.robot.joint_model import JointLimit, JointMimic, JointModel
from app.robot.link_model import Collision, Geometry, Inertia, Inertial, LinkModel, Origin, Visual
from app.robot.robot_model import RobotModel


class URDFLoadError(ValueError):
    """Raised when a URDF file is missing, unreadable, or contains malformed XML."""


def _parse_float_tuple(raw: str | None, expected_len: int, field_name: str) -> tuple[float, ...]:
    if raw is None or not raw.strip():
        return tuple(0.0 for _ in range(expected_len))
    parts = raw.strip().split()
    if len(parts) != expected_len:
        raise URDFLoadError(
            f"Expected {expected_len} floats for '{field_name}', got {len(parts)} ({raw!r})."
        )
    try:
        return tuple(float(p) for p in parts)
    except ValueError as exc:
        raise URDFLoadError(f"Invalid float value in '{field_name}': {raw!r}.") from exc


def _parse_optional_float(raw: str | None, field_name: str) -> float | None:
    if raw is None or raw.strip() == "":
        return None
    try:
        return float(raw.strip())
    except ValueError as exc:
        raise URDFLoadError(f"Invalid float for '{field_name}': {raw!r}.") from exc


def _parse_origin(element: ET.Element | None) -> Origin:
    if element is None:
        return Origin()
    xyz = _parse_float_tuple(element.attrib.get("xyz"), 3, "origin.xyz")
    rpy = _parse_float_tuple(element.attrib.get("rpy"), 3, "origin.rpy")
    return Origin(xyz=(xyz[0], xyz[1], xyz[2]), rpy=(rpy[0], rpy[1], rpy[2]))


def _resolve_mesh_path(filename: str, base_dir: Path | None) -> Path | None:
    cleaned = filename.strip()
    if not cleaned:
        return None
    if cleaned.startswith("file://"):
        cleaned = cleaned[len("file://") :]
    elif cleaned.startswith("package://"):
        # Strip package://<pkg_name>/ and resolve relative to base_dir if provided
        without_scheme = cleaned[len("package://") :]
        parts = without_scheme.split("/", 1)
        cleaned = parts[1] if len(parts) == 2 else parts[0]

    candidate = Path(cleaned)
    if candidate.is_absolute():
        return candidate
    if base_dir is not None:
        return (base_dir / candidate).resolve()
    return candidate


def _parse_geometry(geom_elem: ET.Element, base_dir: Path | None) -> Geometry:
    box = geom_elem.find("box")
    if box is not None:
        size = _parse_float_tuple(box.attrib.get("size"), 3, "box.size")
        return Geometry(kind="box", size=(size[0], size[1], size[2]))

    cylinder = geom_elem.find("cylinder")
    if cylinder is not None:
        radius = _parse_optional_float(cylinder.attrib.get("radius"), "cylinder.radius")
        length = _parse_optional_float(cylinder.attrib.get("length"), "cylinder.length")
        return Geometry(kind="cylinder", radius=radius, length=length)

    sphere = geom_elem.find("sphere")
    if sphere is not None:
        radius = _parse_optional_float(sphere.attrib.get("radius"), "sphere.radius")
        return Geometry(kind="sphere", radius=radius)

    mesh = geom_elem.find("mesh")
    if mesh is not None:
        filename = mesh.attrib.get("filename", "")
        scale_raw = mesh.attrib.get("scale")
        scale = None
        if scale_raw is not None:
            parsed_scale = _parse_float_tuple(scale_raw, 3, "mesh.scale")
            scale = (parsed_scale[0], parsed_scale[1], parsed_scale[2])
        resolved = _resolve_mesh_path(filename, base_dir)
        return Geometry(
            kind="mesh",
            filename=filename,
            resolved_mesh_path=resolved,
            scale=scale,
        )

    raise URDFLoadError("Unsupported or empty <geometry> element in URDF.")


def _parse_link(link_elem: ET.Element, base_dir: Path | None) -> LinkModel:
    name = link_elem.attrib.get("name", "").strip()
    if not name:
        raise URDFLoadError("Found <link> element without a 'name' attribute.")

    visuals: list[Visual] = []
    for visual_elem in link_elem.findall("visual"):
        geom_elem = visual_elem.find("geometry")
        if geom_elem is None:
            raise URDFLoadError(f"Link '{name}' has <visual> without <geometry>.")
        origin = _parse_origin(visual_elem.find("origin"))
        material_elem = visual_elem.find("material")
        material_name = material_elem.attrib.get("name") if material_elem is not None else None
        visuals.append(
            Visual(
                geometry=_parse_geometry(geom_elem, base_dir),
                origin=origin,
                name=visual_elem.attrib.get("name"),
                material_name=material_name,
            )
        )

    collisions: list[Collision] = []
    for coll_elem in link_elem.findall("collision"):
        geom_elem = coll_elem.find("geometry")
        if geom_elem is None:
            raise URDFLoadError(f"Link '{name}' has <collision> without <geometry>.")
        origin = _parse_origin(coll_elem.find("origin"))
        collisions.append(
            Collision(
                geometry=_parse_geometry(geom_elem, base_dir),
                origin=origin,
                name=coll_elem.attrib.get("name"),
            )
        )

    inertial: Inertial | None = None
    inertial_elem = link_elem.find("inertial")
    if inertial_elem is not None:
        mass_elem = inertial_elem.find("mass")
        inertia_elem = inertial_elem.find("inertia")
        if mass_elem is None or inertia_elem is None:
            raise URDFLoadError(
                f"Link '{name}' <inertial> must include both <mass> and <inertia>."
            )
        mass = _parse_optional_float(mass_elem.attrib.get("value"), f"{name}.inertial.mass")
        if mass is None:
            raise URDFLoadError(f"Link '{name}' <mass> is missing 'value' attribute.")
        inertia = Inertia(
            ixx=_parse_optional_float(inertia_elem.attrib.get("ixx"), "ixx") or 0.0,
            ixy=_parse_optional_float(inertia_elem.attrib.get("ixy"), "ixy") or 0.0,
            ixz=_parse_optional_float(inertia_elem.attrib.get("ixz"), "ixz") or 0.0,
            iyy=_parse_optional_float(inertia_elem.attrib.get("iyy"), "iyy") or 0.0,
            iyz=_parse_optional_float(inertia_elem.attrib.get("iyz"), "iyz") or 0.0,
            izz=_parse_optional_float(inertia_elem.attrib.get("izz"), "izz") or 0.0,
        )
        inertial = Inertial(
            mass=mass,
            inertia=inertia,
            origin=_parse_origin(inertial_elem.find("origin")),
        )

    return LinkModel(
        name=name,
        visuals=tuple(visuals),
        collisions=tuple(collisions),
        inertial=inertial,
    )


def _parse_joint(joint_elem: ET.Element) -> JointModel:
    name = joint_elem.attrib.get("name", "").strip()
    joint_type = joint_elem.attrib.get("type", "").strip()
    if not name:
        raise URDFLoadError("Found <joint> element without a 'name' attribute.")
    if not joint_type:
        raise URDFLoadError(f"Joint '{name}' is missing a 'type' attribute.")

    parent_elem = joint_elem.find("parent")
    child_elem = joint_elem.find("child")
    parent = parent_elem.attrib.get("link", "").strip() if parent_elem is not None else ""
    child = child_elem.attrib.get("link", "").strip() if child_elem is not None else ""

    origin = _parse_origin(joint_elem.find("origin"))

    axis: tuple[float, float, float] | None = None
    axis_elem = joint_elem.find("axis")
    if axis_elem is not None:
        parsed_axis = _parse_float_tuple(axis_elem.attrib.get("xyz"), 3, f"{name}.axis.xyz")
        axis = (parsed_axis[0], parsed_axis[1], parsed_axis[2])

    limits: JointLimit | None = None
    limit_elem = joint_elem.find("limit")
    if limit_elem is not None:
        limits = JointLimit(
            lower=_parse_optional_float(limit_elem.attrib.get("lower"), f"{name}.limit.lower"),
            upper=_parse_optional_float(limit_elem.attrib.get("upper"), f"{name}.limit.upper"),
            effort=_parse_optional_float(limit_elem.attrib.get("effort"), f"{name}.limit.effort"),
            velocity=_parse_optional_float(
                limit_elem.attrib.get("velocity"), f"{name}.limit.velocity"
            ),
        )

    mimic: JointMimic | None = None
    mimic_elem = joint_elem.find("mimic")
    if mimic_elem is not None:
        mimic_joint = mimic_elem.attrib.get("joint", "").strip()
        if not mimic_joint:
            raise URDFLoadError(f"Joint '{name}' <mimic> is missing 'joint' attribute.")
        multiplier = _parse_optional_float(
            mimic_elem.attrib.get("multiplier"), f"{name}.mimic.multiplier"
        )
        offset = _parse_optional_float(mimic_elem.attrib.get("offset"), f"{name}.mimic.offset")
        mimic = JointMimic(
            joint=mimic_joint,
            multiplier=1.0 if multiplier is None else multiplier,
            offset=0.0 if offset is None else offset,
        )

    return JointModel(
        name=name,
        joint_type=joint_type,
        parent=parent,
        child=child,
        origin=origin,
        axis=axis,
        limits=limits,
        mimic=mimic,
    )


def load_urdf_from_string(
    xml_content: str,
    *,
    base_dir: Path | None = None,
    urdf_path: Path | None = None,
) -> RobotModel:
    """Parse a URDF XML string into a RobotModel."""
    if not xml_content or not xml_content.strip():
        raise URDFLoadError("URDF XML content is empty.")

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as exc:
        raise URDFLoadError(f"Invalid URDF XML: {exc}") from exc

    if root.tag != "robot":
        raise URDFLoadError(f"Expected root element <robot>, found <{root.tag}>.")

    robot_name = root.attrib.get("name", "").strip()
    links: dict[str, LinkModel] = {}
    duplicate_links: list[str] = []
    for link_elem in root.findall("link"):
        link = _parse_link(link_elem, base_dir)
        if link.name in links:
            duplicate_links.append(link.name)
        links[link.name] = link

    joints: dict[str, JointModel] = {}
    duplicate_joints: list[str] = []
    for joint_elem in root.findall("joint"):
        joint = _parse_joint(joint_elem)
        if joint.name in joints:
            duplicate_joints.append(joint.name)
        joints[joint.name] = joint

    return RobotModel(
        name=robot_name,
        links=links,
        joints=joints,
        urdf_path=urdf_path,
        duplicate_link_names=tuple(duplicate_links),
        duplicate_joint_names=tuple(duplicate_joints),
    )


def load_urdf(urdf_path: Path | str) -> RobotModel:
    """Load and parse a URDF file from disk."""
    path = Path(urdf_path).resolve()
    if not path.is_file():
        raise URDFLoadError(f"URDF file not found: {path}")
    try:
        xml_content = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise URDFLoadError(f"Failed to read URDF file '{path}': {exc}") from exc

    return load_urdf_from_string(xml_content, base_dir=path.parent, urdf_path=path)
