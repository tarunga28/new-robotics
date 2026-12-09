# VISION-X Phase 2C — M3 servo purchase readiness

**Decision: BLOCKED — do not purchase an M3 servo.** The DFRobot DSS-M15S is a genuine RC-PWM, 270-degree candidate with manufacturer-published 6 V and 7 V stall points and no-load speeds. Its manufacturer material does not establish servo mass, load-bearing torque/speed, thermal duty, input logic threshold, a compatible horn, or a confirmed drop-in interface. Its drawing appears to show a body dimension exceeding the current CAD cut, but its axis/datum interpretation needs manufacturer confirmation. Other documented >180-degree PWM candidates either lack the necessary torque evidence or do not fit the M3 envelope. Catalogue stall torque and travel do not qualify a motor for this joint.

No CAD, URDF, firmware, actuator count, or fabrication status change is proposed. Keep M1 base / M2 shoulder / M3 elbow / M4 gripper, exactly four independent motors, the mechanically coupled right gripper finger at -1.0, Pi 5 / USB-serial ESP32, and `fabrication_ready: false`. No servo was purchased, energized, or physically tested.

## 1. Requirements and existing interface

| Requirement | Value | Evidence class |
|---|---:|---|
| M3 joint span | 180.0004 degrees, from -1.5708 to +1.5708 rad | Existing URDF; do not modify |
| Normal payload | 50 g | Design requirement, not a measured capacity |
| Maximum design payload | 75 g | Design requirement, not a measured capacity |
| Stress-test case | 100 g | Calculation only; not approved operating payload |
| M3 estimated demand at 75 g | 0.583 N·m moving; 0.566 N·m static hold | Phase 1 point-mass/friction model; not measured |
| M3 illustrative reserve screen | 1.165 N·m (2 × 0.583 N·m) | Screening value only; not a continuous rating or certified safety factor |
| Firmware motion defaults | 60 degrees/s; 120 degrees/s²; 50 Hz PWM | Software limits, not demonstrated loaded performance |
| ESP32 accepted pulse bounds | 400–2600 μs; calibration defaults false | Firmware input validation, not motor endpoint calibration |
| CAD nominal servo body | 40.5 × 20.5 × 38.0 mm | Provisional interface in `robot/cad/config/print_dimensions.scad` |
| CAD body cut | 40.75 × 20.75 × 38.25 mm | Nominal dimensions plus 0.25 mm total cut allowance in `elbow_housing.scad` |
| CAD mounting pattern | Four holes; 49.5 × 10.0 mm centers; 3.5 mm cut diameter | Provisional CAD values; actual servo pattern is not verified |
| M3 shaft/bearing arrangement | 20.25 mm provisional servo shaft-center datum; 22 mm OD × 8 mm ID × 7 mm bearing; 8.2 mm shaft bore | Geometry is a placeholder; shaft, retention and measured datums remain unknown |
| Horn/coupling space | 30 mm cavity; nominal 12 mm horn bolt PCD; nominal 18.7 mm output reach | Provisional; no horn or coupling verified |

The CAD servo opening is represented in SCAD coordinates as a cut of 38.25 × 20.75 × 40.75 mm. The dimension names use a body L/W/H convention; exact candidate orientation must be mapped to the CAD axes and mounting-hole datums. Existing part-proxy collision validation does not include a physical servo, cable, horn, or an assembled output shaft.

## 2. DSS-M15S: what the manufacturer does and does not establish

The official [DFRobot DSS-M15S (SER0044) technical page](https://wiki.dfrobot.com/ser0044) and its linked [dimension drawing](https://dfimg.dfrobot.com/wiki/17618/SER0044_dss-m15s-270-metal-servo-module_dimension_V1.0.pdf) were reviewed. The manufacturer [Arduino control/feedback example](https://wiki.dfrobot.com/ser0044/docs/18058) and [feedback reference](https://wiki.dfrobot.com/ser0044/docs/18057) were also reviewed.

| Property | Official manufacturer evidence | Purchase-readiness consequence |
|---|---|---|
| Exact model | DSS-M15S, SKU SER0044 | Model identity established |
| Supply | Operating voltage 4.8–7.2 V; performance tables at 6 V and 7 V | A future test can use the published points; final servo-rail design is not established by this alone |
| Torque | 6 V: “locking torque” 11.5 kg·cm = **1.128 N·m**; 7 V: 12 kg·cm = **1.177 N·m** | Locked-shaft stall values only. Continuous and holding torque: **UNKNOWN**; do not compare these as proof of sustained 0.566 N·m hold or 0.583 N·m motion |
| Speed | 0.18 s/60° no-load at 6 V; 0.16 s/60° no-load at 7 V | Loaded speed, and speed at 0.583 N·m: **UNKNOWN** |
| Current | 6 V: 80 mA “resting” and 1.4 A stall; 7 V: 100 mA “resting” and 1.76 A stall | Loaded/holding/starting current and duty profile: **UNKNOWN**. “Resting” is not a loaded operating-current rating |
| Position travel | Operating angle 270° | Manufacturer does not publish per-unit endpoint repeatability, loaded usable travel, or physical stop margin |
| PWM | RC PWM; 50–330 Hz; 500–2500 μs; center/median signal 1500 μs | The specified 50 Hz and pulse interval fall within existing firmware bounds. Exact pulse-to-angle calibration remains unverified |
| Feedback/logic | Page lists “Feedback signal 0–3.3 V” | This describes the analog feedback output. It does **not** state that the PWM input recognizes a 3.3 V high level. ESP32 signal-level compatibility: **UNKNOWN** |
| Feedback calibration | Manufacturer example recommends three-point calibration and says servo-to-servo error exists; example uses 500, 1500 and 2500 μs reference pulses | Supports individual calibration, not proof of the VISION-X joint-angle mapping or endpoint safety |
| Temperature/duty | No operating-temperature range, continuous-duty rating, stall-duration limit or loaded thermal curve found in the cited technical page | **UNKNOWN**; required for a sustained holding decision |
| Mass | No bare-servo or horn mass stated in the cited technical page or dimension drawing | **UNKNOWN**. Do not use package/shipping mass as motor mass |
| Dimensions | Manufacturer technical-page size field is concatenated as `54.52047.5mm`, without separators or axis names. The drawing labels a 53.6 mm flange extent, 49.5 × 10 mm hole-center spacing, 19.6 mm body width, body-related 39.6 and 39.9 mm dimensions, a 44.9 mm overall dimension, and a Ø4.1 mm hole callout | These are drawing-transcribed catalogue dimensions, not physical measurements. The page/drawing does not unambiguously identify every axis/datum; request manufacturer confirmation before a fit claim |
| Mount holes | Drawing labels 49.5 × 10 mm spacing and Ø4.1 mm hole callout | Pitch matches the nominal CAD pattern. CAD has a nominal 3.2 mm fastener passage plus its tolerance; the 0.6 mm diameter difference does not by itself establish interference. Exact flange face, hole datum, screw size and hardware stack are **UNKNOWN** |
| Output | “Gear bracket spline 25T/5.80” | Tooth count/nominal spline dimension stated; exact compatible metal-horn part number, horn dimensions, screw, and permitted output radial/axial load: **UNKNOWN** |
| Cable | 320 mm data-line length; 28 PVC wire gauge stated | CAD exit direction and installed routing clearance: **UNKNOWN** |

### Apparent body-envelope comparison

The dimension drawing appears to show a body approximately 39.6 × 19.6 × 39.9 mm, with a larger 44.9 mm overall dimension and a 53.6 mm flange extent. Against the 40.75 × 20.75 × 38.25 mm CAD body cut, the apparent first two case dimensions are under their corresponding allowances, while the 39.9 mm body dimension is **1.65 mm larger** than the 38.25 mm cut. This axis interpretation follows the drawing views and must be confirmed by DFRobot; the technical page's malformed `54.52047.5mm` field prevents treating it as an unambiguous fit specification. The 49.5 × 10 mm pitch is promising, but screw size and the installed hardware stack remain unknown. The Ø4.1 mm drawing callout and nominal 3.2 mm CAD passage describe separate openings; their diameter difference alone does not establish interference.

Consequently, DSS-M15S is **not a verified drop-in** and the drawing signals a likely body-height mismatch. The mounting-hole pitch is promising, but the drawing does not establish the screw/hardware stack. Do not enlarge or reshape CAD to make it fit. The drawing also does not establish the output-axis location/height in the CAD datum frame, a horn with the required 12 mm PCD, the 8 mm bearing-shaft coupling, or collision-free travel.

## 3. Alternatives and comparison

Only one plausible near-envelope lead was established: DSS-M15S. MD141SH and MD845WP are included as out-of-envelope Hitec comparisons, not as qualified or like-for-like alternatives. No other compact PWM model with complete manufacturer evidence for both usable travel and the existing torque/package requirements was established. Listed no-load speed is not loaded speed. `UNKNOWN` means no value was established in the official manufacturer material reviewed.

| Model | Published travel and PWM | Catalogue performance | Package / mass / output | M3 disposition |
|---|---|---|---|---|
| **DFRobot DSS-M15S (SER0044)** | 270°; RC PWM 50–330 Hz, 500–2500 μs; 4.8–7.2 V | At 6 V: 1.128 N·m stall, 0.18 s/60° no-load, 1.4 A stall. At 7 V: 1.177 N·m stall, 0.16 s/60° no-load, 1.76 A stall. Continuous/holding torque, loaded speed/current and thermal duty **UNKNOWN** | Drawing appears approx. 39.6 × 19.6 × 39.9 mm body; 53.6 mm flange extent; Ø4.1 mm mounting holes; mass **UNKNOWN**; 25T/5.80 spline; exact horn **UNKNOWN** | **BLOCKED**: travel is catalogue-level; stall is not a torque qualification; apparent body-height mismatch with current CAD; screw/hardware stack, shaft/horn, mass, duty and signal threshold unresolved |
| **Hitec MD141SH** | Up to 320° programmable; PWM/TTL half-duplex; 900–2100 μs; 3.5–8.4 V | At 6 V: 0.559 N·m stall, 0.108 N·m peak-efficiency point, 0.13 s/60° no-load, 2.0 A stall. At 7.4 V: 0.686 N·m stall, 0.137 N·m peak-efficiency point, 0.10 s/60° no-load, 2.5 A stall. Operating temperature −20 to +60 °C; continuous/holding, loaded speed and duty **UNKNOWN** | 30 × 10 × 29.5 mm, 26.7 g excluding horn; 25T Ø5 mm spline. Manufacturer drawing has a micro mounting-tab arrangement, not the current four-hole pattern; exact compatible horn **UNKNOWN** | **FAIL as direct fit / BLOCKED on performance**: body envelope is smaller, but mounting pattern is incompatible as a drop-in; even 6 V stall is slightly below modeled static hold, and no sustained/loaded evidence qualifies it |
| **Hitec MD845WP** | Up to 320° programmable; PWM/TTL half-duplex; 900–2100 μs; 3.5–8.4 V | At 6 V: 3.972 N·m stall, 0.794 N·m peak-efficiency point, 0.21 s/60° no-load, 7 A stall. Operating temperature −20 to +60 °C; continuous/holding, loaded speed and duty **UNKNOWN** | 66 × 32 × 62.1 mm; 228.9 g excluding horn; 15T Ø8 mm spline; exact horn/fit **UNKNOWN** | **FAIL existing package**: exceeds the nominal 40.5 × 20.5 × 38 mm body by a large amount; mass creates a material M2 torque increase |

Other manufacturer-documented Hitec servos previously screened—DB950SW, HS-7955TG and HS-5645MG—have maximum programmable travel of 175°. They fail the unchanged 180.0004° M3 range before endpoint margin and are not alternatives for direct drive.

**Best engineering candidate:** none. DSS-M15S is the strongest *follow-up documentation lead* because its manufacturer states RC PWM and 270° travel and publishes a dimensioned drawing. That is not a recommendation to purchase; the missing continuous/loaded performance and likely CAD-interface conflicts prevent qualification.

## 4. Travel and endpoint-margin calculation

The DSS-M15S manufacturer states 270° operating angle and 500–2500 μs pulse range. If—and only if—the full travel maps linearly across that interval:

```text
span = 270 degrees / 2000 μs = 0.135 degrees/μs
180.0004-degree command width = 2000 × 180.0004 / 270
                              = 1333.336 μs
remaining nominal travel = (270 - 180.0004) / 2
                         = 44.9998 degrees per side
```

The manufacturer does not certify that linear map, output stop positions, tolerance, repeatability under load or remaining safe mechanical margin. Its calibration instructions explicitly note unit-to-unit error and recommend individual calibration. The calculation is **not actual endpoint qualification**. The allowed pulse interval in existing firmware (400–2600 μs) contains the manufacturer range, but the firmware profile remains uncalibrated by default; this does not establish safe endpoints.

Before any purchase decision, set a documented minimum mechanical-stop margin. A **provisional test criterion** is at least 5° between each calibrated command endpoint and the nearest physical stop, subject to engineering approval and a tolerance/uncertainty analysis. That would require at least 190.0004° of measured usable travel. Do not map the URDF limits to the manufacturer's full-range endpoints without measured margin.

## 5. Torque, speed, current and M2 mass impact

Torque conversion: `1 kgf·cm = 0.0980665 N·m`.

- DSS-M15S 6 V stall conversion: `11.5 × 0.0980665 = 1.1278 N·m`.
- DSS-M15S 7 V stall conversion: `12 × 0.0980665 = 1.1768 N·m`.
- The 6 V stall point is greater than 0.566 N·m by arithmetic, but stall is a locked-shaft rating and says nothing about sustained hold, speed while moving, or thermal life. The 7 V stall point is only slightly greater than the 1.165 N·m illustrative 2× screen; it likewise does not qualify the design. Manufacturer evidence gives no matched load/speed point for either voltage.
- Published no-load speeds (0.18 s/60° at 6 V and 0.16 s/60° at 7 V) exceed the 60°/s firmware target in a no-load comparison only. Loaded speed at 0.583 N·m is **UNKNOWN**.
- DSS-M15S loaded/holding current is **UNKNOWN**. Stall values 1.4 A at 6 V and 1.76 A at 7 V are not normal operating-current values or a complete supply design.

Phase 1 assumes 65 g of M3 servo mass at a 150 mm shoulder radius. For an actual bare servo mass `m` in grams, the first-order M2 gravity-torque sensitivity is:

```text
Δτ_M2 = ((m - 65) / 1000) × 9.81 × 0.150
      = (m - 65) × 0.0014715 N·m
```

| Model | Catalogue servo mass | Change vs Phase 1 M3 mass assumption | Qualification note |
|---|---:|---:|---|
| DSS-M15S | **UNKNOWN** | **UNKNOWN** | Obtain manufacturer bare-servo mass and weigh horn, cable, coupler and brackets; do not substitute packaged shipment mass |
| Hitec MD141SH | 26.7 g excluding horn | -0.05636 N·m | Conditional sensitivity only; mounting adapter/coupler mass is unknown |
| Hitec MD845WP | 228.9 g excluding horn | +0.24118 N·m | Conditional sensitivity only; Phase 1 M2 dynamic estimate rises from 1.499 to about 1.740 N·m before added mount/horn/cable |

No DSS-M15S mass-based M2 correction can be calculated from manufacturer data. Once mass/COM are measured, recompute M2 static and dynamic load, including the complete installed M3 assembly and any shift in center of gravity.

## 6. Electrical and ESP32 compatibility

- DSS-M15S input supply range is 4.8–7.2 V; its catalogue performance points are at 6 V and 7 V. No shared servo-rail voltage is selected by this report.
- The signal protocol/pulse/frequency are compatible at the protocol level with the existing 50 Hz hobby-servo output: manufacturer range is 500–2500 μs and 50–330 Hz; ESP32 firmware generates 50 Hz and accepts calibrated pulse bounds of 400–2600 μs.
- A manufacturer-listed 0–3.3 V **feedback output** is not a PWM-input-high threshold. Whether the DSS-M15S reliably recognizes the ESP32's 3.3 V PWM logic output is **UNKNOWN**. Obtain written confirmation or verify with a current-limited, isolated signal-level test before connecting the controller.
- Do not power a servo from Pi, USB, GPIO or ESP32. Use a separately regulated and protected motor supply within the servo's specified voltage range, common signal reference as required, backfeed protection and an independent physical latching DC power disconnect. Keep logic and motor power separated.
- Do not size the supply, wiring, fuse or connector from stall current alone. Measure actual transient and sustained current at the servo terminals under the qualified load and duty; account for voltage droop and thermal rise. No current tests were run for this report.
- Software E-stop is not a physical motor-power disconnect. Physical isolation is a prerequisite for future energized testing.

## 7. Future physical qualification procedure (not performed)

No energization is authorized or claimed in this phase. If a sample is later made available and approved for bench testing, perform the steps below with a guarded fixture, an independent latching supply disconnect, current-limited isolated supply, fuse, calibrated instruments, and a documented abort plan. Do not use a locked-shaft test as a substitute for loaded motion/holding qualification.

1. **Document the exact unit.** Record manufacturer/revision/serial marking; obtain written confirmation for missing mass, dimension axes, mounting screw size, output/horn part, allowable load, PWM input threshold, continuous/holding torque, loaded speed/current, temperature range, stall-duration and duty-cycle limits. If unavailable, keep each field UNKNOWN.
2. **Measure mass and datums.** With calibrated scales, measure bare servo, included accessories, intended metal horn, coupler, cable and mounting hardware separately. With calipers/CMM, measure maximum body envelope, flange faces, all four hole centers/diameters, servo-output axis location/height relative to the body and cable exit. Do not alter CAD; compare these measurements to its existing datums and clearances.
3. **Verify spline and coupling unloaded.** Identify the exact 25T/5.80 interface using a manufacturer-approved mating horn. Check full tooth engagement, fastener retention and runout. Design a test coupling to the existing 8 mm bearing-supported shaft; apply radial/axial load to the bearing, not the servo output spline. Verify the manufacturer permits any remaining servo-side load.
4. **Calibrate position/travel.** Secure the servo without the robot linkage. Use an external calibrated rotary encoder/inclinometer and an external DAQ for analog feedback. Starting at the manufacturer's central pulse, approach endpoints in small increments within 500–2500 μs; record pulse, angle and feedback in both directions over repeated cycles. Stop on abnormal current, noise, binding, impact or heating. Determine actual usable travel, backlash, hysteresis, repeatability and pulse-to-angle map. Do not assume a linear 270° mapping.
5. **Verify endpoint margins.** Compare the calibrated 180.0004° joint interval to measured output travel and physical mechanism stops in the unchanged CAD envelope. Require the predeclared positive margin at both ends (provisionally 5° each side as above), with measurement uncertainty and tolerances included. Confirm mechanically that there is no hard-stop contact or interference across the whole range; no travel reduction or URDF edit is allowed to force a pass.
6. **Measure torque and loaded speed.** Use a calibrated torque transducer or load cell on a measured lever arm (`τ = force × perpendicular moment arm`), with the fixture guarded and the output free to move. Verify bidirectional static hold at 0.566 N·m and motion at 0.583 N·m while measuring speed at the 60°/s command target. Record repeatability and any speed loss. Use a non-impacting load fixture; avoid prolonged locked-rotor/stall exposure. The project duty cycle must be specified before sustained performance can pass.
7. **Measure terminal voltage/current and thermal duty.** Log voltage at the servo terminals and current with a calibrated shunt/current probe during startup, free motion, loaded motion and hold. Record temperatures at case and motor/gearbox locations using attached sensors; run the specified task cycle only after written operating/thermal and abort limits are established. Stop on voltage sag, rising current, temperature limit, oscillation, lost position, gear noise or unexpected motion. Do not infer a safe continuous rating from a short run.
8. **Verify integrated mechanical operation.** After the dimensional and load gates pass, support the 8 mm shaft with the bearing, fit the approved horn/coupler and existing unmodified housing, and sweep the full joint range slowly with an external encoder. Check body/flange/screw fit, cable routing, bearing alignment, fastener retention, structural deflection and every printed-part collision. This is a measurement/fixture test, not permission to print production parts or activate the robot.
9. **Review and release.** Compare the measured torque-speed, hold duration, current, voltage, temperatures, endpoint margins, fit and complete M2 mass/COM against the documented 75 g requirements. Require independent engineering review before purchase approval. Any UNKNOWN critical requirement means BLOCKED; any measured incompatibility means FAIL.

## 8. Decision and remaining blockers

**M3 purchase decision: BLOCKED.**

The DSS-M15S is a credible PWM travel lead, not a purchase-ready motor. Manufacturer evidence does not resolve its mass, continuous/holding torque, loaded torque-speed, loaded current, temperature/duty limits, PWM input threshold, exact horn, shaft-axis location, or full CAD compatibility. The drawing's apparent body-height excess is a fit concern; mounting pitch, screw size and hardware stack still require confirmation. MD141SH lacks sufficient demonstrated torque and has the wrong direct-mount pattern; MD845WP is too large/heavy; 175° Hitec candidates cannot meet the required range.

Before purchase can be reconsidered, obtain written manufacturer data or complete the controlled physical test above for loaded hold/motion and duty; resolve DSS-M15S dimensions, exact 25T horn, output-axis datum and supported 8 mm shaft coupling; confirm ESP32 PWM high-level compatibility; measure assembly mass/COM and recompute M2 loading; and verify full range with endpoint margin and no mechanical interference. Preserve all existing CAD, URDF, firmware and four-actuator architecture. Keep `fabrication_ready: false`.

## 9. Official manufacturer references

- [DFRobot DSS-M15S (SER0044) product and technical specifications](https://wiki.dfrobot.com/ser0044) — operating voltage, test points, 270° travel, pulse/frequency and spline fields.
- [DFRobot DSS-M15S manufacturer dimensional drawing](https://dfimg.dfrobot.com/wiki/17618/SER0044_dss-m15s-270-metal-servo-module_dimension_V1.0.pdf) — dimensioned views and hole callouts.
- [DFRobot DSS-M15S PWM control and analog-feedback example](https://wiki.dfrobot.com/ser0044/docs/18058) — manufacturer notes unit variation and gives calibration procedure.
- [DFRobot DSS-M15S feedback reference](https://wiki.dfrobot.com/ser0044/docs/18057) — analog feedback-to-angle relationship.
- [Hitec MD141SH specification sheet and dimensional drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD141SH_Specsheetv2.2_10-1729810631.pdf).
- [Hitec MD845WP specification sheet and dimensional drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD845WP_Specsheetv2.2_10-1729813480.pdf).
- [Hitec HS-7955TG specification sheet and dimensional drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-7955TG_Specsheetv2.2_-1729887567.pdf) — 175° maximum travel.

Manufacturer catalogue values are not measurements of the VISION-X assembly. No supplier pricing, servo purchase, physical test, or hardware activation is claimed.
