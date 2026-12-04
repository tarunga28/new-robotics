# VISION-X Actuator Safety Specification (Part 11)

1. **Safe Startup**: Both ESP32 firmware and Python backend boot in `DISABLED` with 0-duty PWM output and `VISION_X_ALLOW_LIVE_HARDWARE=false`.
2. **Explicit Enable**: Requires valid GPIO/calibration profiles, completed `HELLO` handshake, released E-stop, no active fault, and explicit enable command.
3. **Latched Emergency Stop**: Software `EMERGENCY_STOP` (and external NC E-stop input on pin `34`) immediately latches `ESTOPPED`, rejects all movement commands, and requires explicit reset only after E-stop release. Software E-stop is **not** a substitute for an independent physical power-disconnect E-stop switch in hardware installations.
4. **Communication Watchdog**: If no valid protocol traffic arrives within `watchdog_timeout_ms` (default `1000 ms`) while `ENABLED`, the firmware latches `FAULTED` (`COMM_WATCHDOG_TIMEOUT`) and requires explicit recovery.
5. **No Fabricated Feedback**: Hobby servos lack closed-loop shaft encoders; the system strictly distinguishes commanded targets from independently measured physical positions.
