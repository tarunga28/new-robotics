# VISION-X Pick-and-Place State Machine (Part 13)

`PickPlaceStateMachine` (`backend/app/pick_place/task_state_machine.py`) enforces 24 deterministic states:
`IDLE` → `INITIALIZING` → (`CAPTURING_IMAGE` → `DETECTING_OBJECTS` →) `SELECTING_OBJECT` → `CALCULATING_POSITION` → `VALIDATING_TARGET` → `PLANNING_GRASP` → `CALCULATING_IK` → `GENERATING_TRAJECTORY` → `VALIDATING_TRAJECTORY` → `MOVING_TO_APPROACH` → `DESCENDING_TO_OBJECT` → `GRIPPER_CLOSING` → `OBJECT_LIFTING` → `MOVING_TO_DESTINATION` → `DESCENDING_TO_DESTINATION` → `GRIPPER_OPENING` → `RETURNING_HOME` → `VERIFYING_RESULT` → `COMPLETED`.

Terminal fault/stop states (`FAILED`, `CANCELLED`, `EMERGENCY_STOPPED`) are reachable from any non-terminal state and cannot transition further.
