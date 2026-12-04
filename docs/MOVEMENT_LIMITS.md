# VISION-X Movement Limit Validation (Part 12)

`backend/app/actuators/safety/movement_validator.py` enforces layered limits without silent clamping:
1. **Safety State**: Rejects movements when `ESTOPPED` or `FAULTED`.
2. **Software Joint Limits**: Enforces `[min_rad, max_rad]` per actuator.
3. **Pulse-Width Limits**: Verifies mapped pulse falls inside `[min_pulse_us, max_pulse_us]`.
4. **Velocity & Acceleration Limits**: Validates average velocity on single/synchronized moves and checks **every sampled point** of a Part 5 `Trajectory` (`validate_trajectory_against_limits`).
