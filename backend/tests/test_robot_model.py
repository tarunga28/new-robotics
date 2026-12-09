"""Automated tests for URDF loading, robot model parsing, and validation."""

from pathlib import Path

import pytest

from app.robot import ModelValidator, RobotConfig, URDFLoadError, load_urdf, load_urdf_from_string


@pytest.fixture()
def vision_x_model():
    config = RobotConfig.from_env()
    return load_urdf(config.urdf_path)


def test_urdf_loading(vision_x_model) -> None:
    assert vision_x_model.name == "VISION-X"
    assert vision_x_model.urdf_path is not None
    assert vision_x_model.urdf_path.is_file()


def test_invalid_urdf_handling(tmp_path: Path) -> None:
    missing_path = tmp_path / "does_not_exist.urdf"
    with pytest.raises(URDFLoadError, match="not found"):
        load_urdf(missing_path)

    with pytest.raises(URDFLoadError, match="Invalid URDF XML"):
        load_urdf_from_string("<robot name='broken'><link name='a'></robot>")

    with pytest.raises(URDFLoadError, match="Expected root element <robot>"):
        load_urdf_from_string("<not_a_robot/>")


def test_link_parsing(vision_x_model) -> None:
    assert len(vision_x_model.links) == 7
    base = vision_x_model.get_link("base_link")
    assert base is not None
    assert len(base.visuals) == 2
    assert len(base.collisions) == 2
    assert base.visuals[0].geometry.kind == "cylinder"
    enclosure_visual = next(v for v in base.visuals if v.geometry.kind == "box")
    assert enclosure_visual.geometry.size == pytest.approx((0.160, 0.076, 0.042))
    assert enclosure_visual.origin.xyz == pytest.approx((0.0, -0.104, 0.029))
    enclosure_collision = next(c for c in base.collisions if c.geometry.kind == "box")
    assert enclosure_collision.geometry.size == pytest.approx((0.160, 0.076, 0.042))
    assert enclosure_collision.origin.xyz == pytest.approx((0.0, -0.104, 0.029))
    assert base.inertial is not None
    assert base.inertial.mass > 0.0
    assert base.inertial.inertia.is_valid()


def test_joint_parsing(vision_x_model) -> None:
    assert len(vision_x_model.joints) == 6
    shoulder = vision_x_model.get_joint("shoulder_joint")
    assert shoulder is not None
    assert shoulder.joint_type == "revolute"
    assert shoulder.origin.xyz == (0.0, 0.0, 0.06)


def test_parent_child_relationships(vision_x_model) -> None:
    hierarchy = vision_x_model.link_hierarchy
    assert hierarchy["base_link"] == ["turret_link"]
    assert hierarchy["turret_link"] == ["upper_arm_link"]
    assert hierarchy["upper_arm_link"] == ["forearm_link"]
    assert hierarchy["forearm_link"] == ["gripper_base_link"]
    assert set(hierarchy["gripper_base_link"]) == {
        "gripper_left_finger_link",
        "gripper_right_finger_link",
    }


def test_joint_axis_parsing(vision_x_model) -> None:
    assert vision_x_model.get_joint("base_joint").axis == (0.0, 0.0, 1.0)
    assert vision_x_model.get_joint("shoulder_joint").axis == (0.0, 1.0, 0.0)
    assert vision_x_model.get_joint("elbow_joint").axis == (0.0, 1.0, 0.0)
    assert vision_x_model.get_joint("gripper_joint").axis == (1.0, 0.0, 0.0)


def test_joint_limit_parsing(vision_x_model) -> None:
    elbow = vision_x_model.get_joint("elbow_joint")
    assert elbow is not None
    assert elbow.limits is not None
    assert elbow.limits.lower == pytest.approx(-1.5708)
    assert elbow.limits.upper == pytest.approx(1.5708)
    assert elbow.limits.effort == pytest.approx(1.5)
    assert elbow.limits.velocity == pytest.approx(2.0)


def test_root_link_identification(vision_x_model) -> None:
    assert vision_x_model.root_links == ["base_link"]
    assert vision_x_model.root_link == "base_link"


def test_exactly_four_independent_actuators(vision_x_model) -> None:
    actuated = vision_x_model.actuated_joints
    assert len(actuated) == 4
    assert [j.name for j in actuated] == [
        "base_joint",
        "shoulder_joint",
        "elbow_joint",
        "gripper_joint",
    ]


def test_mimic_joint_handling(vision_x_model) -> None:
    mimic_joints = vision_x_model.mimic_joints
    assert len(mimic_joints) == 1
    mimic = mimic_joints[0]
    assert mimic.name == "gripper_mimic_joint"
    assert mimic.is_mimic is True
    assert mimic.is_actuated is False
    assert mimic.mimic is not None
    assert mimic.mimic.joint == "gripper_joint"
    assert mimic.mimic.multiplier == pytest.approx(-1.0)


def test_missing_mesh_detection(tmp_path: Path) -> None:
    urdf_xml = """
    <robot name="MESH-TEST">
      <link name="base_link">
        <visual>
          <geometry><mesh filename="meshes/missing_part.stl"/></geometry>
        </visual>
        <inertial>
          <mass value="1.0"/>
          <inertia ixx="0.01" ixy="0" ixz="0" iyy="0.01" iyz="0" izz="0.01"/>
        </inertial>
      </link>
    </robot>
    """
    model = load_urdf_from_string(urdf_xml, base_dir=tmp_path)
    result = ModelValidator().validate(model)
    assert result.valid is False
    assert any("missing mesh file" in err for err in result.errors)


def test_invalid_model_detection() -> None:
    # Duplicate link, invalid revolute limits, zero axis, bad mimic target, wrong actuator count
    bad_urdf = """
    <robot name="BAD-BOT">
      <link name="base_link"/>
      <link name="base_link"/>
      <link name="orphan_link">
        <inertial>
          <mass value="-1.0"/>
          <inertia ixx="0.0" ixy="0" ixz="0" iyy="0.01" iyz="0" izz="0.01"/>
        </inertial>
      </link>
      <joint name="j1" type="revolute">
        <parent link="base_link"/>
        <child link="missing_link"/>
        <axis xyz="0 0 0"/>
        <limit lower="1.0" upper="0.5" effort="0" velocity="-1"/>
      </joint>
      <joint name="j_mimic" type="revolute">
        <parent link="base_link"/>
        <child link="orphan_link"/>
        <axis xyz="0 0 1"/>
        <limit lower="-1.0" upper="1.0" effort="1.0" velocity="1.0"/>
        <mimic joint="nonexistent_joint" multiplier="1.0"/>
      </joint>
    </robot>
    """
    model = load_urdf_from_string(bad_urdf)
    result = ModelValidator().validate(model)
    assert result.valid is False
    joined = "\n".join(result.errors)
    assert "Duplicate link name" in joined
    assert "unknown child link" in joined
    assert "non-zero axis" in joined
    assert "invalid limits" in joined
    assert "non-positive mass" in joined
    assert "unknown joint 'nonexistent_joint'" in joined
    assert "Expected exactly 4 independently controlled actuators" in joined


def test_vision_x_model_passes_validation(vision_x_model) -> None:
    result = ModelValidator().validate(vision_x_model)
    assert result.valid is True
    assert result.errors == ()
    assert result.warnings == ()
    assert "4 independent actuators" in result.summary
