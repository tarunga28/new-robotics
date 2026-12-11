# VISION-X Phase 2B — M3 elbow servo alternatives

> **Phase 2E disposition (2026-12-11):** the fixed-CAD four-axis selection review supersedes any earlier description of the DSS-M15S as the “best engineering lead.” DSS-M15S SER0044 and the retailer's DFR-SER0038 listing remain unqualified research items; neither is selected or purchase-approved. M3 is **NO QUALIFIED CANDIDATE / BLOCKED**. See [final_four_servo_selection.md](./final_four_servo_selection.md) for the full SKU discrepancy, CAD-envelope comparison, per-axis decisions, and procurement caveat.

**Disposition: M3 remains blocked; no servo is qualified for the existing M3 design.** Three exact PWM servo models were screened from two manufacturers. Hitec MD141SH documents 320-degree programmable travel and a body within the nominal envelope, but its torque evidence is inadequate and its flange, shaft datum and horn fit are unresolved. DFRobot DSS-M15S documents 270-degree RC-PWM control and a standard-like mounting pattern, but its mass, continuous performance and exact CAD-axis alignment are unknown; the dimensional drawing also shows differences that prevent a drop-in fit claim. Hitec MD845WP documents 320-degree travel but is much larger and heavier than the current interface. No purchase recommendation is made.

Keep the existing M1 base / M2 shoulder / M3 elbow / M4 gripper architecture, exactly four independent PWM servos, the right gripper finger mimic multiplier of -1.0, Pi 5 / USB-serial ESP32 control, the approximately 180.0004-degree M3 URDF span, the 75 g maximum design payload, and `fabrication_ready: false`. No CAD, firmware, URDF or BOM change is proposed. No hardware was purchased, activated or physically tested.

## 1. Existing M3 requirements and interface

| Requirement | Existing design value | Evidence and limitation |
|---|---:|---|
| Joint | M3 elbow pitch | `robot/config/robot.yaml` and `robot/urdf/vision_x.urdf` |
| URDF range | -90.0002 to +90.0002 degrees; 180.0004 degrees total | Calculated from the URDF limits (`-1.5708` to `+1.5708` rad); preserve these limits |
| Payload | 50 g normal; 75 g maximum design target | Requirement, not a measured physical capacity |
| 75 g estimated output demand | 0.583 N·m moving estimate; 0.566 N·m static hold estimate | Phase 1 point-mass model plus stated friction allowance; not measured |
| Illustrative reserve screen | 1.165 N·m (2 × 0.583 N·m) | Screening value only; not a certified peak or continuous rating |
| Command target | 60 degrees/s; 120 degrees/s² | ESP32 software defaults, not demonstrated loaded performance |
| Assumed M3 servo mass | 65 g | Phase 1 estimate; may be incomplete or double-counted against URDF masses |
| Provisional servo body | 40.5 × 20.5 × 38.0 mm (L × W × H) | `robot/cad/config/print_dimensions.scad`; unverified physical interface |
| CAD body pocket | 40.75 × 20.75 × 38.25 mm (L × W × H) | One total `TOL_XY=0.25 mm` is added to each cut dimension in `elbow_housing.scad` |
| CAD flange pattern | Four holes; 49.5 × 10.0 mm centers; 3.5 mm cut diameter | Derived from `SERVO_STD_HOLE_X/Y/D` plus `TOL_FASTENER`; candidate hole positions and flange geometry must match |
| CAD servo shaft datum | Set at the body-length midpoint, `SERVO_M3_SHAFT_CENTER_Z=20.25 mm` | Explicitly provisional; exact motor output-axis alignment is unverified |
| Bearing / driven shaft | 608-size envelope, 22 mm OD × 8 mm ID × 7 mm wide; 8.2 mm CAD sliding bore | The servo spline does not directly establish an 8 mm bearing shaft or its retention |
| Horn / coupling envelope | 30 mm cavity; provisional 12 mm bolt PCD; nominal output reach 18.7 mm | Horn, coupling, screws, shaft, actual center distance and allowable output load are unknown |
| Control | ESP32 hobby-servo PWM at 50 Hz; calibrated pulse range accepted by firmware is 400–2600 μs | Existing firmware; calibration defaults false. Input high-level threshold at ESP32 3.3 V is not verified for any candidate |

The current CAD creates the servo, shaft and horn interfaces from placeholders; it does not contain a verified model of any candidate. The existing collision checks of printed-part proxies cannot establish candidate body clearance, wire clearance, spline engagement, physical end-stop margin, bearing alignment, or full-range interference for an unmodeled servo.

## 2. Candidate screen and manufacturer evidence

`UNKNOWN` means the cited manufacturer evidence does not establish the value. Stall torque is a locked-shaft catalogue point, not continuous/holding torque. No candidate below has a published task-load torque-speed curve.

| Exact model | Manufacturer evidence relevant to M3 | Torque / speed / current | Mass and dimensions | Initial result |
|---|---|---|---|---|
| **Hitec MD141SH** | Official sheet identifies PWM/TTL half-duplex, 900–2100 μs centered at 1500 μs, and up to 320° programmable travel. | 6 V: 5.7 kgf·cm stall = 0.559 N·m; 1.1 kgf·cm peak-efficiency point = 0.108 N·m; 0.13 s/60° no-load; 130 mA no-load; 2.0 A stall. 7.4 V: 7.0 kgf·cm stall = 0.686 N·m; 1.4 kgf·cm peak-efficiency point = 0.137 N·m; 0.10 s/60° no-load; 160 mA no-load; 2.5 A stall. Continuous/holding torque, loaded speed/current: **UNKNOWN**. | 26.7 g excluding horn; body 30 × 10 × 29.5 mm; 25T, Ø5 mm spline. Exact mounting-hole coordinates and compatible horn part: **UNKNOWN**. | Travel and body envelope are promising, not a fit qualification. At 6 V the stall point is below the modeled 0.566 N·m static hold; neither its stall nor peak-efficiency point establishes performance at the required duty. |
| **DFRobot DSS-M15S (SKU SER0044)** | Official product technical-specification page identifies RC PWM, 50–330 Hz, 500–2500 μs centered at 1500 μs, and 270° operating angle. Manufacturer example maps 0°/90°/270° to 500/1500/2500 μs. This includes the firmware's 50 Hz and accepted pulse range, but does not establish 3.3 V signal-threshold compatibility. | 4.8–7.2 V. At 6 V: 11.5 kgf·cm locking/stall torque = 1.128 N·m; 0.18 s/60° no-load; 80 mA resting current; 1.4 A stall current. At 7 V: 12 kgf·cm = 1.177 N·m; 0.16 s/60° no-load; 100 mA resting current; 1.76 A stall current. Continuous/holding torque, loaded torque-speed and loaded current: **UNKNOWN**. | Mass: **UNKNOWN**. Technical-spec text gives a concatenated size string (`54.52047.5mm`); its dimensional drawing labels 53.6 mm flange length, 49.5 mm hole spacing, 10 mm transverse spacing, 19.6 mm width, 39.6/39.9 mm body-related dimensions, 44.9 mm overall dimension and a Ø4.1 mm hole callout. The axes/datum mapping and spline-to-horn part: **UNKNOWN**. Spline specification: 25T / 5.80 mm. | Strongest range/signal lead for further verification, not selected. Travel arithmetic is favorable, but manufacturer data do not establish continuous performance or mass. The drawing does not prove a direct CAD fit: candidate hole diameter and shaft datum differ from or are unresolved against the placeholder geometry; dimensions must be mapped and overlaid before compatibility can be asserted. |
| **Hitec MD845WP** | Official sheet identifies PWM/TTL half-duplex, 900–2100 μs centered at 1500 μs, and up to 320° programmable travel. | 6 V: 40.5 kgf·cm stall = 3.972 N·m; 8.1 kgf·cm peak-efficiency point = 0.794 N·m; 0.21 s/60° no-load; 1.25 A no-load; 7 A stall. Continuous/holding torque and loaded speed/current: **UNKNOWN**. | 228.9 g excluding horn; body 66 × 32 × 62.1 mm; 15T, Ø8 mm spline. Exact CAD flange/hole coordinates and horn: **UNKNOWN**. | Range passes at catalogue setting only; package exceeds the provisional servo body pocket and its mass is a large M2 penalty. Not an M3 fit candidate for unchanged CAD. |

Three screened models are not three qualifying alternatives. The evidence review found no three-model set satisfying the required travel, nominal package, loaded/continuous performance, temperature/duty, and shaft/horn interfaces. DFRobot DSS-M15S is a second manufacturer’s PWM model with a published range beyond 180 degrees, but current evidence is insufficient to qualify its mechanical integration.

## 3. Travel and endpoint margin

The required joint span is **180.0004 degrees**. A 175-degree servo cannot cover it, even before adding endpoint safety margin; therefore Hitec DB950SW, HS-7955TG and HS-5645MG remain excluded for direct-drive M3.

For the DFRobot DSS-M15S, the manufacturer example gives 500 μs at 0°, 1500 μs at 90°, and 2500 μs at 270°. Assuming that documented mapping is linear and symmetric:

```text
full published span = 270 degrees over 2000 μs
M3 command width = 2000 μs × 180.0004 / 270 = 1333.336 μs
centered pulse endpoints = 1500 ± 666.668 μs
                     = 833.332–2166.668 μs
nominal margin = 333.332 μs or 45 degrees at each endpoint
```

These are calculated pulse-span margins from the manufacturer's range and example, not measured loaded usable travel or mechanical-stop clearance. Firmware permits these pulses, but actual endpoint repeatability, direction, unit calibration, shaft/horn range and clearance in the physical assembly are unknown.

For the Hitec 320-degree candidates, if their 900–2100 μs range maps linearly across 320 degrees:

```text
M3 command width = 1200 μs × 180.0004 / 320 = 675.002 μs
centered pulse endpoints = 1162.499–1837.501 μs
nominal margin = 262.499 μs or approximately 70 degrees at each endpoint
```

This is also arithmetic from catalogue maxima, not evidence that the maximum travel is configured, calibrated, repeatable under load, or collision-free.

## 4. Torque, speed and thermal comparison

The M3 Phase 1 estimates at 75 g are **0.583 N·m moving demand** including the model's 0.05 N·m friction allowance and **0.566 N·m static hold**. The report's **1.165 N·m** value is a 2× screening reserve. No load in this table is a measured capacity.

- MD141SH's 6 V stall value converts to 0.559 N·m, marginally below the estimated static hold; at 7.4 V its stall value is 0.686 N·m. Stall torque does not show continuous hold or loaded operation, while its published peak-efficiency points (0.108/0.137 N·m) are far below the demand estimates. It is not qualified at either test voltage.
- DSS-M15S's 6 V stall point is 1.128 N·m, below the 1.165 N·m illustrative reserve screen. Its 7 V stall point is 1.177 N·m, just above that screen. Neither locked-shaft point establishes that it can deliver 0.583 N·m at 60 degrees/s, hold 0.566 N·m at duty, or survive the resulting thermal load. No loaded torque-speed or temperature/duty limit was found in the cited technical page.
- MD845WP's 6 V peak-efficiency point (0.794 N·m) is below the 1.165 N·m reserve screen, and its body already fails the current nominal envelope. No continuous/holding or loaded-speed evidence is provided by its sheet.
- Manufacturer operating temperature and duty limits at the required load are **UNKNOWN** for the DSS-M15S. Hitec's sheets list an operating range of -20 to +60 °C but no permitted duty or loaded thermal rating.
- No-load speed is not task-loaded speed. DSS-M15S's 0.18 s/60° at 6 V and 0.16 s/60° at 7 V exceed the required no-load rate numerically, but do not show speed at M3 load. The same limitation applies to Hitec's 0.13/0.10 s/60° MD141SH and 0.21 s/60° MD845WP figures.

Torque conversion uses `1 kgf·cm = 0.0980665 N·m`. Stall torque, peak-efficiency torque and no-load speed are reported only as separate catalogue points; they are not combined into a fabricated operating curve.

## 5. Mechanical compatibility against unchanged CAD

| Interface check | Existing M3 CAD | MD141SH | DSS-M15S | MD845WP |
|---|---|---|---|---|
| Body envelope | Pocket 40.75 × 20.75 × 38.25 mm; provisional body 40.5 × 20.5 × 38.0 mm | 30 × 10 × 29.5 mm body is smaller; mounting tabs are a micro pattern and exact hole coordinates are **UNKNOWN**. Body clearance alone is not a pass. | Drawing labels 19.6 mm width and 39.6/39.9 mm body-related dimensions, against 20.75 mm and 40.75/38.25 mm CAD cuts depending on axis. The 44.9 mm overall dimension also includes an unspecified projection. Orientation, datum and clearance cannot be conclusively overlaid from the accessible manufacturer drawing; **fit UNVERIFIED**. | 66 × 32 × 62.1 mm; **FAIL** against nominal 40.5 × 20.5 × 38.0 mm body interface. |
| Flange / mounting holes | Four-hole pattern 49.5 × 10.0 mm centers; 3.5 mm CAD cut diameter | Manufacturer drawing shows a different micro mounting arrangement; **FAIL as a direct drop-in**. | Drawing shows 49.5 × 10 mm spacing, nominally matching pitch; drawing's Ø4.1 mm hole callout differs from the CAD's 3.5 mm cut. Exact correspondence of hole callout and CAD flange faces is **UNVERIFIED**, not a fit pass. | Exact coordinates and flange fit **UNKNOWN**; gross body envelope already fails. |
| Shaft axis / height | Servo output datum assumed at body-length midpoint; output axis must align with 608 bearing and 8 mm shaft | Shaft-axis offset relative to the provisional CAD datum, adapter reach and bearing alignment **UNKNOWN**. | Drawing does not establish an unambiguous shaft-axis coordinate in the CAD datum frame; output-axis alignment and horn reach **UNKNOWN**. | Output spline Ø8 mm does not establish bearing shaft alignment or reach; overall package fails. |
| Horn / spline / coupling | 30 mm horn cavity; provisional 12 mm bolt PCD; 8 mm shaft and retention TBD | 25T Ø5 mm; no exact compatible horn/8 mm coupling verified. | 25T / 5.80 mm; no exact horn part or verified 12 mm PCD-to-8 mm shaft coupler identified. | 15T Ø8 mm; no horn or bearing-shaft coupling verified. |
| Cable exit / angular interference | Current CAD has provisional routing and a ±90-degree elbow model; physical servo body and cable not represented | Cable and endpoint collision **UNKNOWN** | Cable direction/clearance and full-motion collisions **UNKNOWN** | Package fails before detailed interference analysis |

The DFRobot nominal hole pitch is the closest visible flange match, but matching a pitch alone is not enough: the candidate has no verified body-axis mapping, motor output datum, compatible 8 mm bearing shaft connection, or clear screw-hole fit. No servo is inserted into or tested against the CAD. Do not infer direct compatibility from a product-size row or the 270-degree claim.

## 6. Weight and M2 shoulder-load sensitivity

Phase 1 includes an assumed 65 g M3 servo at a 150 mm shoulder radius. For a replacement with catalogue servo mass `m` in grams, the first-order sensitivity is:

```text
Δτ_M2 = ((m - 65) / 1000) kg × 9.81 m/s² × 0.150 m
      = (m - 65) × 0.0014715 N·m
```

This treats the catalogue servo mass as a point at the same 150 mm radius and excludes horn, adapter, cable and bracket masses and COM shifts.

| Model | Catalogue servo mass | M2 gravity-torque change vs 65 g assumption | Interpretation |
|---|---:|---:|---|
| Hitec MD141SH | 26.7 g excluding horn | -0.05636 N·m | Conditional reduction only; a mounting adapter/coupler adds unmeasured mass. |
| DFRobot DSS-M15S | **UNKNOWN** | **UNKNOWN** | Manufacturer tech page and drawing do not publish mass; no estimate is substituted. |
| Hitec MD845WP | 228.9 g excluding horn | +0.24118 N·m | Conditional increase; Phase 1 modeled M2 dynamic estimate becomes about 1.740 N·m, static hold about 1.666 N·m, and illustrative 2× screen about 3.480 N·m before adapter/horn/cable. |

No candidate is selected, so there is no final M2 load update. Weigh the assembled servo, horn/coupler, mount and cable and measure their centers of gravity before revising the shoulder load model.

## 7. Rejected candidates and best engineering lead

- **Hitec MD141SH — further study only, not purchase-qualified.** It is the strongest documented compact travel lead: the body is within the nominal pocket and the sheet lists 320-degree programmable travel. But its 6 V stall point is below modeled static hold, its peak-efficiency torque is much lower, and mounting, axis, horn and continuous performance are unverified.
- **DFRobot DSS-M15S — best lead for obtaining missing evidence, not a recommended purchase.** Manufacturer evidence explicitly supports RC PWM at 50 Hz and a 270-degree/500–2500 μs range, and gives stall/no-load values. Its mass, loaded/continuous thermal capability and exact CAD fit are unknown. The dimensioned drawing's flange pitch is promising but its hole diameter/datum mapping and servo-axis alignment do not establish a direct fit.
- **Hitec MD845WP — reject for the unchanged M3 package.** Its 320-degree programmable travel is on paper only; 66 × 32 × 62.1 mm and 228.9 g excluding horn exceed the current provisional M3 body envelope and materially increase M2 loading.
- **Hitec DB950SW and HS-7955TG — reject for direct-drive M3.** Their manufacturer sheets specify maximum programmable travel of 175 degrees, below the unchanged 180.0004-degree joint range, before endpoint margin.
- **Hitec HS-5645MG — reject for direct-drive M3** for the same 175-degree maximum-travel reason.

**Phase 2C historical assessment:** none could be qualified from the evidence then available. The DSS-M15S was identified as a documentation lead only. Phase 2E subsequently found a retailer SER0038 listing with material differences from manufacturer SER0044 data; this reinforces that exact SKU/revision confirmation is required and does not upgrade the lead to a selection.

## 8. Remaining blockers and qualification gates

1. Obtain manufacturer confirmation of continuous/holding torque versus duty and temperature, loaded speed/current at the M3 torque range, stall duration restrictions, and thermal limits. If unavailable, perform controlled instrumented servo qualification before purchase approval.
2. Obtain a legible, unambiguous dimensioned drawing for the exact servo revision, including case extents, mounting-hole diameter/coordinates, shaft center and height, output spline tolerances, cable exit, lead clearance and horn part number.
3. Demonstrate a compatible horn/coupler that transfers output to the existing 8 mm bearing shaft and fits the 30 mm cavity / 12 mm PCD / 18.7 mm reach without changing CAD. Verify radial and axial loads are supported by the bearing, not the servo spline.
4. Verify usable loaded travel exceeding 180.0004 degrees with measured nonzero endpoint margin, safe pulse values, and no printed-part/joint collisions throughout the range. Preserve the URDF limits; do not extend the commanded range to compensate.
5. Obtain the exact servo and accessory masses and COMs; update M2 gravity/inertia estimates using measured assembly values.
6. Confirm ESP32 3.3 V PWM logic compatibility, power-up/down signal behavior, selected servo voltage, peak current, independent motor-power protection and a physical latching power disconnect before any live testing.

Until these gates pass, M3 is **BLOCKED**, the robot is not purchase-ready, and `fabrication_ready: false` remains in force. No CAD or firmware changes are part of this phase.

## 9. Manufacturer references

Official manufacturer documents/pages accessed 2026-12-10:

- [Hitec MD141SH specification sheet and dimensional drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD141SH_Specsheetv2.2_10-1729810631.pdf) — p. 1.
- [Hitec MD845WP specification sheet and dimensional drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD845WP_Specsheetv2.2_10-1729813480.pdf) — p. 1.
- [DFRobot DSS-M15S (SER0044) manufacturer product and technical specifications](https://wiki.dfrobot.com/ser0044) — Tech Specs tab.
- [DFRobot DSS-M15S Arduino control/feedback example](https://wiki.dfrobot.com/ser0044/docs/18058) — 500 μs / 1500 μs / 2500 μs calibration example and `Servo.h` control.
- [DFRobot DSS-M15S angle/feedback reference](https://wiki.dfrobot.com/ser0044/docs/18057).
- [DFRobot DSS-M15S manufacturer dimensional drawing](https://dfimg.dfrobot.com/wiki/17618/SER0044_dss-m15s-270-metal-servo-module_dimension_V1.0.pdf) — drawing image reviewed in browser; PDF text extraction does not expose a normal text layer.
- [Hitec DB950SW specification sheet and dimensional drawing](https://www.hiteccs.com/public/uploads/data_sheet/DB950SW_Specsheetv2.1_23D-1747751379.pdf) — p. 1.
- [Hitec HS-7955TG specification sheet and dimensional drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-7955TG_Specsheetv2.2_-1729887567.pdf) — p. 1.
- [Hitec HS-5645MG specification sheet and dimensional drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-5645MG_Specsheetv2.2_-1729886570.pdf) — p. 1.

Manufacturer catalogue values are not measurements of an installed robot. No supplier pricing, purchase, or hardware test is claimed.

## 10. Phase 2E final SKU and purchase-status addendum

The final fixed-CAD selection is recorded in [final_four_servo_selection.md](./final_four_servo_selection.md). It documents **NO QUALIFIED CANDIDATE** for M3 and all other axes.

DFRobot's manufacturer page is for **SER0044** and documents the DSS-M15S 270° servo. The MGSL page is labelled **DFR-SER0038** / DSS-M15S and lists 13.5/15 kgf·cm torque, 54.5 × 20 × 47.5 mm dimensions, and different electrical values from the SER0044 manufacturer page/drawing. No authoritative manufacturer cross-reference establishing SER0038 as the same hardware revision as SER0044 was found. Do not combine specifications, drawing dimensions, mass, or price across these identifiers.

Even for SER0044, no continuous/holding rating, task-loaded speed/current curve, mass, exact 8 mm bearing-shaft coupling, or verified CAD datum fit has been established. The nominal flange-pitch resemblance does not override the body/hole/shaft/horn uncertainties. No candidate is purchase-approved; `fabrication_ready: false` remains unchanged.
