"""Cubic and quintic polynomial trajectory generators."""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.motion.motion_errors import InvalidDurationError, InvalidTrajectoryError


def _validate_finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise InvalidTrajectoryError(f"Parameter '{name}' must be a finite number, got {value!r}.")
    return float(value)


def _validate_duration(duration: float) -> float:
    T = _validate_finite("duration", duration)
    if T <= 0.0:
        raise InvalidDurationError(f"Trajectory duration must be > 0, got {T}.")
    return T


@dataclass(frozen=True)
class CubicPolynomial:
    """Third-order polynomial q(t) = a0 + a1*t + a2*t^2 + a3*t^3."""

    a0: float
    a1: float
    a2: float
    a3: float
    duration: float

    @classmethod
    def from_boundary_conditions(
        cls,
        q0: float,
        qf: float,
        duration: float,
        v0: float = 0.0,
        vf: float = 0.0,
    ) -> "CubicPolynomial":
        q0 = _validate_finite("q0", q0)
        qf = _validate_finite("qf", qf)
        v0 = _validate_finite("v0", v0)
        vf = _validate_finite("vf", vf)
        T = _validate_duration(duration)

        dq = qf - q0
        a0 = q0
        a1 = v0
        a2 = (3.0 * dq / (T * T)) - ((2.0 * v0 + vf) / T)
        a3 = (-2.0 * dq / (T * T * T)) + ((v0 + vf) / (T * T))
        return cls(a0=a0, a1=a1, a2=a2, a3=a3, duration=T)

    def evaluate(self, t: float) -> tuple[float, float, float, float]:
        """Return (position, velocity, acceleration, jerk) at time t."""
        t = _validate_finite("t", t)
        pos = self.a0 + self.a1 * t + self.a2 * (t ** 2) + self.a3 * (t ** 3)
        vel = self.a1 + 2.0 * self.a2 * t + 3.0 * self.a3 * (t ** 2)
        acc = 2.0 * self.a2 + 6.0 * self.a3 * t
        jerk = 6.0 * self.a3
        return (pos, vel, acc, jerk)

    @property
    def max_velocity_rest_to_rest(self) -> float:
        """Peak |v(t)| for a rest-to-rest cubic occurs at t = T/2."""
        _, v_mid, _, _ = self.evaluate(0.5 * self.duration)
        return abs(v_mid)

    @property
    def max_acceleration_rest_to_rest(self) -> float:
        """Peak |a(t)| for a cubic occurs at endpoints t = 0 or t = T."""
        _, _, a_start, _ = self.evaluate(0.0)
        _, _, a_end, _ = self.evaluate(self.duration)
        return max(abs(a_start), abs(a_end))


@dataclass(frozen=True)
class QuinticPolynomial:
    """Fifth-order polynomial q(t) = a0 + a1*t + a2*t^2 + a3*t^3 + a4*t^4 + a5*t^5."""

    a0: float
    a1: float
    a2: float
    a3: float
    a4: float
    a5: float
    duration: float

    @classmethod
    def from_boundary_conditions(
        cls,
        q0: float,
        qf: float,
        duration: float,
        v0: float = 0.0,
        vf: float = 0.0,
        acc0: float = 0.0,
        accf: float = 0.0,
    ) -> "QuinticPolynomial":
        q0 = _validate_finite("q0", q0)
        qf = _validate_finite("qf", qf)
        v0 = _validate_finite("v0", v0)
        vf = _validate_finite("vf", vf)
        acc0 = _validate_finite("acc0", acc0)
        accf = _validate_finite("accf", accf)
        T = _validate_duration(duration)

        T2 = T * T
        T3 = T2 * T
        T4 = T3 * T
        T5 = T4 * T

        a0 = q0
        a1 = v0
        a2 = 0.5 * acc0
        a3 = (
            20.0 * (qf - q0) - (8.0 * vf + 12.0 * v0) * T - (3.0 * acc0 - accf) * T2
        ) / (2.0 * T3)
        a4 = (
            30.0 * (q0 - qf) + (14.0 * vf + 16.0 * v0) * T + (3.0 * acc0 - 2.0 * accf) * T2
        ) / (2.0 * T4)
        a5 = (
            12.0 * (qf - q0) - 6.0 * (vf + v0) * T - (acc0 - accf) * T2
        ) / (2.0 * T5)
        return cls(a0=a0, a1=a1, a2=a2, a3=a3, a4=a4, a5=a5, duration=T)

    def evaluate(self, t: float) -> tuple[float, float, float, float]:
        """Return (position, velocity, acceleration, jerk) at time t."""
        t = _validate_finite("t", t)
        t2 = t * t
        t3 = t2 * t
        t4 = t3 * t
        t5 = t4 * t

        pos = self.a0 + self.a1 * t + self.a2 * t2 + self.a3 * t3 + self.a4 * t4 + self.a5 * t5
        vel = self.a1 + 2.0 * self.a2 * t + 3.0 * self.a3 * t2 + 4.0 * self.a4 * t3 + 5.0 * self.a5 * t4
        acc = 2.0 * self.a2 + 6.0 * self.a3 * t + 12.0 * self.a4 * t2 + 20.0 * self.a5 * t3
        jerk = 6.0 * self.a3 + 24.0 * self.a4 * t + 60.0 * self.a5 * t2
        return (pos, vel, acc, jerk)
