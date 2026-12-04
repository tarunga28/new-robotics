# VISION-X Next.js Robotics Dashboard Architecture (Part 14)

## 1. Overview
`dashboard/` is a Next.js 15 App Router + React 19 + TypeScript dark-graphite robotics control dashboard connected directly to the VISION-X FastAPI backend (`NEXT_PUBLIC_API_BASE_URL`, default `http://localhost:8000/api/v1`).

## 2. Architecture
- `src/lib/api/client.ts`: Central typed HTTP client (`apiGet`, `apiPost`) with `AbortController` timeouts and structured `ApiError` handling (never fabricates data).
- `src/components/DashboardShell.tsx`: Responsive collapsible sidebar with all 13 navigation sections (`Overview`, `Camera & Vision`, `Object Detection`, `Calibration`, `Robot Model`, `Kinematics`, `Motion Planning`, `Simulation`, `Pick & Place`, `Actuators (M1–M4)`, `Communication`, `Diagnostics`, `Settings`), live status header (`MODE: SIMULATION ONLY`), and interactive backend actions.
- `src/app/globals.css`: Dark graphite technical design system with accessible focus indicators and responsive mobile/tablet/desktop breakpoints.

## 3. Safety Guarantees
- Displays `MODE: SIMULATION ONLY` by default; never activates motors on page load.
- Distinguishes simulated transport (`simulated (connected)`) from real hardware connections (`hardware_connected`).
- Surfaces latched emergency-stop state (`E-STOP LATCHED`) directly from `/api/v1/actuators/safety/status`.
