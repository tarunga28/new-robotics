# VISION-X Phase 2A — servo qualification

**Disposition: no purchase-qualified four-servo configuration identified.** Hitec candidate sheets and DFRobot's DSS-M15S technical page document several PWM models with more than 180° nominal travel, but none establishes continuous/holding torque at the required duty or loaded torque-speed behavior. No candidate set is physically verified against the provisional CAD. The Hitec MD845WP is too large and heavy for the existing M3 interface; the DFRobot DSS-M15S is a new documentation lead, not a verified fit. Do not purchase.

Keep the existing four-servo PWM architecture and `fabrication_ready: false`. No CAD, URDF, firmware, or manufacturing BOM changes are proposed. No hardware was tested or activated.

> **Phase 2E final disposition (2026-12-11):** the fixed-CAD review found **NO QUALIFIED CANDIDATE** for M1, M2, M3, or M4. This supersedes any earlier “lead” wording below; see [final_four_servo_selection.md](./final_four_servo_selection.md) for per-axis comparisons, corrected source-derived M4 pocket dimensions, supplier-price limitations, and blockers. Do not purchase.

## 1. Scope, evidence and existing configuration

The report uses the 75 g design target and the Phase 1 output-joint estimates. These are modeled screening loads, not measured capacities:

| Axis | Joint / role | URDF/model span | Phase 1 demand at 75 g | Phase 1 2× peak screen | Modeled static hold of interest |
|---|---|---:|---:|---:|---:|
| M1 | Base yaw | 180.0004° | 0.1244 N·m | 0.249 N·m | Cable/bearing drag unknown |
| M2 | Shoulder | 139.9965° | 1.499 N·m | 2.998 N·m | 1.425 N·m |
| M3 | Elbow | 180.0004° | 0.583 N·m | 1.165 N·m | 0.566 N·m |
| M4 | Gripper | 45.0001° | 0.326 N·m | 0.653 N·m | Grip/linkage hold unknown |

These values inherit Phase 1 assumptions: provisional URDF masses and centers, 65 g M3 and 60 g M4 mass allowances, 2.094 rad/s² acceleration, friction terms, horizontal-arm point-mass estimates, and for M4 an assumed 50 mm lever, 70% linkage efficiency, μ=0.40 and symmetric friction contacts. Actual payload rating, duty, inertia and load geometry are unverified. Normal payload is 50 g; 75 g is the maximum design target, not a validated capacity; 100 g remains stress-test-only.

The URDF and `robot/config/robot.yaml` specify M1 base, M2 shoulder, M3 elbow and M4 gripper. The URDF right gripper finger is mechanically coupled with mimic multiplier −1.0; it is not a fifth motor. Compute/control remains Raspberry Pi 5 (4 GB) and USB-serial ESP32 DevKit.

Firmware inspection confirms a hobby-servo PWM output path: 50 Hz, 20 ms control period, four distinct PWM GPIOs, pulse calibration accepted only in the 400–2600 μs range, default software rate 60°/s and acceleration 120°/s². Profiles default `calibrated=false`; these rates and pulse bounds are software limits, not servo performance or safe endpoint calibration. Actual servo PWM logic thresholds at the ESP32's 3.3 V output remain unverified. This report does not propose a packet-controlled bus or change the firmware.

### Manufacturer evidence conventions

- Hitec specifications below are transcribed from the cited official model specification sheets and their dimensional drawings. Unless identified as a calculation, values are manufacturer-published catalogue values.
- `Stall torque` is a locked-shaft test point, not continuous torque or a holding rating. `Peak efficiency torque` is the manufacturer's named efficiency point, not a continuous rating and not a complete torque-speed curve.
- The sheets publish no task-load speed, continuous torque, permitted holding duty, winding-temperature curve or system-level acceleration proof. These are **UNKNOWN** for all reviewed models.
- Hitec sheets state maximum supply voltage is for brief use. Nominal voltage in the table is a published performance test point, not a selected common supply.
- PWM interface compatibility means the sheet identifies PWM or PWM/TTL control. It does not certify the ESP32 3.3 V high-level threshold, pulse calibration, servo revision or wiring.
- Torque conversion: `1 kgf·cm = 9.80665 N × 0.01 m = 0.0980665 N·m`.

## 2. Manufacturer candidate comparison

All five Hitec models below have official sheets that state PWM control and default 900–2100 μs pulses centered at 1500 μs. D-series models state PWM/TTL half-duplex control and programmable travel. The ± values in the manufacturer sheets are expressed as **default ±60°**; `programmable max` is not a claim that the servo arrives calibrated to that limit.

| Axis / exact manufacturer model | Supply range and test point | Torque at 6 V: stall / peak-efficiency | No-load speed; current at 6 V | Manufacturer travel and pulse range | Body; mass excl. horn; spline | Initial finding |
|---|---|---:|---|---|---|---|
| M1 — Hitec MD141SH | Operating 3.5–8.4 V; 6.0 and 7.4 V table points; max voltage brief-use caution | 5.7 / 1.1 kgf·cm = 0.559 / 0.108 N·m | 0.13 s/60°; 130 mA no-load, 2.0 A stall | Default ±60°; programmable max 320°; 900–2100 μs, center 1500 μs | 30 × 10 × 29.5 mm; 26.7 g; 25T, Ø5 mm | PWM and angle range are catalogue-compatible; torque evidence does not establish 0.249 N·m screening capability. Micro-servo flange pattern is not the M1 CAD's standard 4-hole interface. |
| M2 — Hitec DB950SW | Operating 4.0–8.4 V; 4.8, 6.0 and 7.4 V table points; max voltage brief-use caution | 40 / 8.0 kgf·cm = 3.923 / 0.785 N·m | 0.17 s/60°; 350 mA no-load, 5.0 A stall | Default ±60°; programmable max 175°; 900–2100 μs, center 1500 μs | 40.5 × 20 × 38.5 mm; 68 g; 25T, Ø6 mm | Angle covers shoulder span on paper. Stall exceeds the peak screen, but the peak-efficiency point is below modeled static hold; neither is a continuous/hold qualification. Body/hole/horn fit is unresolved. |
| M3 — Hitec HS-7955TG | Operating 3.5–8.4 V; 4.8 and 6.0 V table points; max voltage brief-use caution | 24 / 4.8 kgf·cm = 2.354 / 0.471 N·m | 0.15 s/60°; 300 mA no-load, 4.2 A stall | Default ±60°; programmable max 175°; 900–2100 μs, center 1500 μs | 40 × 20 × 37 mm; 65 g (excluding horn); 24T, Ø6 mm | **Travel FAIL** for the 180.0004° URDF elbow range, before endpoint margin. Do not use direct drive at full range. |
| M3 travel lead — Hitec MD845WP | Operating 3.5–8.4 V; 4.8, 6.0 and 7.4 V table points; max voltage brief-use caution | 40.5 / 8.1 kgf·cm = 3.972 / 0.794 N·m | 0.21 s/60°; 1.25 A no-load, 7.0 A stall | Default ±60°; programmable max 320°; 900–2100 μs, center 1500 μs | 66 × 32 × 62.1 mm; 228.9 g; 15T, Ø8 mm | **Travel PASS at catalogue setting only**; not physically compatible with the provisional standard-servo M3 case. No continuous/loaded performance qualification. |
| M4 — Hitec HS-5645MG | Operating 3.5–6.0 V; 4.8 and 6.0 V table points; 6 V is its stated upper test point | 12.1 / 2.4 kgf·cm = 1.187 / 0.235 N·m | 0.18 s/60°; 300 mA no-load, 2.0 A stall | Default ±60°; programmable max 175°; 900–2100 μs, center 1500 μs | 40.8 × 20 × 37.8 mm; 60 g (excluding horn); 24T, Ø6 mm | Angle covers M4 span on paper. Peak-efficiency point is below the modeled 0.326 N·m demand and does not qualify grip/holding. Body does not fit the 23.25 × 12.75 × 30 mm actual pocket cut. |

The datasheets state operating temperature −20 to +60 °C for these models. Actual thermal performance at the required loads and the permitted duty cycle are **UNKNOWN**. No ambient-temperature requirement has been supplied. All listed no-load speeds are faster than 60°/s, but no listed value demonstrates 60°/s at the joint loads above.

## 3. M1 base — comparison and recommendation

The 75 g Phase 1 screen is 0.249 N·m; unreserved estimated dynamic demand is 0.1244 N·m. MD141SH's 6 V stall value converts to 0.559 N·m, but its published peak-efficiency point converts to only 0.108 N·m. At 7.4 V the sheet lists 7.0 kgf·cm stall and 1.4 kgf·cm peak-efficiency torque (0.686 and 0.137 N·m); the higher test voltage still does not establish sustained torque. Do not equate any of these catalogue points to continuous yaw torque.

The 320° programmable setting and 900–2100 μs pulse range can represent the URDF's 180.0004° range in principle, with pulse margin, if that travel is actually configured and calibrated. The existing base holder is for a provisional 40.5 × 20.5 × 38 mm body, 54 mm flange, 49.5 × 10 mm four-hole pattern. MD141SH is a 30 × 10 × 29.5 mm micro servo, 26.7 g excluding horn; its manufacturer drawing shows a different micro mounting-tab arrangement. No manufacturer horn part number or adapter is verified for the CAD. Fit is **FAIL as a direct drop-in / UNVERIFIED with the unchanged CAD**.

**Recommendation: do not select MD141SH for M1 yet.** It is the only reviewed small PWM candidate with enough published programmable angle, but the manufacturer data do not establish the torque screen or duty, and the mounting interface does not match the existing holder. Find a PWM servo with a verified mount and obtain loaded/thermal evidence before selection.

## 4. M2 shoulder — comparison and recommendation

At 75 g, the Phase 1 modeled dynamic demand is 1.499 N·m, illustrative 2× screen 2.998 N·m and static hold 1.425 N·m. DB950SW stall torque at 6 V is 3.923 N·m; its 0.785 N·m peak-efficiency point is below the modeled hold. That does **not** prove it cannot hold or can hold: the datasheet provides neither continuous/holding torque nor a loaded torque-speed/thermal curve. Its 0.17 s/60° is no-load only; 350 mA is no-load current, not loaded operating current. Its 175° programmable travel exceeds the 139.9965° modeled shoulder span on paper, but usable endpoint margin under load is not tested.

The 40.5 × 20 × 38.5 mm body is near, but not identical to, the standard CAD nominal 40.5 × 20.5 × 38 mm. Its 68 g mass excludes its horn. The CAD flange/hole arrangement (54 mm envelope, 49.5 × 10 mm spacing, Ø3.2 mm holes) has not been overlaid against the exact manufacturer hole coordinates. The 25T, Ø6 mm output spline is specified; a verified horn part/fit is not.

The larger M3 MD845WP changes shoulder loading. Phase 1 assumes 65 g at the elbow pivot. Substituting 228.9 g catalogue servo mass adds 163.9 g. A horizontal-arm point-mass sensitivity at the 150 mm shoulder radius is:

`Δτ_M2 = 0.1639 kg × 9.81 m/s² × 0.150 m = 0.2412 N·m`

Therefore the provisional M2 75 g dynamic demand increases from 1.499 to approximately **1.740 N·m**, the illustrative 2× screen from 2.998 to **3.480 N·m**, and static hold from 1.425 to approximately **1.666 N·m**, before accounting for horn, extra brackets, cable, or changed center of mass. This is a sensitivity estimate, not a new qualified load model. MD845WP's 228.9 g excludes whatever horn/adapter assembly is used.

**Recommendation: do not select DB950SW for M2.** Its peak-efficiency point is materially below the estimated static hold; no continuous holding or loaded speed evidence is published, and mounting fit is open. If M3 uses MD845WP, M2 needs the revised higher load case evaluated against a real continuous rating.

## 5. M3 elbow — priority travel assessment

The unchanged URDF span is 180.0004°. HS-7955TG's official sheet lists maximum programmable travel 175°; it cannot provide the requested full span directly and leaves no endpoint margin. **Reject it for direct-drive M3.** Do not reduce the URDF range.

MD845WP is a Hitec candidate with manufacturer-published programmable maximum 320° and pulse width 900–2100 μs centered at 1500 μs. If the published 320° maximum is configured and the total travel maps symmetrically across 900–2100 μs, 180.0004° would use approximately `1200 μs × 180.0004 / 320 = 675.0 μs`, centered at approximately 1162.5–1837.5 μs. This leaves an arithmetic nominal margin of about 262.5 μs (70°) at each end of the published pulse interval. The ratio is a calculation from manufacturer maxima, **not an experimentally verified angle/pulse curve**. Servo-specific programming, direction, endpoint calibration, under-load travel and mechanical endpoint clearance remain unverified. The firmware's 400–2600 μs bounds encompass those datasheet pulses, and its calibrated profile can map the existing joint limits without firmware changes.

The official DFRobot DSS-M15S (SER0044) technical page documents RC PWM at 50–330 Hz, 500–2500 μs, and 270° operating travel; its example maps 500/1500/2500 μs to 0/90/270°. Under a linear mapping assumption, the URDF span would use about 1333.3 μs centered at 1500 μs, leaving an arithmetic 333.3 μs (45°) at each end. This is not a loaded-travel or stop-clearance measurement. Its mass, loaded/continuous performance, and exact CAD shaft-axis and horn compatibility remain unknown; the dimensional drawing does not prove a direct fit.

The angle-capable model fails the current physical interface. MD845WP's official drawing gives a 66 × 32 × 62.1 mm body, vs the provisional M3 standard-servo pocket of about 40.5 × 20.5 × 38 mm. Its 15T, Ø8 mm spline does not by itself establish compatibility with the provisional M3 horn cavity, 12 mm bolt PCD, shaft bore or carrier. Its 228.9 g mass (excluding horn) increases the M2 estimate as calculated above. The available manufacturer sheet supplies stall and peak-efficiency points, but no continuous hold, loaded speed at 0.566 N·m, torque-speed curve or duty limit. At 6 V the peak-efficiency point is 0.794 N·m, below the 1.165 N·m illustrative peak screen; this is not a continuous rating and does not qualify M3.

**Recommendation: no M3 servo is qualified for the existing direct-drive CAD.** MD845WP meets the catalogue PWM/range screen only, not the physical fit or load/thermal qualification. DSS-M15S has a promising manufacturer-stated PWM/travel mapping, but its mass, exact interface alignment and continuous/loaded performance are unverified. Do not adapt the CAD or claim either model fits. If the geometry is immutable, M3 remains blocked until a PWM servo is documented to fit the existing envelope and deliver >180° usable travel with endpoint margins plus demonstrated loaded/thermal performance.

## 6. M4 gripper — comparison and recommendation

At 75 g, the Phase 1 example estimates 0.326 N·m servo torque and uses 0.653 N·m only as an illustrative 2× screen. This calculation depends on unmeasured jaw lever, pad friction, linkage efficiency, contact symmetry and friction. HS-5645MG's 6 V stall is 1.187 N·m, but the 0.235 N·m peak-efficiency point is below the estimated motion/grip demand. Neither figure provides a continuous gripping or safe holding rating. No loaded speed, grip force at the actual horn radius, thermal duty, or object/pad test is published.

Its 175° programmable travel is numerically more than the URDF's 45.0001° joint span, but the gripper's actual linkage/jaw mapping and endpoint clearances must be calibrated. The servo body is 40.8 × 20 × 37.8 mm and 60 g excluding the horn; the CAD gripper pocket cut is 23.25 × 12.75 × 30 mm. These are not a direct fit. The specified 24T, Ø6 mm spline does not verify a horn or the paired mechanical coupling.

**Recommendation: do not select HS-5645MG for M4 yet.** Verify the jaw torque/force and coupling, find a compatible physical package, and obtain sustained holding and loaded-speed evidence.

## 7. Physical compatibility and qualification matrix

`PASS` is limited to the exact stated catalogue criterion; it is not whole-axis purchase qualification. `FAIL` means a hard mismatch against the unchanged URDF or provisional CAD screen. `UNVERIFIED` means the needed evidence was not established.

| Candidate / axis | PWM protocol / range | Torque and loaded-speed qualification | Temperature/duty | CAD body and mounting | Output spline / horn | Overall |
|---|---|---|---|---|---|---|
| MD141SH / M1 | PASS: PWM/TTL, 900–2100 μs; 320° max travel exceeds 180.0004° nominal | UNVERIFIED: no continuous/hold or loaded-speed curve; 6 V peak-efficiency point 0.108 N·m vs 0.249 N·m peak screen | UNVERIFIED: −20 to +60 °C operating range published; duty/thermal-at-load unknown | FAIL as existing-holder drop-in: 30 × 10 × 29.5 mm micro body and different tab pattern | 25T Ø5 mm published; compatible horn model and CAD interface unverified | **Not qualified** |
| DB950SW / M2 | PASS: PWM/TTL, 900–2100 μs; 175° max exceeds 139.9965° model span | UNVERIFIED: no continuous hold or loaded-speed curve; 0.785 N·m peak-efficiency point below 1.425 N·m model hold | UNVERIFIED: −20 to +60 °C published; duty unknown | UNVERIFIED: near-standard body, but exact holes/flange and 0.5 mm height difference/clearance unresolved | 25T Ø6 mm published; horn and CAD interface unverified | **Not qualified** |
| HS-7955TG / M3 | FAIL: 175° programmable max < 180.0004° joint span | UNVERIFIED: no continuous/hold or loaded-speed curve | UNVERIFIED: −20 to +60 °C published; duty unknown | UNVERIFIED: nominal near-standard body; holes/shaft datum not overlaid | 24T Ø6 mm published; horn and CAD interface unverified | **Reject for direct-drive M3** |
| MD845WP / M3 | PASS at catalogue setting only: PWM/TTL, 900–2100 μs; 320° programmable max | UNVERIFIED: no continuous/hold or loaded-speed curve; 0.794 N·m peak-efficiency point below 1.165 N·m peak screen | UNVERIFIED: −20 to +60 °C published; duty unknown | FAIL as existing-interface candidate: 66 × 32 × 62.1 mm vs standard 40.5 × 20.5 × 38 mm pocket | 15T Ø8 mm published; horn/shaft/cavity compatibility unverified | **No qualified M3** |
| HS-5645MG / M4 | PASS: PWM, 900–2100 μs; 175° max exceeds 45.0001° model span | UNVERIFIED: no continuous/hold or loaded-speed curve; 0.235 N·m peak-efficiency point below 0.326 N·m modeled demand | UNVERIFIED: −20 to +60 °C published; duty unknown | FAIL as existing-pocket drop-in: 40.8 × 20 × 37.8 mm vs 23.25 × 12.75 × 30 mm pocket cut | 24T Ø6 mm published; horn/linkage fit unverified | **Not qualified** |

None has a verified mount-hole pattern, shaft height/axis and horn fit through a dimensional overlay against the actual CAD. Published body dimensions alone are insufficient to establish clearance. M3's bearing carrier, 8 mm shaft, servo output spline, horn cavity and provisional horn PCD are distinct interfaces and need a designed/verified coupling; do not assume the servo spline is the bearing shaft.

## 8. Electrical and weight implications

### Electrical

- All four proposed axis models except the M3 travel lead have 6 V specification points; HS-5645MG lists 6.0 V as its upper test voltage. The sheets warn that their maximum voltage is for brief use. This supports a **comparison at 6 V only**, not a selected shared servo rail or validated input design.
- For the provisional set MD141SH + DB950SW + MD845WP + HS-5645MG, the published 6 V stall-current points sum to `2.0 + 5.0 + 7.0 + 2.0 = 16.0 A`, or 96 W at that locked-shaft test point. This is not expected running demand, a continuous supply rating, nor permission to stall all axes. It is a fault-screen illustration; M2/M3 candidates remain unqualified.
- Published 6 V no-load current sums to `0.13 + 0.35 + 1.25 + 0.30 = 2.03 A`; no-load currents do not represent operation under arm load.
- Loaded/starting current time profiles, brownout margin, simultaneous peak, wiring voltage drop, connector ratings and thermal duty remain unknown. Do not derive final fuse/wire/supply ratings from the sum above.
- Keep logic and servo power separately distributed and protected. Never power servos from Pi, USB, GPIO or ESP32. Verify ESP32 PWM high-level threshold, safe signal behavior with servo power removed, common reference and backfeed protection. Software E-stop does not physically disconnect servo power; a separate latching hardware power disconnect remains required before energized use.

### Weight

Manufacturer masses exclude the horn unless otherwise noted. M1 MD141SH is 26.7 g; DB950SW 68 g; HS-7955TG 65 g; MD845WP 228.9 g; HS-5645MG 60 g. Add exact horn, cable, mount and fastener masses only after selecting parts and weighing assemblies. URDF link masses are provisional; do not assume they include or exclude installed motors.

The MD845WP substitution is +163.9 g relative to Phase 1's assumed 65 g M3 and produces the approximate +0.241 N·m M2 gravity load at 150 mm. An actual M2 redesign or test must also account for the adapter/horn, servo center of gravity, link/harness mass and motion inertia. Its mass is a major reason it cannot be treated as an isolated M3 solution.

## 9. Rejected and not-qualified candidates

- **Hitec HS-7955TG at M3:** reject direct drive because 175° maximum programmable travel is below 180.0004°.
- **Hitec MD845WP at M3:** retain only as evidence that Hitec documents a PWM, 320° travel servo. It is not qualified because it exceeds the CAD envelope substantially, has a different 15T Ø8 mm output, adds 163.9 g over the assumed M3 mass, and has no documented continuous/loaded performance for this task.
- **Hitec MD141SH at M1:** travel/control protocol screen is promising; torque/duty is not established and the micro mounting tabs do not match the existing base holder.
- **Hitec DB950SW at M2:** stall torque alone is misleading; its peak-efficiency point is below estimated static hold, with no continuous torque or loaded speed/thermal data, and exact mounting/horn fit is unresolved.
- **Hitec HS-5645MG at M4:** nominal angle is adequate but its peak-efficiency point is below estimated demand; actual grip/hold, CAD package and horn/linkage are unverified.
- **ROBOTIS XH430/XL430:** not eligible for this selection because control is a digital packet bus. Do not replace the PWM architecture; a listed legacy XL430-W250 variant is also marked discontinued.

## 10. Manufacturer sheets and dimensional drawings

Each cited Hitec PDF is the manufacturer's specification sheet containing the electrical table and a dimensional drawing:

- [Hitec MD141SH specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD141SH_Specsheetv2.2_10-1729810631.pdf)
- [Hitec DB950SW specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/DB950SW_Specsheetv2.1_23D-1747751379.pdf)
- [Hitec HS-7955TG specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-7955TG_Specsheetv2.2_-1729887567.pdf)
- [Hitec MD845WP specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD845WP_Specsheetv2.2_10-1729813480.pdf)
- [DFRobot DSS-M15S (SER0044) technical specifications](https://wiki.dfrobot.com/ser0044)
- [DFRobot DSS-M15S Arduino control and feedback example](https://wiki.dfrobot.com/ser0044/docs/18058)
- [DFRobot DSS-M15S dimensional drawing](https://dfimg.dfrobot.com/wiki/17618/SER0044_dss-m15s-270-metal-servo-module_dimension_V1.0.pdf)
- [Hitec HS-5645MG specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-5645MG_Specsheetv2.2_-1729886570.pdf)

The sheets were reachable during this review. Their dimensions are catalog drawings, not measurements of the project's physical parts. For the configurable 320° travel, the manufacturer sheet states the maximum travel and pulse width; the exact programming procedure, current unit setting and loaded endpoint repeatability are still UNKNOWN and need written manufacturer confirmation or controlled validation.

## 11. Remaining measurements and final readiness

Before any purchase decision:

1. Select the physical servo candidates only after obtaining continuous/holding torque versus temperature and duty, loaded torque-speed/current curves at the chosen voltage, and acceleration under joint loads. If the manufacturer does not publish these, design a controlled test; do not promote stall or peak-efficiency points to continuous ratings.
2. Verify each candidate's revision-specific flange and mounting coordinates, body clearances, output-shaft center/height, spline/horn part number, allowable radial/axial load, cable exit, lead length and full-motion collisions against actual CAD and printed/measured parts.
3. For an M3 replacement, verify configured usable travel >180.0004° with nonzero physical endpoint margin. For MD845WP specifically, verify the 320° setting on an actual unit, pulse-to-angle calibration over 900–2100 μs, direction, output load and stops; then the CAD fit and heavier M2 load must be resolved without altering the URDF limits.
4. Weigh assembled servo/horn/bracket/cable/link groups and measure centers of gravity; revise the M1–M3 load model. Confirm whether URDF inertials already include any motor mass.
5. Validate M4 grasp force and hold with measured finger geometry, horn radius, coupling efficiency, pad friction, representative objects, and a safe force limit.
6. Confirm ESP32 3.3 V PWM compatibility, actual calibrated pulse endpoints, signal/power sequencing, a separate servo supply and branch protection, and an independent physical latching motor-power disconnect before any live hardware test.
7. Recompute the load at 50 g and 75 g with the final measured mass properties. Keep 100 g stress-test-only unless separately re-approved and validated.

**Final purchase readiness: NOT READY.** No four-servo configuration meets the evidence threshold. At least M1, M2 and M4 lack continuous/holding and loaded-speed qualification and CAD/horn verification. M3's MD845WP, MD141SH and DSS-M15S candidates have range evidence above 180°, but none is verified for both the existing interface and required loaded/thermal performance. MD845WP does not fit the current nominal case and increases M2's estimated 75 g dynamic demand to about 1.740 N·m (3.480 N·m illustrative 2× screen). No servo rail current rating, physical interface, grip performance or thermal duty is validated. Preserve M1 base / M2 shoulder / M3 elbow / M4 gripper, exactly four independent motors, mechanically coupled right finger at −1.0, existing PWM firmware, Pi/ESP32 architecture, and `fabrication_ready: false`.
