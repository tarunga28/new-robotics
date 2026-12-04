"""Collision and contact monitoring for MuJoCo simulation."""

from __future__ import annotations

import mujoco

from app.simulation.simulation_types import CollisionEvent

_STATIC_GROUND_PAIRS: frozenset[frozenset[str]] = frozenset(
    {
        frozenset({"ground_plane", "base_geom"}),
        frozenset({"ground_plane", "pick_target_geom"}),
    }
)


def read_collisions(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    *,
    include_expected_ground_contacts: bool = False,
) -> tuple[CollisionEvent, ...]:
    """Read active contacts from MuJoCo `mjData.contact`."""
    events: list[CollisionEvent] = []
    for idx in range(data.ncon):
        contact = data.contact[idx]
        g1 = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(contact.geom1)) or f"geom_{contact.geom1}"
        g2 = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(contact.geom2)) or f"geom_{contact.geom2}"
        if not include_expected_ground_contacts and frozenset({g1, g2}) in _STATIC_GROUND_PAIRS:
            continue
        events.append(CollisionEvent(geom1=g1, geom2=g2, distance=float(contact.dist)))
    return tuple(events)
