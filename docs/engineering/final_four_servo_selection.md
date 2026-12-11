# VISION-X Phase 2E — Final Four-Servo Selection (CAD-Frozen)

**Review date:** 2026-12-11
**Decision:** **BLOCKED — NO QUALIFIED CANDIDATE for M1, M2, M3, or M4.**
**Purchase decision:** Do not purchase servos from this review. No candidate satisfies all fixed-CAD fit, mounting/output interface, usable travel, loaded performance, electrical, and mass-evidence gates.

This is a catalogue/document review only. No servo was purchased, measured, energized, or physically tested. Stall torque, peak-efficiency torque, and no-load speed are reported as distinct manufacturer data points and are not treated as continuous or holding ratings. `UNKNOWN` means acceptable evidence was not found; it is not an assumed pass or fail.

## 1. Frozen design and source-derived interfaces

The selection does not authorize changes to CAD, URDF, firmware, the Pi 5 + ESP32 architecture, the four independent hobby-servo PWM outputs, or the mechanically coupled gripper finger. The URDF M3 range remains 180.0004°. The right gripper finger remains mechanically coupled with mimic multiplier -1.0; it is not a fifth actuator. `fabrication_ready: false` remains in force.

The source-derived pockets below are nominal modeled cut envelopes, not measured physical parts. Dimensional fit alone cannot prove mounting, output-axis alignment, clearance, or load transfer.

| Axis | CAD source | Existing interface from source | Required joint span |
|---|---|---|---:|
| M1 base | [`base_servo_holder.scad`](../../robot/cad/base/base_servo_holder.scad), [`print_dimensions.scad`](../../robot/cad/config/print_dimensions.scad) | Servo body cut 40.75 × 20.75 mm through the 14 mm-high holder; four nominal mounting holes on 49.5 × 10 mm centers; hole cut 3.5 mm; nominal flange envelope 54 mm | 180.0004° |
| M2 shoulder | [`shoulder_housing.scad`](../../robot/cad/arm/shoulder_housing.scad), [`print_dimensions.scad`](../../robot/cad/config/print_dimensions.scad) | Servo cavity 40.75 × 20.75 × 60 mm; 8.2 mm shaft bore; housing source does not establish a standard servo flange retention pattern | 139.9965° |
| M3 elbow | [`elbow_housing.scad`](../../robot/cad/arm/elbow_housing.scad), [`print_dimensions.scad`](../../robot/cad/config/print_dimensions.scad) | Servo pocket 38.25 × 20.75 × 40.75 mm; 8.2 mm bore for the bearing-supported 8 mm shaft; 30 mm horn cavity; provisional 12 mm horn bolt PCD; provisional shaft-center datum 20.25 mm | 180.0004° |
| M4 gripper | [`gripper_body.scad`](../../robot/cad/gripper/gripper_body.scad), [`print_dimensions.scad`](../../robot/cad/config/print_dimensions.scad) | Servo pocket cut 23.25 × 12.75 × 30 mm; the source does not prove a candidate-specific servo retention or horn interface | 45.0001° |

These are checked against the actual CAD expressions: the shared XY tolerance is 0.25 mm; M1/M2/M3 use the standard-servo dimensions plus that clearance; M4 uses `SERVO_GRP_L/W + TOL_XY` and cuts through the 30 mm gripper body. In particular, the prior 23 × 12.5 × 22 mm M4 nominal servo envelope is not the actual cut volume.

### Phase 1 modeled screening loads at 75 g

| Axis | Moving/demand estimate | Static hold estimate | Illustrative 2× peak screen |
|---|---:|---:|---:|
| M1 | 0.1244 N·m | UNKNOWN | 0.249 N·m |
| M2 | 1.499 N·m | 1.425 N·m | 2.998 N·m |
| M3 | 0.583 N·m | 0.566 N·m | 1.165 N·m |
| M4 | 0.326 N·m | UNKNOWN | 0.653 N·m |

These are the Phase 1 estimates in [`actuator_power_sizing.md`](./actuator_power_sizing.md), not certified requirements or measured robot loads. Normal payload is 50 g, 75 g is the maximum design target, and 100 g is stress-test-only. The 2× figures are screening values only; no candidate is approved by comparing its stall value with them.

## 2. Candidate comparisons

`Fits envelope` below only compares published body dimensions with the CAD volume. A `NO` or `UNKNOWN` for any mandatory interface or performance gate prevents selection. Manufacturer tolerances and installed-part measurement are generally unavailable.

### M1 — base

| Candidate and source | Body / mass evidence | Travel evidence vs 180.0004° | Torque, speed, voltage/current evidence | Interface assessment | Decision |
|---|---|---|---|---|---|
| Hitec MD141SH | 30 × 10 × 29.5 mm; 26.7 g excluding horn | 320° programmable maximum. Symmetric arithmetic margin would be 69.9998° per side, but actual configuration and loaded travel are unverified. | 3.5–8.4 V; at 6 V: 0.559 N·m stall, 0.108 N·m peak-efficiency point, 0.13 s/60° no-load, 130 mA no-load / 2.0 A stall. No continuous/hold or loaded curve. PWM pulse 900–2100 μs; exact frequency and 3.3 V input threshold UNKNOWN. | Body is smaller than the opening, but its micro mounting-tab arrangement is not the four-hole 49.5 × 10 mm interface. Published 25T / Ø5 mm spline; exact horn and mount overlay unverified. | **NO QUALIFIED CANDIDATE** |
| DFRobot DSS-M15S SER0044 | Drawing indicates approximately 39.6 × 19.6 × 39.9 mm; mass and dimensional tolerances UNKNOWN. | Manufacturer lists 270° nominal travel with 500–2500 μs control. Arithmetic margin is 44.9998° per side only if usable travel is centered and fully available. | 4.8–7.0 V; 11.5 kgf·cm (1.128 N·m) at 6 V and 12 kgf·cm (1.177 N·m) at 7 V are locking/stall figures; loaded continuous behavior and no-load current UNKNOWN. Manufacturer page lists 1.4/1.76 A stall at 6/7 V. PWM 50–330 Hz; 3.3 V input threshold UNKNOWN. | Body may fit the body opening, but the Ø4.1 mm drawing hole callout is larger than the CAD's 3.5 mm cut, and a revision-specific mount/horn overlay is absent. | **NO QUALIFIED CANDIDATE** |
| Hitec DB950SW | 40.5 × 20 × 38.5 mm; 68 g excluding horn | 175° programmable maximum is 5.0004° short of the joint span. | 4.0–8.4 V; at 6 V: 3.923 N·m stall and 0.785 N·m peak-efficiency point; neither proves continuous torque. 0.17 s/60° no-load, 350 mA no-load / 5.0 A stall. PWM pulse 900–2100 μs; exact frequency and 3.3 V input threshold UNKNOWN. | Body fits the opening by dimensions, but it does not meet travel. Published 25T / Ø6 mm spline; exact horn and mount overlay are unverified. | **REJECT — travel** |
| Hitec HS-5070MH | 23.6 × 11.6 × 29 mm; 12.7 g | Manufacturer sheet indicates ±40° for a 400 μs pulse excursion (nominal 80° total); insufficient for 180.0004°. | 6.0–7.4 V; at 6/7.4 V: 0.304/0.373 N·m stall; 0.15/0.12 s per 60° no-load, 200/240 mA no-load / 1.0/1.3 A stall. Continuous/hold and loaded curve UNKNOWN. PWM frequency and 3.3 V input threshold UNKNOWN. | Body fits the opening; micro spline/horns do not establish the M1 mounting interface. | **REJECT — travel** |

### M2 — shoulder

| Candidate and source | Body / mass evidence | Travel evidence vs 139.9965° | Torque, speed, voltage/current evidence | Interface assessment | Decision |
|---|---|---|---|---|---|
| Hitec DB950SW | 40.5 × 20 × 38.5 mm; 68 g excluding horn. Its body fits the 40.75 × 20.75 × 60 mm cavity by dimensions. | 175° maximum; nominal symmetric arithmetic margin 17.50175° per side. Actual usable travel and endpoint margin under load are UNKNOWN. | 4.0–8.4 V; at 6 V: 3.923 N·m stall vs 2.998 N·m illustrative peak screen; 0.785 N·m peak-efficiency point is below the 1.425 N·m modeled static hold. 0.17 s/60° no-load, 350 mA no-load / 5.0 A stall. PWM pulse 900–2100 μs; frequency and 3.3 V input threshold UNKNOWN. No continuous/holding rating or loaded speed curve. | M2 CAD does not provide a verified standard flange retention pattern. Output-axis, horn, and restraint against servo reaction torque are UNKNOWN. | **NO QUALIFIED CANDIDATE** |
| Hitec MD845WP | 66 × 32 × 62.1 mm; 228.9 g excluding horn. | 320° programmable maximum; travel is not the limiting gate. | 3.5–8.4 V; at 6 V: 3.972 N·m stall, 0.794 N·m peak-efficiency point, 0.21 s/60° no-load, 1.25 A no-load / 7.0 A stall. Continuous hold and loaded-speed data UNKNOWN. PWM pulse 900–2100 μs; frequency and 3.3 V input threshold UNKNOWN. | Body exceeds the CAD cavity in all relevant dimensions. Published 15T / Ø8 mm output does not establish a horn or bearing-shaft coupling. | **REJECT — body fit** |
| DFRobot DSS-M15S SER0044 | Approximately 39.6 × 19.6 × 39.9 mm on manufacturer drawing; mass UNKNOWN. | 270° nominal; arithmetic margin 65.00175° per side if fully usable and centered. | 4.8–7.0 V; locking torque 1.128/1.177 N·m at 6/7 V is below both 1.425 N·m holding estimate and 1.499 N·m moving estimate. Manufacturer lists 1.4/1.76 A stall; no-load current and loaded speed UNKNOWN. PWM 50–330 Hz; pulse 500–2500 μs; 3.3 V input threshold UNKNOWN. | Could fit the body cavity by published nominal dimensions, but retention, shaft datum, horn, and load path are not established. Published 25T / 5.80 mm spline; exact horn part number is UNKNOWN. | **NO QUALIFIED CANDIDATE** |

### M3 — elbow

| Candidate and source | Body / mass evidence | Travel evidence vs 180.0004° | Torque, speed, voltage/current evidence | Interface assessment | Decision |
|---|---|---|---|---|---|
| DFRobot DSS-M15S SER0044 | Drawing indicates approximately 39.6 × 19.6 × 39.9 mm; mass UNKNOWN. Sorted body spans include 39.6 mm against a 38.25 mm cavity dimension (1.35 mm nominal excess); drawing datum/orientation is not sufficiently explicit to establish a valid fit. | 270° nominal; calculated margin 44.9998° per side is not physical endpoint evidence. | 4.8–7.0 V; manufacturer lists 11.5/12 kgf·cm (1.128/1.177 N·m) locking torque at 6/7 V, 0.18/0.16 s per 60° no-load, and 1.4/1.76 A stall; no-load current UNKNOWN. At 7 V stall exceeds 1.165 N·m screen by only 0.012 N·m; this is not loaded or sustained capability. PWM 50–330 Hz / 500–2500 μs; 3.3 V input threshold UNKNOWN. | Drawing pitch 49.5 × 10 mm is nominally similar to CAD, but Ø4.1 mm hole callout exceeds CAD's 3.5 mm hole cut. 25T / 5.80 mm spline is published, but exact compatible horn, 12 mm PCD adapter, 8 mm shaft coupling, shaft-axis height, and radial/axial load limits are UNKNOWN. | **NO QUALIFIED CANDIDATE** |
| DFRobot DSS-M15S DFR-SER0038 retailer listing | MGSL lists 54.5 × 20 × 47.5 mm; this would exceed the M3 envelope. Mass and exact relation to SER0044 UNKNOWN. | Retailer lists 270°; manufacturer-confirmed revision/configuration and usable travel UNKNOWN. | Retailer claims 4.8–7.2 V, 13.5/15 kgf·cm at 6/7 V, 0.18/0.16 s per 60°, 80/100 mA no-load, and 1.8/2.0 A stall; these conflict with SER0044's 11.5/12 kgf·cm and 1.4/1.76 A stall. Do not combine the SKUs or use seller figures as SER0044 data. | Listed dimensions exceed the M3 cavity, and no manufacturer drawing for this exact listing/SKU mapping was located. Horn, axis datum, and coupling remain UNKNOWN. | **REJECT AS LISTED / SKU UNVERIFIED** |
| Hitec DB950SW | 40.5 × 20 × 38.5 mm; 68 g excluding horn. Its 38.5 mm body dimension is 0.25 mm larger than the CAD's 38.25 mm pocket dimension. | 175° maximum, 5.0004° short before endpoint margin. | 4.0–8.4 V; at 6 V: 3.923 N·m stall, 0.785 N·m peak-efficiency point, 0.17 s/60° no-load, 350 mA no-load / 5.0 A stall. No continuous/loaded data. PWM pulse 900–2100 μs; frequency and 3.3 V input threshold UNKNOWN. | Published 25T / Ø6 mm spline; exact horn and mounting overlay unverified. | **REJECT — travel and body clearance** |
| Hitec MD141SH | 30 × 10 × 29.5 mm; 26.7 g excluding horn. | 320° programmable maximum. | 3.5–8.4 V; at 6 V: 0.559 N·m stall and 0.108 N·m peak-efficiency point, 0.13 s/60° no-load, 130 mA no-load / 2.0 A stall. No loaded/continuous data. PWM pulse 900–2100 μs; frequency and 3.3 V input threshold UNKNOWN. | Body fits dimensionally, but exact retaining holes, axis datum, horn, and 8 mm coupling are not verified. | **NO QUALIFIED CANDIDATE** |
| Hitec HS-7955TG | 40 × 20 × 37 mm; 65 g excluding horn. | 175° maximum, 5.0004° short before endpoint margin. | 3.5–8.4 V; at 6 V: 2.354 N·m stall, 0.471 N·m peak-efficiency point, 0.15 s/60° no-load, 300 mA no-load / 4.2 A stall. No loaded/continuous data. PWM pulse 900–2100 μs; frequency and 3.3 V input threshold UNKNOWN. | Body envelope is close by dimensions. Published 24T / Ø6 mm spline; horn, shaft adapter and exact mounting overlay are unverified. | **REJECT — travel** |
| Hitec MD845WP | 66 × 32 × 62.1 mm; 228.9 g excluding horn. | 320° programmable maximum. | 3.5–8.4 V; at 6 V: 3.972 N·m stall, 0.794 N·m peak-efficiency point, 0.21 s/60° no-load, 1.25 A no-load / 7.0 A stall. Peak-efficiency point is below the 1.165 N·m illustrative screen; continuous/loaded capability UNKNOWN. PWM pulse 900–2100 μs; frequency and 3.3 V input threshold UNKNOWN. | Exceeds the M3 envelope. Published 15T / Ø8 mm output does not prove compatible bearing-supported shaft coupling or horn. | **REJECT — body fit and M2 mass penalty** |

For the DSS-M15S, the drawing's near-matching nominal hole pitch is not a fit qualification: it does not establish that the exact holes, datum, shaft center/height, case outline, horn and adapter all coincide with unchanged CAD. The servo output spline must not be treated as the existing bearing-supported 8 mm joint shaft.

### M4 — gripper

| Candidate and source | Body / mass evidence | Travel evidence vs 45.0001° | Torque, speed, voltage/current evidence | Interface assessment | Decision |
|---|---|---|---|---|---|
| Hitec HS-5070MH | 23.6 × 11.6 × 29 mm; 12.7 g. Body length exceeds the actual 23.25 mm pocket by 0.35 mm. | Datasheet's ±40°/400 μs indicates nominal 80° total; centered arithmetic margin would be about 17.5° per side. Actual usable travel and linkage mapping UNKNOWN. | 6.0–7.4 V; at 6/7.4 V: 0.304/0.373 N·m stall. The 6 V stall is below 0.326 N·m modeled demand; both stall points are below the 0.653 N·m illustrative screen. No-load current 200/240 mA; stall current 1.0/1.3 A. Loaded speed/hold UNKNOWN. PWM frequency and 3.3 V input threshold UNKNOWN. | **Fails pocket by 0.35 mm** on the long body dimension. Manufacturer lists a 25-segment / 5 mm spline and MICRO23:M23-I / M23-X horn identifiers; fit to the existing linkage and mechanical finger coupling is unverified. | **REJECT — body fit and load evidence** |
| Hitec HS-5645MG | 40.8 × 20 × 37.8 mm; 60 g excluding horn. Exceeds the 23.25 × 12.75 × 30 mm pocket. | 175° maximum; nominal range exceeds the span but actual linkage endpoint margin is UNKNOWN. | 3.5–6.0 V; at 6 V: 1.187 N·m stall, 0.235 N·m peak-efficiency point below 0.326 N·m demand, 0.18 s/60° no-load, 300 mA no-load / 2.0 A stall. No continuous/holding or loaded-speed evidence. PWM pulse 900–2100 μs; frequency and 3.3 V input threshold UNKNOWN. | Body too large; published 24T / Ø6 mm output does not verify the gripper horn/coupler. | **REJECT — body fit and load evidence** |

No verified manufacturer-documented, physically fitting PWM servo with loaded holding performance was established for the unchanged M4 interface. A catalogue travel number does not demonstrate jaw travel, force, coupled-finger synchronization, or safe holding.

## 3. Other manufacturer and bus checks

Hitec, DFRobot, Savox, KST, and Feetech were included in the manufacturer-level search. Model-level official data available for Hitec and DFRobot are tabulated above. The Savox and KST manufacturer portals and Feetech manufacturer site did not yield an exact candidate for which this review could verify, together, the fixed-CAD body/mount drawing, usable travel, loaded/continuous performance, electrical input thresholds, and a compatible horn. This is a research limitation, not a claim that those manufacturers have no applicable products. No specific unverified model is promoted as an alternative.

ROBOTIS XH/XL packet-controlled bus models are out of scope: adopting them would change the fixed hobby-servo PWM architecture.

## 4. Travel, torque and mass calculations

Travel margin values in the tables are arithmetic catalogue screens only. For a centered usable total travel `T`, the theoretical margin on each side is `(T - required span) / 2`; it is valid only if that full travel is configured, usable without internal stop load, and correctly mapped. It does not replace physical calibration or endpoint clearance measurements. For the DSS SER0044 270° claim and the URDF 180.0004° span, this arithmetic is `(270 - 180.0004) / 2 = 44.9998°` per side.

Torque conversion uses `1 kgf·cm = 0.0980665 N·m`. Relevant conversions:

- DSS-M15S SER0044: 11.5/12 kgf·cm = 1.128/1.177 N·m at 6/7 V. These are locking/stall catalogue points, not sustained output.
- DFR-SER0038 retailer figures: 13.5/15 kgf·cm = 1.324/1.471 N·m. These belong only to that retailer listing until the exact manufacturer part/revision is confirmed.
- HS-5070MH: 3.1/3.8 kgf·cm = 0.304/0.373 N·m at 6/7.4 V.
- DB950SW: 40/8 kgf·cm = 3.923/0.785 N·m at 6 V for stall/peak-efficiency points respectively.

### M2 gravity sensitivity from a replacement M3 servo

Phase 1 assumed 65 g at the elbow position, with a 150 mm shoulder radius. For a replacement servo of published mass `m` grams, the first-order gravity sensitivity is:

```text
Δτ_M2 = (m - 65) / 1000 × 9.81 × 0.150
      = (m - 65) × 0.0014715 N·m
```

This assumes the bare servo is a point mass at the same radius. It excludes horns, adapters, mount, cable, center-of-mass changes, and inertia; it is not a revised robot load calculation.

| M3 candidate | Published bare-servo mass | Conditional M2 static-torque change vs 65 g assumption |
|---|---:|---:|
| Hitec MD141SH | 26.7 g | -0.05636 N·m |
| Hitec DB950SW | 68 g | +0.00441 N·m |
| Hitec HS-7955TG | 65 g | 0.00000 N·m |
| Hitec MD845WP | 228.9 g | +0.24118 N·m |
| DSS-M15S SER0044 | UNKNOWN | UNKNOWN |
| DFR-SER0038 retailer listing | UNKNOWN | UNKNOWN |

These conditional deltas are not candidate selections. No new validated mass or load evidence justifies changing the Phase 1 load report.

## 5. Electrical compatibility and system implications

The existing firmware uses four independent 50 Hz hobby-servo PWM channels and permits calibrated pulse bounds of 400–2600 μs. This does not establish a particular servo's input threshold, safe endpoint, or shared supply. Hitec sheets publish PWM control and model-specific pulse data; DFRobot SER0044 documents RC PWM at 50–330 Hz with 500–2500 μs. **None of the cited manufacturer evidence confirms a 3.3 V ESP32 PWM high-level threshold for the selected revision.**

DFRobot's published 0–3.3 V signal is an analog **feedback output**; it is not proof that its PWM input recognizes a 3.3 V high level. Each candidate also needs verified supply range under load, current/voltage-droop behavior, grounding/reference and signal sequencing. Stall current is only a locked-shaft catalogue point and is not an operating-current estimate. Do not size the servo rail from summed no-load or stall values.

For Hitec catalogue test points, published stall currents include 2.0 A (MD141SH at 6 V), 5.0 A (DB950SW at 6 V), 4.2 A (HS-7955TG at 6 V), 7.0 A (MD845WP at 6 V), and 2.0 A (HS-5645MG at 6 V). HS-5070MH lists 1.0 A at 6 V and 1.3 A at 7.4 V. DFRobot SER0044 lists 1.4 A at 6 V and 1.76 A at 7 V. These are not continuous or simultaneous system-demand ratings.

The cited Hitec sheets list an operating-temperature range of -20 to +60 °C (the HS-5070MH sheet qualifies the temperature as reference use only); they do not supply a duty-cycle limit or prove thermal performance at the robot's modeled loads. The cited DSS-M15S SER0044 material does not establish a usable temperature/duty rating or maximum permissible stall duration. Candidate-specific continuous/holding torque, loaded torque-speed/current behavior, and maximum stall duration remain **UNKNOWN**. No exact dimensional tolerances, output-axis loading limits, or manufacturer-confirmed mounting screw/thread details were established for the required installations.

## 6. India availability and purchase cost

An MGSL product page was observed for `DFR-SER0038` / DSS-M15S, with a displayed price of **₹1,479** and stock indication in the research snapshot. This is a retailer listing, not verified evidence that MGSL is an authorized DFRobot distributor or that the listed item is the same revision as manufacturer SKU SER0044. Its stated 13.5/15 kgf·cm torque and 54.5 × 20 × 47.5 mm dimensions conflict with the SER0044 manufacturer page/drawing. Treat the listing as identity-unverified and do not use it to qualify SER0044 or as an approved purchase quote.

No verified India supplier quote and availability were established for a qualified candidate in any axis. Therefore:

- **Qualified servo count:** 0 of 4.
- **Selected exact models:** none.
- **Purchase-approved items:** none.
- **Four-servo estimated purchase total:** **not calculable**. The ₹1,479 SER0038 listing is excluded because exact identity and supplier authorization are unverified; it cannot represent a selected four-servo set.

Do not treat search snippets or unrelated marketplace listings as genuine, authorized supply or current pricing. Obtain exact-SKU manufacturer confirmation and a dated quote from a verified supplier before procurement.

## 7. Final selection and blockers

| Axis | Final motor selection | Purchase-qualified? | Blocking evidence |
|---|---|---:|---|
| M1 base | **NO QUALIFIED CANDIDATE** | No | MD141SH travel/body lead lacks matching four-hole mount, horn, sustained torque/duty and measured endpoint; SER0044 interface and load evidence unresolved; other reviewed travel is insufficient. |
| M2 shoulder | **NO QUALIFIED CANDIDATE** | No | DB950SW body fits dimensionally but the CAD lacks verified retention, and continuous holding/load-speed evidence is absent; the only supported peak-efficiency point is below modeled static hold. |
| M3 elbow | **NO QUALIFIED CANDIDATE** | No | SER0044 has unresolved body/hole/datum, horn/8 mm coupling, mass and loaded/thermal performance. 175° Hitec models fail required range; MD845WP fails body fit and adds substantial M2 load. |
| M4 gripper | **NO QUALIFIED CANDIDATE** | No | HS-5070MH exceeds pocket length by 0.35 mm and lacks required sustained-load proof; HS-5645MG is too large and lacks loaded holding evidence. Linkage/horn/coupled-finger performance remains unverified. |

Required before selection or purchase:

1. Obtain manufacturer revision-specific drawings, dimensional tolerances, mounting-hole and screw details, output-axis datum, spline tolerances, exact compatible horn, and permissible radial/axial loading.
2. Obtain continuous/holding torque, loaded torque-speed and current curves, rated duty/thermal limits, maximum stall duration, and ESP32 3.3 V PWM input-high threshold; keep feedback-output and command-input specifications distinct.
3. Measure exact candidate dimensions, mass, shaft/horn, usable travel, pulse endpoints and repeatability on a physical sample. Verify endpoints have safe margin without driving internal stops.
4. Validate the existing M3 8 mm shaft/bearing load path, horn-to-shaft coupling and all-axis full-range mechanical/cable clearances without changing CAD.
5. Recalculate shoulder/elbow loads from measured assembled masses and centers of gravity; validate M4 grip/hold and mechanically coupled finger behavior.
6. Verify a genuine India supplier, exact SKU/revision, stock, price, warranty and return terms.

No physical tests were performed. The four-servo architecture, CAD/URDF, firmware protocol and manufacturing design remain unchanged. `fabrication_ready: false`.

## 8. Evidence sources

Manufacturer sources:

- [Hitec MD141SH specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD141SH_Specsheetv2.2_10-1729810631.pdf)
- [Hitec DB950SW specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/DB950SW_Specsheetv2.1_23D-1747751379.pdf)
- [Hitec HS-7955TG specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-7955TG_Specsheetv2.2_-1729887567.pdf)
- [Hitec MD845WP specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD845WP_Specsheetv2.2_10-1729813480.pdf)
- [Hitec HS-5645MG specification sheet and drawing](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-5645MG_Specsheetv2.2_-1729886570.pdf)
- [Hitec HS-5070MH manufacturer specification sheet and drawing](https://hitecrcd.co.jp/material/spec_sheet/servo/35070_HS-5070MH.pdf)
- [DFRobot DSS-M15S SER0044 product specifications](https://wiki.dfrobot.com/ser0044)
- [DFRobot SER0044 control and analog-feedback example](https://wiki.dfrobot.com/ser0044/docs/18058)
- [DFRobot SER0044 dimensional drawing](https://dfimg.dfrobot.com/wiki/17618/SER0044_dss-m15s-270-metal-servo-module_dimension_V1.0.pdf)
- [Savox manufacturer site](https://savox-servo.com/en/homepage)
- [KST manufacturer storefront](https://kstservos.com/)
- [Feetech manufacturer site](https://www.feetechrc.com/)

Supplier lead (not manufacturer evidence or purchase approval):

- [MGSL DFR-SER0038 DSS-M15S listing](https://mgsl.in/products/dfr-ser0038)

Project sources:

- [Phase 1 actuator sizing](./actuator_power_sizing.md)
- [Existing M3 alternatives review](./m3_servo_alternatives.md)
- [Current servo qualification record](./servo_qualification.md)
- [Robot URDF](../../robot/urdf/vision_x.urdf)
- [Robot actuator configuration](../../robot/config/robot.yaml)
- [ESP32 servo configuration](../../firmware/esp32/include/vision_x_config.h)
