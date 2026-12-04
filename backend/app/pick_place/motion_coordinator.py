"""Motion coordinator integrating Part 4 IK, Part 5 Trajectory, and Part 12 Safety."""

from dataclasses import dataclass
import time

from app.actuators import ActuatorSafetyState
from app.actuators.calibration import ServoCalibrationBundle
from app.actuators.safety import validate_trajectory_against_limits
from app.kinematics import ForwardKinematicsEngine, InverseKinematicsSolver
from app.motion import Trajectory, TrajectoryPlanner
from app.pick_place.task_config import PickPlaceConfig
from app.pick_place.task_errors import GraspPlanningError, TaskValidationError
from app.pick_place.task_types import GraspWaypoints
from app.robot import RobotConfig, load_urdf


@dataclass(frozen=True)
class PlannedSegment:
    name: str
    trajectory: Trajectory
    gripper_target_rad: float


@dataclass(frozen=True)
class CompleteMotionPlan:
    segments: tuple[PlannedSegment, ...]
    ik_time_ms: float
    trajectory_time_ms: float


def plan_and_validate_pick_place_motion(
    waypoints: GraspWaypoints,
    config: PickPlaceConfig,
    calibration_bundle: ServoCalibrationBundle,
    safety_state: ActuatorSafetyState,
    *,
    require_calibrated: bool = False,
) -> CompleteMotionPlan:
    """Solve Part 4 IK for all 6 waypoints, generate Part 5 trajectories, and validate via Part 12."""
    model = load_urdf(RobotConfig.from_env().urdf_path)
    fk = ForwardKinematicsEngine(model)
    ik = InverseKinematicsSolver(fk)
    planner = TrajectoryPlanner(model)

    home = {j.name: 0.0 for j in model.actuated_joints}
    home["gripper_joint"] = config.gripper_open_rad

    t_ik_start = time.perf_counter()
    solved_poses: dict[str, dict[str, float]] = {}
    pose_targets = [
        ("approach", waypoints.approach_m, config.gripper_open_rad),
        ("grasp", waypoints.grasp_m, config.gripper_open_rad),
        ("lift", waypoints.lift_m, config.gripper_close_rad),
        ("dest_approach", waypoints.dest_approach_m, config.gripper_close_rad),
        ("place", waypoints.place_m, config.gripper_close_rad),
        ("retreat", waypoints.retreat_m, config.gripper_open_rad),
    ]
    prev_seed = dict(home)
    for name, xyz, grip in pose_targets:
        res = ik.solve_position(xyz, initial_positions=prev_seed)
        if not res.converged:
            raise GraspPlanningError(
                f"IK failed to converge for waypoint '{name}' at {xyz} (err={res.position_error:.4f} m)."
            )
        joints = dict(res.joint_positions)
        joints["gripper_joint"] = grip
        solved_poses[name] = joints
        prev_seed = joints
    ik_time_ms = (time.perf_counter() - t_ik_start) * 1000.0

    # Build synchronized trajectory segments
    t_traj_start = time.perf_counter()
    grasp_closed = dict(solved_poses["grasp"])
    grasp_closed["gripper_joint"] = config.gripper_close_rad
    place_open = dict(solved_poses["place"])
    place_open["gripper_joint"] = config.gripper_open_rad

    segment_specs = [
        ("move_to_approach", home, solved_poses["approach"], config.gripper_open_rad),
        ("descend_to_object", solved_poses["approach"], solved_poses["grasp"], config.gripper_open_rad),
        ("close_gripper", solved_poses["grasp"], grasp_closed, config.gripper_close_rad),
        ("lift_object", grasp_closed, solved_poses["lift"], config.gripper_close_rad),
        ("move_to_destination", solved_poses["lift"], solved_poses["dest_approach"], config.gripper_close_rad),
        ("descend_to_destination", solved_poses["dest_approach"], solved_poses["place"], config.gripper_close_rad),
        ("open_gripper", solved_poses["place"], place_open, config.gripper_open_rad),
        ("retreat", place_open, solved_poses["retreat"], config.gripper_open_rad),
        ("return_home", solved_poses["retreat"], home, config.gripper_open_rad),
    ]

    segments: list[PlannedSegment] = []
    for seg_name, q_start, q_end, grip_rad in segment_specs:
        traj = planner.plan(q_start, q_end, speed_scale=config.speed_scale)
        val = validate_trajectory_against_limits(
            traj,
            calibration_bundle,
            safety_state,
            require_calibrated=require_calibrated,
        )
        if not val["approved"]:
            raise TaskValidationError(f"Segment '{seg_name}' failed Part 12 validation: {val['errors']}")
        segments.append(PlannedSegment(name=seg_name, trajectory=traj, gripper_target_rad=grip_rad))

    traj_time_ms = (time.perf_counter() - t_traj_start) * 1000.0
    return CompleteMotionPlan(
        segments=tuple(segments),
        ik_time_ms=ik_time_ms,
        trajectory_time_ms=traj_time_ms,
    )
