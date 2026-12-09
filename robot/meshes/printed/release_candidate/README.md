# VISION-X prototype release candidate

**Mechanical status: PARTIAL PRINT RELEASE (fit-check samples only); complete robot assembly: BLOCKED. `fabrication_ready: false`.** This package contains only three `FIT_TEST_ONLY` samples. It contains no production-approved structural parts. Do not use these files as evidence of assembled fit or safety.

Included: `fit_test_only/electronics_tray.stl`, `fit_test_only/electronics_enclosure_lid.stl`, and `fit_test_only/protective_cover.stl`. These are non-load-bearing dimensional/fit samples only. The remaining 16 of the 19 current export identifiers are `NOT_APPROVED` and are listed in the manifest but intentionally not included as printable files.

All 19 native OpenSCAD exports and mesh inspections passed. The latest 375-pose solid-intersection test reports the value recorded in `manifest.json`; an additional denser discrete sampling run is recorded in the verification artifacts. These checks do not establish continuous swept clearance, physical strength, tolerance fit, or compatibility with unmeasured purchased hardware. CAD board, fastener and actuator interfaces remain physically unverified.

The original 22-name export inventory was consolidated to these 19 identifiers as recorded in `manifest.json`; this package retains all 19 current identifiers. Interface coupons are withheld until exact hardware dimensions and interfaces are selected, to avoid encoding guessed fits.

See `assembly_order.md`, `hardware_bom.md`, `component_dimensions.md`, and `inspection_checklist.md`.
