# VISION-X Raspberry Pi 5 (4GB) Deployment Guide

> **Note**: Deployment scripts have been authored for Raspberry Pi OS (64-bit Bookworm / Debian 12+) and are **unverified on physical Raspberry Pi 5 hardware** in this software-only sandbox.

## 1. Setup Steps
1. Run `bash scripts/setup_backend.sh` to create `.venv` and install `backend/requirements.txt`.
2. Run `bash scripts/setup_dashboard.sh` to typecheck and build `dashboard/`.
3. Copy `deploy/vision-x-backend.service` to `/etc/systemd/system/` (runs as non-root `visionx` with `SupplementaryGroups=dialout video` and `VISION_X_ALLOW_LIVE_HARDWARE=false`).
4. Flash `firmware/esp32/` to the ESP32 DevKit using PlatformIO (`pio run -t upload`).
5. Verify readiness with `bash scripts/health_check.sh`.

## 2. Safety Before Enabling Hardware
- Never enable `VISION_X_ALLOW_LIVE_HARDWARE=true` until physical servo calibration (`M1..M4`), joint limits, and an independent physical power-disconnect E-stop circuit have been verified.
