# VISION-X Phase 2D — M3 physical servo qualification plan

**Status: preparation only; NOT AUTHORIZED / NOT PERFORMED.** No servo has been purchased, connected, energized, or tested. This is a guarded, instrumented bench procedure for a future, separately approved physical sample. It does not authorize robot activation, production printing, or CAD/URDF/firmware changes.

## 1. Scope and decision inputs

Preserve M1 base, M2 shoulder, M3 elbow, M4 gripper as four independent PWM servos; the ESP32 DevKit PWM architecture; Raspberry Pi 5; and the mechanically coupled right gripper finger. The M3 URDF span remains 180.0004°. Payload assumptions remain 50 g normal, 75 g maximum design target, and 100 g stress-test-only. Keep `fabrication_ready: false`.

The following are Phase 1 modeled screening inputs, not verified physical requirements:

| Input | Value | Use in this plan |
|---|---:|---|
| M3 moving output demand at 75 g | 0.583 N·m | Loaded-motion screening point |
| M3 static hold estimate at 75 g | 0.566 N·m | Bidirectional holding screening point |
| Illustrative 2× peak screen | 1.165 N·m | Not a continuous rating or certified safety factor; do not apply until event duration, duty, fixture, and manufacturer limits are approved |
| Required joint span | 180.0004° | Existing URDF requirement; do not change |
| Proposed measured usable-travel minimum | 190.0004° | Provisional test criterion: required span plus 5° margin at both ends; pending engineering approval |
| Firmware PWM command rate | 50 Hz | Existing software default, not yet hardware-verified |
| Firmware calibration pulse bounds | 400–2600 μs | Software validation bounds, not servo-safe endpoints |
| DSS-M15S published pulse range | 500–2500 μs | Candidate manufacturer range; confirm exact hardware revision before use |

**No stall-torque-only pass is allowed.** Catalogued stall torque and nominal travel are not evidence of loaded operating performance, sustained holding capability, safe duty, or mechanically usable travel.

## 2. Preconditions and stop gates

Do not start energized tests until all applicable gates are documented and approved:

1. Record the exact servo model, SKU, revision, serial/lot marking, and manufacturer documentation for that revision.
2. Obtain written operating-voltage, PWM-input threshold, pulse/frequency, stall-duration, thermal, duty-cycle, and output-loading limits. If any limit needed to conduct the next test safely is unknown, stop and retain **BLOCKED**.
3. An engineering reviewer approves the test-specific load, hold duration, duty profile, voltage, ambient range, endpoint criterion, angular tolerance, and abort limits. Do not invent these values during a test.
4. Use a rigid, guarded fixture that restrains the servo body and captures a failed horn/coupler or released load. Keep people outside the load path. Operate the fixture remotely where practical.
5. Provide an isolated, regulated servo supply with adjustable current limit, correctly selected fuse, terminal voltage/current measurement, and an independent, readily reachable latching DC power disconnect. Verify the disconnect removes motor power. Do not power the servo from the Pi, USB, ESP32, or GPIO.
6. Keep the ESP32 disconnected until the manufacturer's 3.3 V PWM-input compatibility is confirmed or a separately approved isolated signal-level test passes. Use a calibrated pulse generator for initial tests. Do not treat the analog feedback output's stated 0–3.3 V as PWM-input evidence.
7. Calibrations for all instruments are current and traceable. Record serials, ranges, resolution, calibration due dates, and uncertainty.
8. No robot assembly or production-printed part is required for this fixture work. Any interface surrogate must be a non-production test fixture and must not alter project CAD.

## 3. Required equipment

| Equipment | Minimum capability / use |
|---|---|
| Calibrated balance | Resolution and capacity appropriate to the servo and small accessories; record calibration and uncertainty |
| Calipers and micrometer; height gauge or CMM preferred | Measure body, flange, holes, shaft center/height, protrusion, horn and coupling; calibrated, with stated uncertainty |
| Optical comparator or suitable spline metrology | Verify 25T spline geometry/profile and horn engagement; do not identify fit by tooth count alone |
| Calibrated rotary encoder or angular reference | Measure output angle, travel, backlash, hysteresis and repeatability; adequate resolution for approved angular tolerance |
| Calibrated PWM generator / logic source and oscilloscope or logic analyzer | Set and verify frequency, pulse width, high/low levels, edges and signal integrity without ESP32 initially |
| Isolated regulated DC supply with adjustable current limit, fuse and latching disconnect | Supply within manufacturer-confirmed limits; current limit/fuse selected by the approved test engineer, not guessed from stall current |
| Four-wire voltage measurement and calibrated current shunt/probe with logger | Measure voltage at servo terminals and transient/steady current without relying on supply display alone |
| Calibrated load cell or torque transducer and rigid lever arm/fixture | Measure torque in both directions; verify lever-arm perpendicular distance and uncertainty |
| Temperature sensors / calibrated logger | Record ambient and servo case temperatures at fixed documented locations; manufacturer limits and sensor uncertainty required |
| Guard, containment, remote trigger and emergency power isolation | Restrain mechanical energy and allow an immediate independent power disconnect |

## 4. Measurement and uncertainty rules

- Record raw readings, units, instrument identity/calibration status, ambient conditions, sample identity, operator, date/time, and test configuration. Never replace a raw reading with a rounded value.
- State each measurement's expanded uncertainty and coverage factor (normally `k=2` when supported by the calibration method); include fixture, alignment, resolution, repeatability, and calibration contributions.
- For a minimum acceptance limit, use a conservative bound: measured result minus expanded uncertainty must meet or exceed the limit. For a maximum limit, measured result plus expanded uncertainty must not exceed it.
- If uncertainty is missing, unquantified, or overlaps a criterion, result is **BLOCKED**, not PASS.
- Record manufacturer-published values separately from project measurements. Do not fill the qualification record with catalogue values as if measured.
- Use the same signed datum, load direction, pulse source, supply condition, sensor locations, and timing definitions for repeated runs.

## 5. Test sequence

Proceed in order. A failure or unresolved safety limit blocks later energized tests.

### A. Identify and measure unpowered sample

1. Photograph labels and record model, SKU, hardware revision, serial/lot, accessories, and document revision. Quarantine any identity mismatch.
2. With the servo unpowered and unloaded, weigh the bare servo, each included horn, intended metal horn, cable, coupler, mounting hardware, and fixture adapter separately. Record bare and installed assembly totals; do not use shipping/package mass.
3. Measure body maximum envelope on named X/Y/Z axes; flange dimensions and datum faces; all hole center coordinates, diameters and threads; shaft center X/Y, height from mounting face, axial protrusion, shoulder features; cable exit direction and bend/strain-relief envelope.
4. Measure the horn's spline profile, engagement depth, bolt pattern, thickness, offset and mass. Inspect the proposed coupling to the existing bearing-supported 8 mm shaft. Check concentricity/runout and fastener retention. The bearing—not servo spline—must carry radial/axial linkage loads unless the manufacturer explicitly rates those loads.
5. Compare measured dimensions to the existing provisional interface: nominal servo envelope 40.5 × 20.5 × 38.0 mm, current pocket cut 40.75 × 20.75 × 38.25 mm, 49.5 × 10.0 mm hole centers, nominal 12 mm horn bolt PCD, 30 mm horn cavity, nominal 18.7 mm output reach, and 8 mm bearing-supported shaft. Record interference/clearance with uncertainty. Do not edit CAD to force a fit.

### B. Signal and travel calibration

1. Clamp the servo body in the guarded, unpowered-load fixture. Confirm supply polarity, fuse, current limit, disconnect, instrument channels, and verified terminal voltage before enabling the supply.
2. Initially drive only from the calibrated PWM generator at the manufacturer-confirmed frequency and pulse limits. Start at the confirmed center pulse and approach either direction in small approved increments. Never jump directly to an endpoint or exceed the manufacturer's pulse limits.
3. Measure pulse width/frequency/high level at the servo connector and output angle with an external encoder. Record each step in both directions over the engineering-approved repeat count. Watch current, sound, vibration, movement and temperature continuously.
4. Determine pulse-to-angle map, usable travel, endpoint repeatability, deadband, hysteresis and backlash. Mark mechanical stops only by non-impacting observation; do not drive into a stop to find it.
5. **Endpoint criterion (proposed; approval required):** usable measured travel must be at least 190.0004° to provide 5° margin on each side of the unchanged 180.0004° joint interval. Verify the full commanded interval remains away from physical stops by at least 5° per side after subtracting measurement uncertainty and calibration/repeatability error. If the criterion is not approved, do not claim a travel PASS.
6. Verify cable and connector clearance throughout the complete intended sweep without tension, pinching, or contact. Power down before repositioning or adjusting the fixture.

### C. Torque, loaded speed and electrical tests

1. Only after written limits and the test-specific duty are approved, fit the approved horn/coupler and calibrated torque fixture. Use a load cell at a measured perpendicular lever arm or a calibrated torque transducer. Guard all rotating and reaction members.
2. Begin at a low, reviewed load and increase in controlled increments while the output remains free to move. Test both directions. Do not use a locked shaft as a torque measurement method and do not hold stall.
3. At the 75 g modeled screening points, measure bidirectional static hold at 0.566 N·m and moving performance at 0.583 N·m. Log angle, commanded/measured speed, torque, terminal voltage/current and temperatures synchronously. The 60°/s firmware default is a target to evaluate under load, not a published motor guarantee.
4. The 1.165 N·m value is only an illustrative 2× peak screen. Do not test this point unless the engineering reviewer has defined the expected transient duration, repetition/duty, fixture capacity, current/thermal limits, and manufacturer-permitted operating envelope in writing. It is not a continuous-hold test or a certified safety factor.
5. For static hold, duration and allowable angular drift must be set before the run from the intended task and manufacturer thermal/duty data. If unavailable, do not conduct a sustained hold and keep the result **BLOCKED**.
6. Measure current and voltage directly at the servo terminals during startup, no-load motion, each approved load point, hold, and recovery. Capture transients with adequate bandwidth. Do not size the shared supply or protection from stall current alone.
7. Run the intended task profile only after manufacturer thermal limits and the duty/rest cycle are confirmed. Record ambient, case temperature at marked points, current, voltage, motion, and elapsed time until the preapproved stopping condition or thermal stabilization criterion. No arbitrary temperature or stall-duration limit may be substituted for a manufacturer limit.

### D. Backlash, repeatability and full-range interface check

1. At approved low load and at approved representative load, approach the same target from both directions. Measure reversal deadband/backlash and output repeatability over the preapproved cycles.
2. Sweep slowly through the entire required 180.0004° joint interval with the unchanged mechanical interface or a metrology fixture representing its established datums. Check body/flange/screw fit, bearing/shaft alignment, coupling engagement, horn/cavity clearance, fastener retention, cable bend/clearance and all observed interference.
3. Do not use collision-free CAD proxies as proof of physical fit. Record all clearances and any contact with location, angle, load and measurement uncertainty. Any binding, stop contact, cable tension, coupling slip, or unsupported output load is FAIL or BLOCKED.
4. Power down using the independent disconnect, confirm motor power is absent, then inspect for gear damage, loosening, wear, cracks, discoloration, abnormal noise or permanent position shift.

## 6. Acceptance criteria and outcome

All criteria are conjunctive; one unresolved critical requirement keeps the overall decision **BLOCKED**.

| Gate | PASS requirement | Current disposition |
|---|---|---|
| Identity and documentation | Exact sample/revision identified; required manufacturer limits and test conditions documented | BLOCKED until sample and written data exist |
| Geometry and assembly mass | Measured body, holes, shaft datum, horn/coupler and complete M3 assembly fit existing interface with positive tolerance-aware clearances; mass/COM available for M2 update | BLOCKED |
| Signal compatibility | Manufacturer guarantee or separately approved test confirms 3.3 V PWM input-high compatibility, correct pulse/frequency behavior and safe signal-loss behavior | BLOCKED; analog 0–3.3 V feedback does not satisfy this gate |
| Usable travel | At least 190.0004° measured usable output travel and at least 5° endpoint margin each side of the 180.0004° joint interval after uncertainty/repeatability allowance; criterion remains proposed pending approval | BLOCKED |
| Static hold | Lower uncertainty bound meets 0.566 N·m in both directions for the preapproved task hold duration, with preapproved allowable drift and no thermal/duty violation | BLOCKED; hold duration/drift criterion and manufacturer data not yet established |
| Moving performance | Lower uncertainty bound demonstrates 0.583 N·m while meeting the approved loaded-speed requirement (initial target 60°/s) in both directions, without exceeding voltage/current/thermal/duty limits | BLOCKED |
| Peak screen | If required by the approved task, safely meets 1.165 N·m for the specifically defined transient only; never inferred from stall torque | Not yet authorized; duration/duty and engineering approval required |
| Thermal/electrical duty | Approved representative task cycle remains within manufacturer-confirmed temperature, current, voltage, and duty limits with uncertainty margin | BLOCKED |
| Repeatability and mechanical integrity | Backlash, endpoint repeatability, shaft alignment, fasteners, cable and full-range clearances meet numerical limits approved before test; no slip, binding, stop impact or damage | BLOCKED; numerical tolerances require engineering approval |

**Overall decision:** `BLOCKED` until required manufacturer confirmations and measured acceptance gates are complete and independently reviewed. A missing value is not a pass. A measured incompatibility is `FAIL`. Do not populate `m3_qualification_record.yaml` with unmeasured or inferred values.

## 7. Recording templates

Use the companion [qualification record](m3_qualification_record.yaml). Preserve original raw data and link it from the record; do not replace nulls with estimates.

### Sample, instrument and environmental log

| Date/time | Operator | Servo ID/revision/lot | Instrument ID / calibration due | Ambient °C / RH | Fixture/configuration | Notes |
|---|---|---|---|---|---|---|
| — | — | — | — | — | — | Not performed |

### Dimensional and mass log

| Item / datum | Axis or feature | Measured value | Unit | Expanded uncertainty (k=) | Instrument ID | Pass/fail/block / notes |
|---|---|---:|---|---|---|---|
| Bare servo mass | — | — | g | — | — | — |
| Horn / coupler / cable / hardware mass | component-specific | — | g | — | — | — |
| Body / flange / holes / shaft datums | drawing datum reference | — | mm | — | — | — |
| Spline / horn engagement / runout | specify feature | — | mm or deg | — | — | — |

### Energized test log (future approved test only)

| Run / direction | PWM μs / Hz / high V | Supply V at terminals | Current A (peak / RMS / steady) | Torque N·m | Angle deg / speed deg·s⁻¹ | Case °C / ambient °C | Duration / duty | Uncertainty / outcome |
|---|---:|---:|---:|---:|---:|---:|---|---|
| Not performed | — | — | — | — | — | — | — | — |

### Travel, endpoint, hold and repeatability log

| Trial | Pulse μs | Direction / approach | Output angle deg | Endpoint margin deg | Backlash / repeatability deg | Expanded uncertainty | Stop/contact/cable observations |
|---|---:|---|---:|---:|---:|---|---|
| Not performed | — | — | — | — | — | — | — |

## 8. Related project references

- [M3 purchase-readiness report](m3_purchase_readiness.md)
- [M3 manufacturer inquiry](m3_manufacturer_inquiry.md)
- [M3 alternative screen](m3_servo_alternatives.md)
- [Four-servo qualification baseline](servo_qualification.md)
- [Phase 1 actuator sizing assumptions](actuator_power_sizing.md)
- Existing interface source: `robot/cad/config/print_dimensions.scad` and `robot/cad/arm/elbow_housing.scad`
- Existing motion range: `robot/urdf/vision_x.urdf`; PWM limits: `firmware/esp32/include/vision_x_config.h`
