"""Central configurable motion-planning parameters for VISION-X.

Note: Default acceleration and jerk limits are configurable software defaults
for planning and testing, not calibrated physical motor specifications.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MotionConfig:
    """Configurable motion-planning defaults."""

    engine_version: str = "0.1.0"
    default_max_velocity: float = 1.5  # rad/s (overridden by URDF limit when present)
    default_max_acceleration: float = 3.0  # rad/s^2
    default_max_jerk: float = 15.0  # rad/s^3
    default_sample_rate_hz: float = 50.0
    supported_interpolation_methods: tuple[str, ...] = ("cubic", "quintic")
    supported_velocity_profiles: tuple[str, ...] = ("trapezoidal", "scurve")


motion_config = MotionConfig()
