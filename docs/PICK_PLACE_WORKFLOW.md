# VISION-X Pick-and-Place Workflow (Part 13)

1. **Select Object**: Filter Part 8/Part 9 world-transformed objects by `object_id`, `colour`, `shape`, or nearest valid XY distance.
2. **Resolve Destination**: Match explicit coordinates, `destination_id`, or colour/shape sorting rules and validate workspace reach.
3. **Plan 6 Waypoints**: `approach`, `grasp`, `lift`, `dest_approach`, `place`, `retreat`.
4. **Solve & Validate 9 Motion Segments**: Part 4 IK + Part 5 quintic trajectories + Part 12 point-by-point limit validation (`move_to_approach`, `descend_to_object`, `close_gripper`, `lift_object`, `move_to_destination`, `descend_to_destination`, `open_gripper`, `retreat`, `return_home`).
5. **Execute in MuJoCo**: Step the 4 independently actuated joints (`base_joint`, `shoulder_joint`, `elbow_joint`, `gripper_joint`) in Part 6 MuJoCo simulation and verify placement.
