"""Configurable destination registry with colour/shape sorting and workspace validation."""

import math

from app.pick_place.task_config import PickPlaceConfig
from app.pick_place.task_errors import DestinationError
from app.pick_place.task_types import DestinationSpec


class DestinationManager:
    """Manages validated robot-base placement destinations."""

    def __init__(self, destinations: list[DestinationSpec] | None = None) -> None:
        self._destinations: dict[str, DestinationSpec] = {}
        for d in destinations or []:
            self.register(d)

    def register(self, dest: DestinationSpec) -> None:
        self._destinations[dest.destination_id] = dest

    def resolve(
        self,
        *,
        destination_id: str | None = None,
        position_m: tuple[float, float, float] | None = None,
        colour: str | None = None,
        shape: str | None = None,
        config: PickPlaceConfig = PickPlaceConfig(),
    ) -> DestinationSpec:
        if position_m is not None:
            spec = DestinationSpec(
                destination_id=destination_id or "custom_destination",
                position_m=position_m,
            )
        elif destination_id is not None:
            if destination_id not in self._destinations:
                raise DestinationError(f"Unknown destination_id: '{destination_id}'.")
            spec = self._destinations[destination_id]
        else:
            spec = self._match_by_rule(colour=colour, shape=shape)

        self.validate_destination(spec, config)
        return spec

    def _match_by_rule(self, *, colour: str | None, shape: str | None) -> DestinationSpec:
        for d in self._destinations.values():
            if colour and d.colour_filter and d.colour_filter.lower() == colour.lower():
                return d
            if shape and d.shape_filter and d.shape_filter.lower() == shape.lower():
                return d
        if self._destinations:
            return next(iter(self._destinations.values()))
        raise DestinationError("No destination specified and no default destinations configured.")

    @staticmethod
    def validate_destination(dest: DestinationSpec, config: PickPlaceConfig) -> None:
        x, y, z = dest.position_m
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
            raise DestinationError(f"Destination {dest.destination_id} has non-finite coordinates.")
        r = math.hypot(x, y)
        if r < config.min_reach_m or r > config.max_reach_m:
            raise DestinationError(
                f"Destination {dest.destination_id} radial distance {r:.3f} m outside "
                f"[{config.min_reach_m}, {config.max_reach_m}] m."
            )
        if z < config.workspace_z_min_m or z > config.workspace_z_max_m:
            raise DestinationError(
                f"Destination {dest.destination_id} Z={z:.3f} m outside "
                f"[{config.workspace_z_min_m}, {config.workspace_z_max_m}] m."
            )
