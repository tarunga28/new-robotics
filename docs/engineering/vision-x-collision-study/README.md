# VISION-X sampled collision investigation — preliminary, not a redesign

**Status: FAIL / UNVERIFIED.** No collision-free operating envelope, camera design, or fabrication readiness has been established. These are not physical measurements. The goal of this study was to test whether simply extending the current mast bridge could solve the reported layout conflicts before changing the mechanical design.

## Method and reproducibility

The 22 meshes were regenerated from the current `robot/cad` source using `@loumalouomega/openscad-wasm` 0.3.1 (Manifold backend). Each standalone source was rendered after replacing its `include <../config/print_dimensions.scad>` with the unchanged contents of that file. For the lid and mast segment exports, the final module invocation was replaced with the standalone module invocation, as in the CI wrappers. All 22 generated meshes were non-empty and Trimesh reported watertight; this is not equivalent to the full CI geometry validation. They are not asserted byte-identical to the native OpenSCAD CI artifacts. The artifact from run 47556771749 could not be downloaded from this sandbox.

The original STL set was passed to `scripts/validate_collision_clearance.py`, producing `baseline-375-poses.json`. It reports 167 detections, matching the user's run #52 count. The sampling is the exact URDF-limit 5 × 5 × 5 × 3 grid, with coupled -1 mimic. Locations are the detector's first intersection point, not penetration depth. `baseline-detection-locations.png` plots these locations; points are not swept envelopes and duplicate configurations overlap. The JSON retains every sampled configuration and detection location.

The current narrow phase can miss coplanar intersections, touch, and containment; a reported surface hit is not by itself a classification of physical interference. Whole-pair mating exclusions also remain unverified. There is no adaptive subdivision, continuous swept-volume proof, camera visibility model, or physical clearance/tolerance analysis. The following results are therefore preliminary **detections**, not confirmed interference or clearance. Do not use them to certify safe motion.

## Current arrangement

150 detections involve mast segments or camera bracket; 17 involve electronics. The full pair breakdown and all 167 records are in the baseline JSON. In particular, at base 0°, shoulder 70°, elbow 90°, gripper 0° the detector finds the gripper body against both electronics cases and fingers against the tray and Pi case. Thus moving the camera alone cannot remove all detections. At base 0°, shoulder -70°, elbow -90° the upper arm and elbow housing intersect the sampled mast surfaces. These are examples, not an exhaustive list of movements.

## Tested mast bridge variations — not mechanically qualified concepts

The lower and upper segment meshes were individually regenerated for each `CAM_MAST_BRIDGE_L` value below; no other CAD dimensions were changed. The camera bracket transform was recomputed using the same bridge value. Each was compared against the 10 moving components using the existing detector on the same 375-point grid and existing exclusions. Each `camera-bridge-...-detections.json` contains every detection for that experiment. All camera brackets retain rotation `[0, 35, 90]` degrees; bracket origin below is in world mm. All lower-mast base flange mounting-hole coordinates remain unchanged in the parametric source, but bolt fit, load, visibility, and structural integrity have **not** been verified. The fixed bridge crosses the working area and grows with the offset. Upper-mast attachment remains parametric, but its real assembly fit was not separately checked.

| Bridge mm | Camera origin X,Y,Z mm | Camera/arm detections | Lower-mast mesh extents X,Y,Z mm | Assessment |
|---:|---|---:|---|---|
| 24 (baseline) | -63, 0, 312 | 150 | 77, 110.05, 184 | Existing layout, detects collisions |
| 80 | -119, 0, 312 | 124 | 132.98, 110.05, 184 | Still intersects many sampled poses |
| 160 | -199, 0, 312 | 42 | 212.98, 110.05, 184 | Fits nominal 220 mm axis-aligned X bound, but still intersects; printability and support unverified |
| 240 | -279, 0, 312 | 14 | 292.98, 110.05, 184 | Exceeds nominal 220 mm printer X; intersections remain |
| 320 | -359, 0, 312 | 6 | 372.98, 110.05, 184 | Exceeds printer X; finger/lower-mast detections remain |
| 400 | -439, 0, 312 | 6 | 452.98, 110.05, 184 | Exceeds printer X; finger/lower-mast detections remain |

No option above qualifies as a mechanically feasible selected solution. Offset alone leaves the long mounting bridge in the workspace; larger offsets may worsen deflection and bolt loading and exceed the nominal build volume. The stated bracket rotation is not proof of camera optical-axis direction or visibility: the real camera module orientation, field of view, and target working area are unverified. An independently supported external mast, a redesigned segmented/stiffened mounting bridge, and a different enclosure/tray location are possible avenues, but require mounting, reachability, visibility, strength, and printability evaluation before selection.

## Next work required

Obtain the native CI meshes/report or reproduce native CI exports locally; classify every detected pair using robust solid/contact methods; replace broad mating exclusions with localized, justified interfaces. Establish continuous or conservatively bounded swept clearance, evaluate mounting structure and camera field of view, and redesign electronics and mast together. Preserve joint limits unless a separately justified and consistently implemented operating restriction is required. All physical hardware dimensions, FDM tolerances, load capacity, cable bends, camera visibility, and actual assembly remain unverified. `mechanical-validation.json` is the configuration-derived report (10 PASS, 6 UNVERIFIED, overall UNVERIFIED), not a physical fit test.
