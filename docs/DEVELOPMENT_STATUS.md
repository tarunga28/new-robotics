# VISION-X Development Status

This document tracks progress across all 15 planned parts of the VISION-X project.

## Repository Baseline Note

- **Previously Completed Work in This Checkout**: None. The repository started from `3666593 Initial commit` containing only a placeholder `README.md`.
- **Newly Verified Work**: Tracked below as each part passes its acceptance criteria.

## 15-Part Roadmap

| Part | Name | Status | Notes |
| --- | --- | --- | --- |
| Part 1 | Complete Project Foundation | Completed | Verified: 7/7 pytest passing, uvicorn `/api/v1/health` & `/docs` HTTP 200, Next.js production build passing, ESP32 serial foundation & robot config created |
| Part 2 | Robot Mechanical Model and URDF | Completed | Verified: `robot/urdf/vision_x.urdf` + `backend/app/robot/` loader/validator + `/api/v1/robot/{info,joints,validate}` endpoints, 23/23 pytest passing |
| Part 3 | Forward Kinematics | Completed | Verified: `backend/app/kinematics/` engine + `/api/v1/kinematics/{info,forward,forward/all-links}` + `dashboard/src/lib/kinematics.ts`, 39/39 pytest passing, Next.js build passing |
| Part 4 | Inverse Kinematics | Completed | Verified: Adaptive DLS solver (`backend/app/kinematics/inverse_kinematics.py`) + `/api/v1/kinematics/inverse/{info,check,solve-multiple}` + `/api/v1/kinematics/inverse`, 3/3 dedicated IK tests + 55/55 full suite passing |
| Part 5 | Joint Movement and Trajectory Planning | Completed | Verified: `backend/app/motion/` (cubic, quintic, trapezoidal, S-curve, blending, retiming, sampling, validation) + `/api/v1/motion/*` + `dashboard/src/lib/motion.ts`, 52/52 pytest passing, Next.js build passing |
| Part 6 | MuJoCo Robot Simulation | Completed | Verified: `robot/mujoco/vision_x.xml` + `backend/app/simulation/` + `/api/v1/simulation/*` + `dashboard/src/lib/simulation.ts`, 60/60 pytest passing, FK-vs-MuJoCo error < 1mm, Next.js build passing |
| Part 7 | Camera Integration and Image Capture | Completed | Verified: `backend/app/vision/` (5 adapters, bounded capture, OpenCV utils, safe storage) + `/api/v1/vision/*` + `dashboard/src/lib/vision.ts`, 66/66 pytest passing, Next.js build passing |
| Part 8 | Object Detection Using OpenCV | Completed | Verified: `backend/app/vision/detection/` (HSV colour + contour + shape + annotation) + `/api/v1/vision/detection/*` + `dashboard/src/lib/detection.ts`, 71/71 pytest passing, Next.js build passing |
| Part 9 | Camera Calibration and Pixel-to-World Coordinate Transformation | Completed | Verified: `backend/app/vision/calibration/` (intrinsic, undistortion, RANSAC homography, pixel↔world, validation, JSON storage) + `/api/v1/vision/calibration/*` & `/api/v1/vision/coordinates/*` + `dashboard/src/lib/calibration.ts`, 76/76 pytest passing (incl. Part 8→9→4→3 integration), Next.js build passing |
| Part 10 | Pi-to-ESP32 Serial Communication Protocol | Completed | Verified: `backend/app/communication/` (COBS, CRC-16/CCITT-FALSE, bounded StreamParser, SequenceManager, ACK/retries, PySerial & SimulatorTransport) + `firmware/esp32/include/vision_x_protocol.h` + `/api/v1/communication/*` + `dashboard/src/lib/communication.ts`, 84/84 pytest passing (incl. `g++` Python↔C++ cross-language test), Next.js build passing |
| Part 11 | ESP32 Firmware and Four-Servo Control | Completed (Software/Native C++ Verified; ESP32 Target & Physical Hardware Pending) | Verified: `firmware/esp32/{include,src}/*` + `backend/app/actuators/*` + `/api/v1/actuators/*` + `dashboard/src/lib/actuators.ts`, 88/88 pytest passing (incl. `g++` native C++ servo/safety tests & Part 4→5→11→10 integration), Next.js build passing |
| Part 12 | Motor Calibration, Movement Limits & E-Stop Verification | Completed (Software/Native C++ Verified; Physical Calibration & E-Stop Unverified) | Verified: `backend/app/actuators/{calibration,safety}/*` + `firmware/esp32/include/vision_x_calibration.h` + `/api/v1/actuators/{calibration,movement,safety}/*` + `dashboard/src/lib/calibration_safety.ts`, 93/93 pytest passing, Next.js build passing |
| Part 13 | Automatic Pick-and-Place Algorithm | Completed (Simulation-Verified; Physical Execution Disabled by Default) | Verified: `backend/app/pick_place/*` + `/api/v1/pick-place/*` + `dashboard/src/lib/pick_place.ts`, 97/97 pytest passing (incl. full Part 8→9→13→4→5→12→6 MuJoCo integration), Next.js build passing |
| Part 14 | Next.js Robotics Dashboard | Completed | Verified: `dashboard/src/lib/api/client.ts`, `dashboard/src/components/DashboardShell.tsx`, `dashboard/src/app/{page,layout,globals.css}`, 13-section live FastAPI dashboard, `npx tsc --noEmit && npm run build` passing (`2.7s`), 97/97 backend pytest passing |
| Part 15 | Final System Integration, Testing & Deployment | Completed (SOFTWARE COMPLETE; Physical Hardware & ESP32 Target Build Pending) | Verified: `backend/app/system/*`, `/api/v1/system/*`, `scripts/*`, `deploy/vision-x-backend.service`, `.github/workflows/ci.yml`, 99/99 pytest passing, Next.js build passing |
| 3D-Print Update | Parametric 3D-Printable Mechanical & CAD Update (Not Part 16) | Completed (CAD Source & Validation Ready; Fabrication Pending Physical Measurements) | `robot/cad/*`, `robot/config/{3d_printing,manufacturing_bom}.yaml`, `scripts/{validate_3d_print_design,export_cad_stl}.py`, 105/105 pytest passing |

## Current Software and Elbow CAD Verification (2026-12-09)

This snapshot supersedes the older test counts above for the current local checkout. It does not imply remote CI ran for unpushed changes.

- Backend, API, simulation, protocol and firmware regression: the recorded clean Python 3.11 validation run reported **152 passed, 0 failed, 3 warnings** with MSYS2 UCRT64 GCC 16.2.0. A repeat on this Windows workstation, including with a workspace-local `--basetemp`, reported 149 passed and 3 native C++17 compilation test failures; local `g++` exited 1 with no stdout or stderr. Treat native C++ parity as unverified on this workstation until GitHub Ubuntu CI confirms it.
- Dashboard: `npm run lint`, `npx tsc --noEmit`, and `npm run build` passed on Next.js 16.5.1; `npm audit --audit-level=moderate` reports zero vulnerabilities after updating the vulnerable Next.js/PostCSS chain.
- Optional Streamlit companion: Streamlit 1.68.0 installed in the existing virtual environment; its standalone smoke test passed (1 test), and `AppTest` rendered all four tabs without exceptions. It requires the FastAPI backend for live data and sends pick-and-place requests only to the simulation endpoint.
- Task history now uses a bounded SQLite store (`DATABASE_PATH`, default `backend/data/vision_x.sqlite3`); API failures return a structured service-unavailable response. Hardware interface metadata is loaded from `robot/config/3d_printing.yaml`; physical measurement state remains explicitly `UNKNOWN` until measured.
- CAD source audit: all 18 SCAD files passed static checks. Native OpenSCAD 2021.01 exported and Trimesh validated all 19 targets in `artifacts/cad_verification/elbow_geometry_validation_2026-12-09` (19/19 watertight, single-body meshes). Updated assembly, elbow-exploded and gripper previews were rendered. The print-design audit reports `valid: true`, `fabrication_ready: false`, and no exports in the production STL root.
- Mechanical interface audit: 17 interfaces, 9 pass, 8 unverified, 0 fail; overall CAD fit status remains `UNVERIFIED`.
- Elbow collision starting point: **1,125 positive-volume events across 375 poses** in upper-arm/elbow-housing, upper-arm/forearm and elbow-housing/forearm. After the parametric joint revision, the default 375-pose grid reports **0 penetrations, 619 contact records, 0 invalid/indeterminate pairs and 0 limit violations**. A denser 1,715-pose grid (7 values each for base/shoulder/elbow and 5 for M4, with mimic -1.0) reports **0 penetrations, 2,474 contact records, 0 invalid/indeterminate pairs and 0 limit violations**. These are discrete samples, not a continuous swept-volume proof. Reports: `artifacts/cad_verification/collision_after_elbow_design.json` and `collision_intermediate_motion.json`.
- The separately preserved diagnostic baseline in `docs/engineering/vision-x-collision-study/current_collision_baseline.json` remains `FAIL_UNRESOLVED` with 1,875 penetration events across 375 poses. It is explicitly retained as diagnostic evidence, not a fresh post-revision validation; do not conflate it with the post-revision collision reports above.
- Shoulder clevis nominal bearing ligament is 4.925 mm; the elbow carrier's nominal radial wall outside the retention groove is 4.2 mm. These are geometric calculations only. Structural load capacity, material strength, purchased servo/horn/bearing/retaining-ring fit and physical motion remain unverified. The prototype release folder contains only three `FIT_TEST_ONLY` parts; 0 parts are approved as production candidates. `fabrication_ready: false` remains required.
- The current native assembly preview bounds are 360.619 × 602.600 × 510.898 mm (36.062 × 60.260 × 51.090 cm), including the configured camera stand and electronics enclosure in the demonstration pose; this is not the swept envelope or a measured physical assembly.
- No ESP32 target build or physical hardware validation is represented by these native/software checks.
- Clean setup check: a temporary Python 3.11 environment installed `backend/requirements-dev.txt` plus the optional Streamlit requirements and passed the then-current 151 backend tests; its Streamlit smoke test also passed. The earlier recorded follow-up run passed 152 tests; the latest local rerun status is recorded in the first bullet. A separate clean dashboard copy passed `npm ci`, lint, TypeScript, and production build; the initial locked Next.js 15 dependency audit surfaced two advisories and was updated/tested at Next.js 16.5.1 with zero remaining advisories.


## Latest Hosted Verification (2026-12-09)

This section supersedes the older local-only verification notes above for the published branch at commit 20d916164bd47fb34dabe782c6563981b193a781. Subsequent documentation/API-description commits do not change test or CAD behavior; their CI reruns are tracked on PR #15.

- GitHub Actions run [48361408698](https://github.com/tarunga28/new-robotics/actions/runs/48361408698) completed successfully: **5/5 jobs passed**.
- Backend/C++17 suite: **157 passed, 3 warnings**. The live PostgreSQL integration test ran against the workflow's isolated PostgreSQL 16 service and passed, including newest-first retention and reopen/persistence behavior.
- ESP32: PlatformIO esp32dev target build passed in GitHub Actions. This is a compile/build check, not a physical ESP32 or servo test.
- Raspberry Pi software compatibility: the ubuntu-24.04-arm runner reported aarch64 with Python 3.11.18. Backend dependencies, MuJoCo model loading, OpenCV/psycopg/pyserial imports, URDF/MJCF loading, four-actuator configuration, safety-disabled startup, and FastAPI health startup passed. The installer has passed shell syntax validation but has not been executed on a physical Raspberry Pi 5.
- Dashboard: Streamlit smoke test, lint, TypeScript, and Next.js production build passed in CI.
- CAD: 19/19 current STL targets exported and passed mesh inspection. The hosted default collision grid evaluated 375 poses with **0 penetrations**, 619 contact records, no invalid meshes and no joint-limit violations. A separate denser 1,715-pose report records 0 penetrations and 2,474 contacts; discrete sampling is not continuous swept-volume proof.
- Mechanical interfaces remain **17 total: 9 pass, 8 unverified, 0 fail**. Only three parts are marked FIT_TEST_ONLY; there are **zero production print candidates**. Structural strength, measured hardware compatibility, physical motion and load testing remain unverified. Keep fabrication_ready false.
- The legacy 1,875-event collision report is retained as diagnostic baseline evidence and must not be represented as the current post-redesign sampled result.
