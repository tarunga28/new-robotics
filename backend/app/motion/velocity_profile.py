"""Trapezoidal (with triangular fallback) and jerk-limited S-curve velocity profiles."""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.motion.motion_errors import ConstraintViolationError, InvalidDurationError
from app.motion.polynomial import QuinticPolynomial


@dataclass(frozen=True)
class TrapezoidalProfile:
    """Symmetric trapezoidal / triangular velocity profile from q0 to qf."""

    q0: float
    qf: float
    duration: float
    accel_time: float
    cruise_time: float
    peak_velocity: float
    acceleration: float

    @property
    def is_triangular(self) -> bool:
        return self.cruise_time <= 1e-12

    @classmethod
    def minimum_duration(cls, distance: float, max_vel: float, max_acc: float) -> float:
        d = abs(distance)
        if d <= 1e-12:
            return 0.0
        if max_vel <= 0.0 or max_acc <= 0.0:
            raise ConstraintViolationError("max_vel and max_acc must be positive.")
        d_crit = (max_vel * max_vel) / max_acc
        if d >= d_crit:
            return (d / max_vel) + (max_vel / max_acc)
        return 2.0 * math.sqrt(d / max_acc)

    @classmethod
    def plan(
        cls,
        q0: float,
        qf: float,
        max_vel: float,
        max_acc: float,
        duration: float | None = None,
    ) -> "TrapezoidalProfile":
        if max_vel <= 0.0 or max_acc <= 0.0:
            raise ConstraintViolationError("Velocity and acceleration limits must be positive.")

        dq = qf - q0
        d = abs(dq)
        sign = 1.0 if dq >= 0.0 else -1.0

        if d <= 1e-12:
            T = duration if duration is not None else 0.1
            if T <= 0.0:
                raise InvalidDurationError(f"Duration must be > 0, got {T}.")
            return cls(
                q0=q0,
                qf=qf,
                duration=T,
                accel_time=0.0,
                cruise_time=T,
                peak_velocity=0.0,
                acceleration=0.0,
            )

        t_min = cls.minimum_duration(d, max_vel, max_acc)
        T = t_min if duration is None else duration
        if T <= 0.0:
            raise InvalidDurationError(f"Duration must be > 0, got {T}.")
        if T < t_min - 1e-9:
            raise ConstraintViolationError(
                f"Requested duration {T:.4f}s is shorter than minimum feasible duration {t_min:.4f}s."
            )

        # Solve symmetric trapezoid with acceleration a <= max_acc and cruise velocity v <= max_vel:
        # Using a = max_acc when possible: d = a * ta * (T - ta) => ta^2 - T*ta + d/a = 0
        disc = T * T - 4.0 * d / max_acc
        if disc < 0.0:
            disc = 0.0
        ta = 0.5 * (T - math.sqrt(disc))
        v_peak = max_acc * ta

        if v_peak > max_vel + 1e-9:
            # Clamp cruise velocity to max_vel and reduce acceleration to fit T
            v_peak = max_vel
            ta = T - (d / v_peak)
            a_used = v_peak / ta
        else:
            a_used = max_acc

        tc = max(0.0, T - 2.0 * ta)
        return cls(
            q0=q0,
            qf=qf,
            duration=T,
            accel_time=ta,
            cruise_time=tc,
            peak_velocity=sign * v_peak,
            acceleration=sign * a_used,
        )

    def evaluate(self, t: float) -> tuple[float, float, float, float]:
        """Return (position, velocity, acceleration, jerk) at time t in [0, duration]."""
        t_clamped = max(0.0, min(self.duration, float(t)))
        ta = self.accel_time
        tc = self.cruise_time
        a = self.acceleration
        v = self.peak_velocity

        if ta <= 1e-12:
            return (self.q0, 0.0, 0.0, 0.0)

        if t_clamped <= ta:
            pos = self.q0 + 0.5 * a * t_clamped * t_clamped
            vel = a * t_clamped
            acc = a
        elif t_clamped <= ta + tc:
            dt = t_clamped - ta
            pos = self.q0 + 0.5 * a * ta * ta + v * dt
            vel = v
            acc = 0.0
        else:
            dt = self.duration - t_clamped
            pos = self.qf - 0.5 * a * dt * dt
            vel = a * dt
            acc = -a

        return (pos, vel, acc, 0.0)


@dataclass(frozen=True)
class SCurveProfile:
    """Jerk-limited rest-to-rest S-curve profile backed by a C^2 quintic polynomial.

    For rest-to-rest quintic motion over duration T:
      max |v| = 15 * |dq| / (8 * T)
      max |a| = 10 * sqrt(3) * |dq| / (3 * T^2)  (~5.7735 * |dq| / T^2)
      max |j| = 60 * |dq| / T^3
    Choosing T >= max(T_v, T_a, T_j) guarantees all three limits are strictly satisfied.
    """

    poly: QuinticPolynomial

    @classmethod
    def minimum_duration(
        cls, distance: float, max_vel: float, max_acc: float, max_jerk: float
    ) -> float:
        d = abs(distance)
        if d <= 1e-12:
            return 0.0
        if max_vel <= 0.0 or max_acc <= 0.0 or max_jerk <= 0.0:
            raise ConstraintViolationError("Velocity, acceleration, and jerk limits must be positive.")
        t_v = (15.0 * d) / (8.0 * max_vel)
        t_a = math.sqrt((10.0 * math.sqrt(3.0) * d) / (3.0 * max_acc))
        t_j = ((60.0 * d) / max_jerk) ** (1.0 / 3.0)
        return max(t_v, t_a, t_j)

    @classmethod
    def plan(
        cls,
        q0: float,
        qf: float,
        max_vel: float,
        max_acc: float,
        max_jerk: float,
        duration: float | None = None,
    ) -> "SCurveProfile":
        d = abs(qf - q0)
        t_min = cls.minimum_duration(d, max_vel, max_acc, max_jerk)
        T = max(t_min, 0.1) if duration is None else duration
        if T <= 0.0:
            raise InvalidDurationError(f"Duration must be > 0, got {T}.")
        if d > 1e-12 and T < t_min - 1e-9:
            raise ConstraintViolationError(
                f"Requested duration {T:.4f}s violates jerk-limited minimum {t_min:.4f}s."
            )
        poly = QuinticPolynomial.from_boundary_conditions(
            q0=q0, qf=qf, duration=T, v0=0.0, vf=0.0, acc0=0.0, accf=0.0
        )
        return cls(poly=poly)

    @property
    def duration(self) -> float:
        return self.poly.duration

    def evaluate(self, t: float) -> tuple[float, float, float, float]:
        t_clamped = max(0.0, min(self.poly.duration, float(t)))
        return self.poly.evaluate(t_clamped)
