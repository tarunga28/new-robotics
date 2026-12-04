"""Deterministic object selection from Part 8/Part 9 world-transformed detections."""

import math
from typing import Any

from app.pick_place.task_errors import ObjectSelectionError


def select_target_object(
    world_objects: list[dict[str, Any]],
    *,
    object_id: str | None = None,
    colour: str | None = None,
    shape: str | None = None,
    exclude_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Select one valid world-transformed object deterministically."""
    excluded = exclude_ids or set()
    candidates = []
    for obj in world_objects:
        oid = str(obj.get("object_id", ""))
        if not oid or oid in excluded:
            continue
        pos = obj.get("robot_base_position")
        if not isinstance(pos, dict) or pos.get("x") is None or pos.get("y") is None:
            continue
        if object_id is not None and oid != object_id:
            continue
        if colour is not None and str(obj.get("label", "")).lower() != colour.lower():
            continue
        if shape is not None and str(obj.get("shape", "")).lower() != shape.lower():
            continue
        candidates.append(obj)

    if not candidates:
        raise ObjectSelectionError("No valid detected object matches the selection criteria.")

    # Deterministic tie-break: nearest to robot base origin in XY, then object_id
    candidates.sort(
        key=lambda o: (
            math.hypot(float(o["robot_base_position"]["x"]), float(o["robot_base_position"]["y"])),
            str(o["object_id"]),
        )
    )
    return candidates[0]
