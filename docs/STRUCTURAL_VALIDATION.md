# VISION-X Structural Validation

**Status**: `INCOMPLETE` | **Payload Rating**: `TBD`

## Provisional Static Gravity Calculations (0 kg Payload)
Calculated from canonical `robot/urdf/vision_x.urdf` link lengths and provisional unweighed link masses at worst-case horizontal extension ($g = 9.81\text{ m/s}^2$):
- **Elbow Static Gravity Moment (no payload)**: `0.2757 N·m`
- **Shoulder Static Gravity Moment (no payload)**: `0.7907 N·m`

## Missing Inputs Required to Complete Structural Validation
1. Verified servo stall and continuous torque ratings (`M1`–`M4`).
2. Verified target object payload mass (`kg`).
3. Physically weighed 3D-printed link masses (`kg`) to replace provisional URDF masses.
4. Manufacturer datasheet yield/flexural strength for the selected filament and print orientation.
5. Internal metal reinforcement rod/bar specification (if used).
