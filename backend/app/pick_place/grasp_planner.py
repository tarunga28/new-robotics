"""Grasp, approach, lift, place, and retreat waypoint planner (Part 13)."""

import math
from typing import Any

from app.pick_place.task_config import PickPlaceConfig
from app.pick_place.task_errors import GraspPlanningError
from app.pick_place.task_types import DestinationSpec, GraspWaypoints


def plan_grasp_waypoints(
    world_object: dict[str, Any],
    destination: DestinationSpec,
    config: PickPlaceConfig = PickPlaceConfig(),
    *,
    object_height_m: float | None = None,
) -> GraspWaypoints:
    """Compute validated approach, grasp, lift, destination-approach, place, and retreat poses.

    Enforces monocular depth honesty: rejects objects with z=None unless an explicit
    object_height_m assumption is provided.
    """
    pos = world_object.get("robot_base_position")
    if not isinstance(pos, dict):
        raise GraspPlanningError("Object is missing robot_base_position.")
    x = pos.get("x")
    y = pos.get("y")
    z = pos.get("z")
    if x is None or y is None or not (math.isfinite(x) and math.isfinite(y)):
        raise GraspPlanningError("Object X/Y coordinates are missing or non-finite.")
    if z is None:
        if object_height_m is None or not math.isfinite(object_height_m):
            raise GraspPlanningError(
                "Object Z depth is unknown (monocular camera off-plane) and no explicit object_height_m was provided."
            )
        z = object_height_m
    if not math.isfinite(z):
        raise GraspPlanningError("Object Z coordinate is non-finite.")

    r = math.hypot(x, y)
    if r < config.min_reach_m or r > config.max_reach_m:
        raise GraspPlanningError(
            f"Object radial distance {r:.3f} m outside reachable workspace [{config.min_reach_m}, {config.max_reach_m}] m."
        )
    if z < config.workspace_z_min_m or z > config.workspace_z_max_m:
        raise GraspPlanningError(
            f"Object Z={z:.3f} m outside workspace [{config.workspace_z_min_m}, {config.workspace_z_max_m}] m."
        )

    dx, dy, dz = destination.position_m
    return GraspWaypoints(
        approach_m=(float(x), float(y), float(z + config.approach_clearance_m)),
        grasp_m=(float(x), float(y), float(z)),
        lift_m=(float(x), float(y), float(z + config.lift_clearance_m)),
        dest_approach_m=(float(dx), float(dy), float(dz + config.approach_clearance_m)),
        place_m=(float(dx), float(dy), float(dz)),
        retreat_m=(float(dx), float(dy), float(dz + config.retreat_clearance_m)),
    )
