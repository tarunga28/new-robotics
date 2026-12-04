# VISION-X Release Checklist (`v1.0.0-software`)

- [x] Parts 1–15 software modules implemented and integrated
- [x] 99/99 backend pytest tests passing (including native C++17 firmware & cross-language protocol parity)
- [x] Next.js 15 TypeScript check (`npx tsc --noEmit`) and production build (`npm run build`) passing
- [x] Default execution mode locked to `SIMULATION_ONLY` (`VISION_X_ALLOW_LIVE_HARDWARE=false`)
- [x] CI workflow (`.github/workflows/ci.yml`), setup scripts (`scripts/`), and systemd unit (`deploy/vision-x-backend.service`) created
- [ ] Physical ESP32 target compilation via PlatformIO/Arduino CLI (pending target toolchain)
- [ ] Physical Raspberry Pi 5, camera, 4-servo calibration, and hardware E-stop verification (pending physical hardware)
