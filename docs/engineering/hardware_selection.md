# VISION-X Phase 2 — hardware selection and compatibility

**Status: engineering shortlist only; not purchase approval.** The current evidence does not qualify a complete four-servo set for the 50 g normal / 75 g design payload. Several essential measurements and manufacturer ratings are unavailable, and the existing CAD interfaces are explicitly provisional. Keep `fabrication_ready: false`. The 100 g case is not approved for operation.

## 1. Executive summary

- Preserve the existing four independent PWM servo architecture: M1 base, M2 shoulder, M3 elbow and M4 gripper. The right finger remains mechanically coupled to M4 with mimic multiplier `-1.0`; there is no fifth actuator and no PCA9685.
- No servo is selected for purchase. The Hitec catalogue candidates are useful for comparison but lack verified continuous/holding torque and loaded speed at the task duty. Physical fit, horns, splines and cable clearance are unresolved.
- HS-7955TG is rejected as a direct-drive elbow candidate: its 175° programmable travel is less than the URDF's 180.0004° span. MD845WP and ROBOTIS XH430-W350-T cover nominal range on paper, but do not qualify for the existing M3 interface; the MD845WP is substantially larger/heavier, and ROBOTIS uses packet-controlled bus signaling rather than the project's hobby-servo PWM command interface.
- Keep Pi logic power separate from servo power. Do not select a servo rail voltage, fuse, wire gauge, connector, contactor or supply current rating until the four servo models and measured current profiles are established. Software E-stop does not isolate motor power.
- Electronics and mechanical purchase costs in INR are left `TBD`: no dated, verifiable India supplier quote for the exact proposed configuration was established in this audit.

## 2. Existing architecture and evidence classes

| Item | Existing design / source | Evidence class and limitation |
|---|---|---|
| Compute/control | Raspberry Pi 5 (4 GB), ESP32 DevKit over USB serial; FastAPI/Python backend, Next.js dashboard, MuJoCo | Repository architecture; board revisions and as-built wiring not verified |
| Actuators | M1 base, M2 shoulder, M3 elbow, M4 gripper; exactly four independent servos | Repository configuration and URDF |
| Gripper | One M4 servo; right finger mechanically coupled to left with `-1.0` mimic multiplier | URDF/model data; mechanical linkage fit and force not physically verified |
| Payload | 50 g normal target; 75 g maximum design target; 100 g stress-test calculation only | Requirements, not measured capacity or certification |
| Arm dimensions | Upper arm 150 mm, forearm 130 mm; CAD cross-sections 35 × 35 mm and 30 × 30 mm | CAD/model dimensions; physical parts and COMs not weighed |
| Servo envelope | Standard: 40.5 × 20.5 × 38 mm, flange 54 mm, nominal hole spacing 49.5 × 10 mm, Ø3.2 mm holes. Gripper pocket: 23 × 12.5 × 22 mm, nominal 28 mm holes | Provisional CAD parameters, explicitly not measured against any selected servo |
| M3 interface | 20.25 mm provisional shaft-centre datum, 30 mm horn cavity, 12 mm horn bolt PCD, provisional stator holes | CAD placeholder only; no purchased horn/servo assembly verified |
| Electronics geometry | Pi model: 85 × 56 mm, 58 × 49 mm hole pitch; ESP32 board placeholder: 55 × 28 mm | CAD configuration; check exact board, connector edge, case and keep-outs |
| Fabrication | BOM has unspecified bought-part models/masses/prices; mechanical tolerances are assumptions | Not a released or purchase-ready BOM |
| Physical test data | None for installed servos, load, current, thermal performance, fit or safety circuit | Unknown; no physical-hardware claims are made |

URDF masses, inertias, effort and velocity limits are model inputs, not measured mass properties or motor ratings. Firmware rate/acceleration values are command limits, not demonstrated loaded capabilities.

## 3. Torque basis

Use the Phase 1 sizing report as the design envelope, not as a motor qualification. At the 75 g target, the reported instantaneous demand and illustrative 2× peak screen are:

| Servo | 75 g estimated demand before reserve | Illustrative 2× peak screen | Additional hold/force issue |
|---|---:|---:|---|
| M1 base | 0.124 N·m | 0.249 N·m | Yaw gravity torque is zero in the simplified model; bearing/cable drag and actual base inertia are unknown |
| M2 shoulder | 1.499 N·m | 2.998 N·m | 1.425 N·m modeled static hold before reserve; continuous thermal rating not known |
| M3 elbow | 0.583 N·m | 1.165 N·m | 0.566 N·m modeled static hold before reserve; continuous thermal rating not known |
| M4 gripper | 0.326 N·m | 0.653 N·m | Grip estimate assumes μ=0.40, 50 mm lever, 70% coupling efficiency, friction allowance and slip factor; none is measured |

Phase 1 uses horizontal-arm point-mass estimates, assumed 65 g M3 and 60 g M4 masses, and assumed friction/dynamic terms. These estimates may double-count or omit assembly mass. The 2× values are screening values, not verified safety factors for coupled motion, impact, hot torque or servo stall. Do not compare a servo's stall torque directly to these values as proof of adequacy. Obtain loaded torque-speed and continuous/holding/duty data or conduct controlled instrumented qualification. The 100 g calculation remains stress-only.

## 4. Servo candidate comparison

All torque values marked **stall** are locked-shaft catalogue values, not continuous torque. Hitec values below are the 6 V catalogue point reproduced with source URLs in the Phase 1 report. Any spec not stated is **UNKNOWN**, not inferred from a similar model.

| Axis / candidate | Voltage; torque; speed; current | Travel; body; mass | Assessment |
|---|---|---|---|
| **M1 — Hitec MD141SH** | 6 V performance test point; permitted input range UNKNOWN. 0.559 N·m stall; 0.13 s/60° no-load; 2.0 A stall, 0.13 A no-load. Loaded speed/current, continuous/holding torque, temperature and duty UNKNOWN. | Up to 320° programmable; 30 × 10 × 29.5 mm. Mass, mounting-hole pattern, shaft height, spline/horn UNKNOWN. | Stall exceeds the 0.249 N·m screen numerically, but does not establish duty/hold capability. Body is much smaller than the standard CAD pocket; no mounting or shaft compatibility evidence. Conditional comparison only. |
| **M1 alternate — ROBOTIS XL430-W250 (legacy model)** | 6.5–12 V, recommended 11.1 V; 1.4 N·m stall at 11.1 V; 57 rpm no-load at 11.1 V; 1.3 A stall at 11.1 V. Temperature −5 to +72 °C. Continuous torque, duty and loaded curve UNKNOWN. | Packet-controlled position, 360° range; 28.5 × 46.5 × 34 mm; 57.2 g. | Manufacturer e-Manual explicitly labels this listed version “Old” and “Discontinued”; do not source it as an alternative. New variant specifications are not established here. Digital-packet signaling is incompatible with the current hobby-servo PWM interface; its internal PWM mode is not proof of hobby-pulse input. |
| **M2 — Hitec DB950SW** | 4.0–8.4 V published input range; datasheet warns maximum voltage is for brief use; 6 V performance point. 3.923 N·m stall; 0.17 s/60° no-load; 5.0 A stall, 0.35 A no-load. Published peak-efficiency torque 0.785 N·m; not continuous. Loaded curve, sustained hold, temperature and duty UNKNOWN. | Up to 175° programmable; 40.5 × 20.5 × 38.5 mm; mass, exact hole/shaft/spline/horn data UNKNOWN here. | 175° exceeds modeled 139.9965° span, but the body is 0.5 mm taller than the provisional pocket before clearance/tolerance. Stall-only screen is not qualification; no hold/thermal proof. Do not purchase yet. |
| **M2 alternate — ROBOTIS XH430-W350-T** | Recommended 12 V, 10–14.8 V input; 3.4 N·m stall at 12 V; 30 rpm no-load at 12 V; 1.3 A stall at 12 V; standby 40 mA; −5 to +80 °C. Loaded curve, continuous torque and duty UNKNOWN. | 0–360° position mode; 28.5 × 46.5 × 34 mm; 82 g. Mounting/horn to this CAD UNKNOWN. | Catalogue stall number exceeds the 2.998 N·m screen by only 13.4%, not an operating margin. Packet bus control is incompatible with current PWM interface and fit is unverified. Not selected. |
| **M3 — Hitec HS-7955TG** | 6 V performance point; permitted input range UNKNOWN. 2.354 N·m stall; 0.15 s/60° no-load; 4.2 A stall, 0.30 A no-load. Published peak-efficiency torque 0.471 N·m; loaded curve, continuous hold, temperature and duty UNKNOWN. | Up to 175° programmable; nominal 40 × 20 × 37 mm; mass and exact shaft/spline/horn/mount details UNKNOWN here. | **Reject for direct-drive M3.** Travel is short of the URDF 180.0004° requirement, before endpoint margins. Do not change the URDF limit to make it fit. |
| **M3 — Hitec MD845WP** | 6 V performance point; permitted input range UNKNOWN. 3.972 N·m stall; 0.21 s/60° no-load; 7.0 A stall. Loaded curve, continuous/holding torque, temperature and duty UNKNOWN. | Up to 320° programmable; 66 × 32 × 62.1 mm; 228.9 g. | Range addresses catalogue travel only. At 228.9 g it is 163.9 g heavier than the Phase 1 assumed 65 g M3, adding up to approximately 0.241 N·m gravitational shoulder load if treated as a point mass at 150 mm (`0.1639 × 9.81 × 0.15`); actual orientation/COM differ. Does not fit standard provisional M3 envelope. Not selected. |
| **M3 alternate — ROBOTIS XH430-W350-T** | Same 10–14.8 V/12 V data and −5 to +80 °C rating as M2 alternate; 3.4 N·m stall, 1.3 A at 12 V and 30 rpm no-load. Loaded curve, continuous torque and duty UNKNOWN. | 360° position mode; 82 g; 28.5 × 46.5 × 34 mm. | Potential travel-range research lead only. Body orientation, output support and horn/mount have no verified M3 fit; packet control is incompatible with current PWM controller. Not selected. |
| **M4 — Hitec HS-5645MG** | 4.8–6.0 V published range; 6 V performance point. 1.187 N·m stall; 0.18 s/60° no-load; 2.0 A stall, 0.30 A no-load. Published peak-efficiency torque 0.235 N·m; holding torque, loaded speed, temperature and duty UNKNOWN. | Up to 175° programmable; 40.8 × 20 × 37.8 mm; mass and exact spline/horn data UNKNOWN here. | Travel covers modeled 45.0001° span as a catalogue screen, not proof of endpoint margin or grip force. Standard CAD body differs and gripper pocket is smaller. Linkage, coupled finger and hold need tests. Not selected. |
| **M4 alternate — ROBOTIS XL430-W250 (legacy model)** | Same discontinued-version data as M1 alternate. Continuous torque/loaded speed UNKNOWN. | 360° packet position; 57.2 g; 28.5 × 46.5 × 34 mm. | Not a purchase candidate: listed version is discontinued, no current replacement is verified, no compatible PWM path or confirmed gripper pocket/horn/linkage. |

### Datasheets and manufacturer references

- Hitec [MD141SH specification sheet](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD141SH_Specsheetv2.2_10-1729810631.pdf)
- Hitec [DB950SW specification sheet](https://www.hiteccs.com/public/uploads/data_sheet/DB950SW_Specsheetv2.1_23D-1747751379.pdf)
- Hitec [HS-7955TG specification sheet](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-7955TG_Specsheetv2.2_-1729887567.pdf)
- Hitec [MD845WP specification sheet](https://www.hiteccs.com/public/uploads/data_sheet/HCS_MD845WP_Specsheetv2.2_10-1729813480.pdf)
- Hitec [HS-5645MG product reference](https://www.hiteccs.com/actuators/product-details/HS-5645MG) and the [specification sheet referenced by Phase 1](https://www.hiteccs.com/public/uploads/data_sheet/HCS_HS-5645MG_Specsheetv2.2_-1729886570.pdf)
- ROBOTIS [XL430-W250 e-Manual](https://emanual.robotis.com/docs/en/dxl/x/xl430-w250/) (the listed legacy variant is marked discontinued) and [XH430-W350 e-Manual](https://emanual.robotis.com/docs/en/dxl/x/xh430-w350/)

The cited ROBOTIS pages publish rated stall points, not continuous output ratings. Hitec product-page availability and distributor stock/pricing are not confirmed by these citations. Confirm current revision-specific documents directly with each manufacturer before any purchase decision.

## 5. Physical CAD compatibility matrix

“Fail” means the stated requirement cannot be met as a direct-drive selection from the cited evidence. “Unknown” means a physical comparison has not been demonstrated; matching one dimension is not compatibility.

| Candidate | Provisional CAD body and mounting | Shaft/horn / cable / range / interference | Result |
|---|---|---|---|
| MD141SH (M1) | 30 × 10 × 29.5 mm vs standard 40.5 × 20.5 × 38 mm pocket; hole pattern and adapter absent | Shaft height, output spline/horn, cable exit and swept clearance UNKNOWN; 320° maximum does not prove a usable calibrated 180° with endpoint margins | **Unverified; not drop-in** |
| DB950SW (M2) | Catalog body height 38.5 mm vs 38 mm CAD nominal; no clearance, actual tolerances or hole-pattern match established | Horn spline, shaft height, cable exit, mount, load clearance and travel endpoints UNKNOWN | **Unverified; do not modify CAD to force fit** |
| HS-7955TG (M3) | Nominal body is near standard pocket; hole positions, shaft axis and provisional four-hole pattern not verified | 175° < 180.0004° URDF range | **Fail: travel; reject direct drive** |
| MD845WP (M3) | 66 × 32 × 62.1 mm vs 40.5 × 20.5 × 38 mm standard pocket | Mount, horn/shaft datum, elbow clearance and cable exit not verified; large mass has secondary M2 load | **Fail as drop-in; no selection** |
| XH430-W350-T (M2/M3 alternate) | 28.5 × 46.5 × 34 mm with different mounting geometry; orientation not resolved against provisional pocket | Packet bus, bracket and output interface, cable clearance and M3-axis fit need redesign/verification | **Not compatible with current controller; physical fit unknown** |
| HS-5645MG (M4) | 40.8 × 20 × 37.8 mm vs standard nominal; gripper servo pocket is 23 × 12.5 × 22 mm | Output spline, horn geometry, coupling ratio, pivot alignment, cable and full grasp sweep UNKNOWN | **Unverified; not drop-in** |
| XL430-W250 (legacy M1/M4 comparison) | 28.5 × 46.5 × 34 mm, 57.2 g; no matching board/mount/horn demonstrated | Listed legacy model is discontinued; packet control incompatible with existing PWM command path; actual adapter and axis fit unknown | **Not selected** |

The standard-servo pocket and M3 shaft/horn arrangement are placeholders, not approved interfaces. No exact candidate has verified body and flange dimensions, mounting-hole coordinates, shaft height/axis, spline and compatible horn, connector/cable clearance, output-load allowance and complete swept-volume clearance. Retain `fabrication_ready: false`; physical measurement and CAD assembly checks are prerequisites.

## 6. Electrical component and safety selection

### Power and signals

| Subsystem | Supported requirement / candidate | Selection status |
|---|---|---|
| Raspberry Pi 5 (4 GB) | Raspberry Pi recommends a 5 V, 5 A USB-C supply for Pi 5. The official 27 W supply is a suitable capacity class; this is supply capability, not measured board draw. Pi 5 USB peripheral limit is 1.6 A with a 5 A supply, otherwise 600 mA. | Use a genuine compliant Pi 5 5 V/5 A USB-C PSU as the compute supply; verify local mains plug, thermal conditions and peripheral budget. Do not use it as the servo supply. [Official Pi documentation](https://www.raspberrypi.com/documentation/computers/getting-started.html) |
| ESP32 DevKit | Candidate board identification: Espressif ESP32-DevKitC V4 with ESP32-WROOM-32E (`ESP32-DevKitC-32E`). Official guide says USB, 5 V/GND or 3V3/GND are mutually exclusive power paths; USB is both board power and USB-UART. | Board revision must be confirmed. Power via one documented path only; preserve USB serial to Pi. Do not connect its 3.3 V I/O to an unverified servo input. [Espressif board guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html) |
| Four servo motors | Phase 1 Hitec candidate stall-current sum at 6 V is 13.2 A (79.2 W at that single locked-rotor point); it is not normal operating current or a supply recommendation. Alternatives have different voltage/current requirements. | **No servo voltage or supply selected.** First select four compatible PWM servos; obtain operating and stall current curves; measure acceleration, simultaneous peak, droop, wire temperature and duty. Then size supply, distribution, fuses and connectors. |
| Logic/motor distribution | Separate protected logic and servo power; common signal reference as required by verified interfaces. Avoid power backfeed into unpowered boards. | Exact grounding topology, isolation/level shifting, branch structure and cable sizes require final servo and wiring selection. Never power servos from Pi GPIO, USB or ESP32. |
| Camera | Raspberry Pi Camera Module 3 is a plausible CSI option for Pi 5; no module version, lens/FOV, ribbon length, mass or mount is confirmed. The CAD has a placeholder 38 × 38 mm frame and 28 mm holes, not an identified module interface. | Candidate only; verify camera version, connector/ribbon path, module drawing, lens field of view, mass and a measured mount before purchase. [Manufacturer product brief](https://pip-assets.raspberrypi.com/categories/786-raspberry-pi-camera-module-3/documents/RP-008151-DS-1-camera-module-3-product-brief.pdf) |

The Phase 1 6 V / 16.5 A preliminary rail belongs only to its four provisional Hitec candidates and explicitly assumes 25% headroom over their summed stall points. It must **not** be carried forward as a selected rail: the M2/M3 candidates are not qualified and actual inrush, current limiting, duty and load curves are unknown.

### Protection and physical emergency stop

- Keep logic and motor-power distribution separately fused. Fuse selection must coordinate DC interrupt rating, time-current curve, supply fault current, wire ampacity, connector limits and servo stall/transient duration; no amperage is approved here.
- Select cable and connectors by verified current, voltage drop (including round-trip length), temperature, bend/flex and the weakest-rated termination. Protect wiring from moving joints, pinch points and sharp printed edges.
- Bond signal reference intentionally; do not rely on mechanical joints or USB shielding as the motor return. Prevent servo-rail transients from resetting Pi/ESP32 and prevent signals from back-powering a switched-off servo.
- Provide a normally-closed, manually-reset latching physical E-stop that independently opens a suitably DC-rated motor-power contactor or power switch. The contactor/switch must be rated for the selected rail voltage, continuous current and DC interruption/inrush; its coil/control path must fail safe. Do not automatically restart after reset.
- Keep the software E-stop as a supplementary command only. It does **not** physically isolate servo power. Power loss may let the arm/payload fall; provide a safe mechanical support or restraint and complete a risk assessment before energizing.

## 7. Mechanical hardware shortlist and weight status

The existing manufacturing BOM remains the source for current part classifications and is not changed. The separately proposed list in `proposed_hardware_bom.yaml` is a planning document, not a purchase order.

| Group | Proposed shortlist / evaluation | Mass and compatibility status |
|---|---|---|
| Electronics to purchase | Pi 5 (4 GB) existing architecture; compatible genuine 5 V/5 A USB-C supply; exact ESP32-DevKitC-32E only if confirmed against installed firmware; CSI Camera Module 3 variant after FOV/ribbon/mount check; later a selected servo rail supply, branch protection, DC-rated latching E-stop and contactor | Pi model and board masses not newly measured; exact PSU, camera and protection-device models/weights TBD. Do not select a servo PSU yet. |
| Metal/mechanical hardware | Correctly sized joint bearings; measured 8 mm shaft if retained; compatible metal servo horns; pivot/linkage fasteners and heat-set inserts; 20 × 20 mm camera-post profile and bracket; electronics mounting hardware | Existing CAD has 22 mm OD / 8 mm ID / 7 mm bearing placeholder and 8 mm shaft placeholder. Bearing type/clearance, shaft material/length, retention, horn interface, screw grade/length and profile wall/length all unverified. Mass and cost TBD. |
| Intended 3D-printed components | Existing base/turret, arm links, elbow housing/carrier, gripper, camera bracket and electronics enclosure designs | Not hardware to purchase. Do not print as production parts until physical interfaces and fabrication gate are cleared; no print candidate is certified here. |
| Awaiting measurement/verification | Every servo body/flange/hole/shaft/spline/horn; complete assembly mass and link COM; camera module/ribbon/mount; bearing and shaft; enclosure board-edge and USB/CSI clearances; servo rail and E-stop ratings | No physical assembly measurement has been made. Preserve unknowns rather than substituting nominal CAD placeholders. |

### Cost and mass reporting

- INR cost range: **TBD for every candidate**. No exact-model, current India supplier quote was validated during this audit; do not use marketplace search snippets or foreign MSRP as a credible local estimate.
- Servo masses: MD845WP 228.9 g, ROBOTIS XH430-W350-T 82 g and XL430-W250-T 57.2 g are manufacturer-published; MD141SH, DB950SW, HS-7955TG and HS-5645MG mass is UNKNOWN in the evidence collected for this report.
- Do not add estimated servo masses to URDF link masses until it is known whether those links already include motor mass. The Phase 1 M3/M4 assumed masses are calculation placeholders, not catalogue values for these candidates.
- Masses of the remaining electronics, cables, power hardware, bearings, shafts, horns, fasteners, printed parts and camera are **UNKNOWN** or dependent on an unselected part number. No aggregate robot mass is claimed.

## 8. Required measurements and qualification gates

1. Identify exact installed/desired board revisions and capture dimensional drawings, connector locations and mounting hole coordinates.
2. Measure each candidate servo body, flange and holes; shaft center/height, spline count/diameter, compatible horn, cable exit and allowed radial/axial output loading. Compare against CAD with manufacturing tolerances and full motion sweeps.
3. Measure printed links and assembled moving groups; weigh each part and locate each center of gravity. Resolve whether URDF inertials include servos, horns, fasteners and cables.
4. Require manufacturer or controlled test evidence for loaded torque-speed/current behavior, continuous/holding torque at temperature, duty limits, supply range, signal threshold, travel and endpoint margins. M3 needs a proven usable range above 180.0004° with nonzero endpoint margin, without changing URDF limits.
5. Measure actual acceleration, peak current, supply droop, branch/connector temperature and safe simultaneous motion. Test the selected grip linkage using real jaw geometry, pads, objects and worst-case friction; establish grip force without damaging payload.
6. Design electrical protection and latching power disconnect from measured/verified requirements; validate DC interruption, manual reset, no automatic restart, signal backfeed behavior and mechanical fall restraint.
7. Re-run collision, reachability, thermal, structural, wiring-clearance and physical assembly checks. Do not approve the 75 g rated target until the complete system is validated; 100 g remains stress-test-only.

## 9. Recommendation and readiness

**Recommended configuration:** retain the existing Pi 5 + USB-serial ESP32 + four hobby-servo PWM control architecture. Use a Pi-compliant 5 V/5 A supply for logic. Keep M1–M4 candidates open pending torque/thermal and physical qualification. Do not adopt DYNAMIXEL X-series as a direct alternative under the current controller: its digital-packet bus is not the existing hobby-servo pulse interface, regardless of the product page listing an internal PWM control mode. Do not redesign CAD around an unverified servo.

**Purchase readiness: NOT READY.** No complete four-servo set has passed torque, loaded-speed, continuous-duty, mounting, horn, range and wiring qualification. M3 is the clearest blocker: the standard-size candidate HS-7955TG fails travel; the range-capable MD845WP is too large/heavy for the current nominal interface; the ROBOTIS alternative is not controller-compatible and not physically qualified. M2 holding duty, all standard servo fits, M4 linkage force, actual parts masses, servo supply voltage/current, safety disconnect ratings and credible local prices remain open.

`fabrication_ready: false` remains required. No CAD, firmware, URDF, actuator-count or manufacturing-BOM change is part of this Phase 2 report. No hardware was purchased or physically tested.
