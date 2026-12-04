"""Simulation-only 4-actuator joint position controller."""

from __future__ import annotations

import math
from collections.abc import Mapping

import mujoco

from app.simulation.mujoco_loader import LoadedMuJoCoModel
from app.simulation.simulation_errors import InvalidCommandError


class ActuatorController:
    """Validates and applies joint position targets to the 4 MuJoCo actuators."""

    def __init__(self, loaded: LoadedMuJoCoModel) -> None:
        self._loaded = loaded

    def apply_targets(
        self,
        data: mujoco.MjData,
        targets: Mapping[str, float],
    ) -> dict[str, float]:
        """Validate and write joint position targets to `data.ctrl`."""
        if not targets:
            raise InvalidCommandError("Actuator targets mapping cannot be empty.")

        validated: dict[str, float] = {}
        for jname, raw_val in targets.items():
            if jname not in self._loaded.actuator_indices_by_joint:
                raise InvalidCommandError(
                    f"Joint '{jname}' is not an independently actuated joint. "
                    f"Actuated joints: {', '.join(self._loaded.actuator_indices_by_joint.keys())}."
                )
            if isinstance(raw_val, bool) or not isinstance(raw_val, (int, float)):
                raise InvalidCommandError(
                    f"Target for '{jname}' must be a finite number, got {type(raw_val).__name__}."
                )
            val = float(raw_val)
            if not math.isfinite(val):
                raise InvalidCommandError(
                    f"Target for '{jname}' must be finite (not NaN/Inf), got {raw_val!r}."
                )
            if jname in self._loaded.joint_limits:
                lo, hi = self._loaded.joint_limits[jname]
                if val < lo - 1e-6 or val > hi + 1e-6:
                    raise InvalidCommandError(
                        f"Target {val:.4f} for '{jname}' is outside joint limits [{lo:.4f}, {hi:.4f}]."
                    )
                val = max(lo, min(hi, val))
            validated[jname] = val

        for jname, val in validated.items():
            aid = self._loaded.actuator_indices_by_joint[jname]
            data.ctrl[aid] = val

        return validated
