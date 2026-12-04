"""Part 5 trajectory -> bounded Part 10 protocol command scheduler."""

from app.actuators.actuator_types import TrajectoryExecutionSummary
from app.communication import CommandDeliveryState
from app.motion import Trajectory, sample_trajectory


def execute_trajectory_over_protocol(
    trajectory: Trajectory,
    actuator_manager: "ActuatorManager",  # type: ignore[name-defined]
    *,
    dt_s: float = 0.05,
    max_waypoints: int = 64,
) -> TrajectoryExecutionSummary:
    """Sample a Part 5 trajectory and dispatch bounded 4-joint commands via Part 10."""
    joint_order = [a.joint_name for a in actuator_manager.config.actuators]
    duration = trajectory.duration
    steps = max(1, min(max_waypoints, int(round(duration / dt_s)) + 1))
    points = [
        sample_trajectory(trajectory, duration * (i / max(1, steps - 1)) if steps > 1 else duration)
        for i in range(steps)
    ]

    sent = 0
    accepted = 0
    results = []
    for i, pt in enumerate(points):
        targets = [pt.positions[name] for name in joint_order]
        res = actuator_manager.send_command(targets)
        sent += 1
        results.append(res.to_dict())
        if res.delivery_state in (CommandDeliveryState.ACCEPTED, CommandDeliveryState.EXECUTED):
            accepted += 1
        else:
            return TrajectoryExecutionSummary(
                total_waypoints=steps,
                sent_waypoints=sent,
                accepted_waypoints=accepted,
                aborted=True,
                reason=f"Aborted at waypoint {i}: {res.delivery_state.value} ({res.detail})",
                results=results,
            )

    return TrajectoryExecutionSummary(
        total_waypoints=steps,
        sent_waypoints=sent,
        accepted_waypoints=accepted,
        aborted=False,
        reason="Completed all trajectory waypoints.",
        results=results,
    )
