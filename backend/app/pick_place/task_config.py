"""Configurable parameters for VISION-X automatic pick-and-place (Part 13)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PickPlaceConfig:
    """Safe defaults for simulation-first pick-and-place planning."""

    approach_clearance_m: float = 0.04
    lift_clearance_m: float = 0.05
    retreat_clearance_m: float = 0.04
    gripper_open_rad: float = 0.0
    gripper_close_rad: float = 0.55
    speed_scale: float = 0.5
    simulation_only: bool = True
    max_reach_m: float = 0.34
    min_reach_m: float = 0.06
    workspace_z_min_m: float = 0.05
    workspace_z_max_m: float = 0.35
    max_task_history: int = 50
