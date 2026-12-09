# VISION-X Phase 2D — DSS-M15S manufacturer data inquiry

**Status: prepared, not sent.** This inquiry requests written specifications for the exact DFRobot DSS-M15S (SER0044) revision intended for evaluation. It does not imply purchase, compatibility, or physical qualification.

## Context for the manufacturer

VISION-X uses four independent hobby-servo PWM actuators controlled by an ESP32 DevKit; the M3 servo drives an elbow with a required URDF span of 180.0004°. The design payload is 50 g normal and 75 g maximum; 100 g is stress-test-only. Phase 1 estimates M3 output demand at 75 g as 0.583 N·m while moving and 0.566 N·m static hold. These are modeled screening values, not verified physical requirements. The proposed mechanical interface has a nominal 40.5 × 20.5 × 38.0 mm servo body envelope, 49.5 × 10.0 mm four-hole pattern, a bearing-supported 8 mm output shaft, 30 mm horn cavity, nominal 12 mm horn bolt PCD, and nominal 18.7 mm output reach. No CAD change is planned.

The DSS-M15S product material lists a 0–3.3 V feedback output. That is not evidence that the PWM command input recognizes 3.3 V logic-high. Please answer the PWM-input threshold question independently.

## Ready-to-send message

**To:** DFRobot technical support, through the official contact channel

**Subject:** Technical data request — DSS-M15S / SER0044 for instrumented elbow-servo evaluation

> Hello DFRobot Technical Support,
>
> We are evaluating the DSS-M15S (SER0044) for a low-payload robotic elbow using conventional RC servo PWM. Before selecting or testing a sample, we need manufacturer-confirmed data for the exact production revision. Please reply in writing and attach the current dimensional drawing, datasheet, and any applicable application notes. For each answer, please identify the applicable hardware revision and operating voltage.
>
> **Mass and mechanical datums**
>
> 1. What are the bare servo mass and the mass of each standard/included horn or accessory, excluding packaging? Please identify exactly what is included in each figure.
> 2. Please provide the complete three-dimensional body and flange dimensions, with named axes, tolerances, and datum references. Please resolve the product-page size string and identify which drawing dimensions are body dimensions versus flange/overall dimensions.
> 3. Please provide mounting-hole center coordinates relative to the servo body datums, hole diameters and tolerances, intended screw thread/size, head/washer clearances, and recommended screw engagement/length.
> 4. What are the output-shaft center coordinates and shaft height relative to the mounting face and body datums? Please include axial protrusion and any shoulder/retaining-feature dimensions.
> 5. Please provide the 25T spline standard/profile, major/minor or pitch dimensions as applicable, tolerances, and the exact compatible metal-horn product number(s). Include a horn drawing, mass, fastener specification, and any permitted horn offset.
> 6. What radial and axial loads are permitted at the output shaft/spline, and at what operating conditions? Is an external bearing required to carry linkage loads?
>
> **Performance and operating limits**
>
> 7. Please provide continuous torque and holding torque ratings, with test voltage, ambient temperature, permitted duty cycle, and thermal stabilization conditions. If these ratings are not established, please state that explicitly.
> 8. Please provide loaded torque-versus-speed and current curves (or tabulated data) at the available rated voltages, including data near 0.566 N·m hold and 0.583 N·m moving load if available. Identify whether current is measured at the servo terminals and specify test temperature.
> 9. What are the maximum allowable case/motor/gear temperatures, operating ambient range, thermal protection behavior, allowable continuous duty, and maximum permissible locked-rotor/stall duration? Please state the required cooling/rest interval after any overload.
>
> **PWM, travel and position performance**
>
> 10. What minimum PWM input-high voltage is guaranteed, and what are the input-low threshold, input current, and any input protection requirements? Specifically, is a 3.3 V logic-high PWM signal guaranteed across the rated operating-voltage and temperature range?
> 11. Please confirm the supported PWM frequency and pulse-width range for this hardware revision and provide the pulse-width-to-output-angle mapping, calibration procedure, tolerances, and direction convention.
> 12. Is the stated 270-degree travel configurable on every unit, or is it a nominal/mechanical maximum? Please state the guaranteed minimum usable travel, unit-to-unit variation, end-stop behavior, and whether the servo can be safely commanded through the full stated range under load.
> 13. Please provide endpoint accuracy/repeatability, backlash/deadband, hysteresis, and output-position behavior after power-up, power loss, and signal loss. Include test conditions and units.
>
> The existing elbow needs 180.0004 degrees of joint travel. We are considering a provisional measured-travel criterion of at least 190.0004 degrees to retain 5 degrees of endpoint margin at each end; this is a proposed project test criterion, not a DFRobot specification.
>
> Please distinguish guaranteed ratings from typical values, measured sample data, and estimates. Mark any unavailable item as not rated or unknown rather than extrapolating from a similar model. We will not infer 3.3 V PWM-input compatibility from the analog feedback-output voltage.
>
> Thank you,
>
> VISION-X Engineering

## Existing project references

- [M3 purchase-readiness investigation](m3_purchase_readiness.md) — current missing-data register and BLOCKED disposition.
- [M3 servo alternative screen](m3_servo_alternatives.md) — prior model comparisons and interface constraints.
- Official [DFRobot DSS-M15S product page](https://wiki.dfrobot.com/ser0044) and [manufacturer dimension drawing](https://dfimg.dfrobot.com/wiki/17618/SER0044_dss-m15s-270-metal-servo-module_dimension_V1.0.pdf).

Do not record an inquiry as sent until a human submits it through a verified official DFRobot contact channel and saves the response with its date and product revision.
