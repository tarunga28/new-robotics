# Raspberry Pi 5 (64-bit) backend deployment

This procedure targets Raspberry Pi OS 64-bit Bookworm, Python 3.11, and a real
ARM64 Raspberry Pi. The GitHub ARM64 CI job validates Linux package/runtime
compatibility; it does not simulate camera, USB serial, GPIO, or physical robot
behavior.

## Requirements and service layout

- The systemd unit runs as the unprivileged `visionx` user and primary group.
- `visionx` is added to `dialout` for USB serial and `video` for V4L2 camera
  device access. Re-log in or restart the service after group changes.
- The repository is installed at `/opt/vision-x`; its virtual environment is
  `/opt/vision-x/.venv`, and the service runs from `/opt/vision-x/backend`.
- The optional systemd environment file is `/opt/vision-x/.env`. The installer
  creates it from `.env.example` only when absent and does not replace an
  existing file. It is kept mode `0640`, owned by `root:visionx`.
- SQLite task history is stored under `backend/data/` by default. Keep any
  PostgreSQL URL or other credentials in `.env`, never in Git.
- The service binds to `0.0.0.0:8000`, restarts after failures with a five
  second delay, and allows fifteen seconds for graceful shutdown. Restrict
  access to a trusted LAN/firewall or place it behind an authenticated TLS
  reverse proxy; do not expose this port directly to the public internet.
- Live actuator execution remains disabled (`VISION_X_ALLOW_LIVE_HARDWARE`
  defaults to `false`). The installer does not enable it and does not issue
  physical actuator commands.

## Installation

Flash Raspberry Pi OS 64-bit Bookworm, enable SSH as appropriate, connect the
Pi to a trusted network, and sign in with an administrator account. Check the
system before installing:

```bash
uname -m
python3.11 --version
```

The first command must print `aarch64`; Python must be 3.11.x. Install the
existing PR branch directly at the path expected by the service:

```bash
sudo git clone --branch codex/vision-x-production-redesign \
  https://github.com/tarunga28/new-robotics.git /opt/vision-x
cd /opt/vision-x
sudo bash deploy/install-raspberry-pi.sh
```

The installer checks for Raspberry Pi OS/Debian Bookworm and native ARM64
Python 3.11, installs only required OS libraries and backend Python
dependencies, creates the restricted service account and virtual environment,
preserves an existing `.env`, installs the systemd unit, and starts the
service. It does not run `apt upgrade`, overwrite `.env`, alter CAD/URDF files,
or enable live actuator execution.

Edit configuration with root-only access; preserve the hardware-disable
default and do not paste credentials into shell history:

```bash
sudoedit /opt/vision-x/.env
```

For a USB UVC camera, connect it and inspect `/dev/video*`; the service user is
in the `video` group. A USB ESP32 serial adapter should appear as
`/dev/ttyUSB*` or `/dev/ttyACM*`; the `dialout` group grants device access.
The application camera source defaults to `test`, so configure a supported
camera source explicitly when ready. Hardware access permissions do not
enable physical actuator execution.

## Verify and operate

```bash
sudo systemctl status vision-x-backend.service
sudo journalctl -u vision-x-backend.service -n 100 --no-pager
curl --fail http://127.0.0.1:8000/api/v1/health
```

After updating code or configuration:

```bash
cd /opt/vision-x
sudo git pull --ff-only origin codex/vision-x-production-redesign
sudo bash deploy/install-raspberry-pi.sh
```

The installer is safe to rerun: it preserves `.env`, recreates neither the
repository nor the task-history database, and restarts the service after
updating dependencies and the unit. Do not treat successful Linux CI or API
health as evidence of physical hardware validation.
