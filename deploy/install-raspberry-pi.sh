#!/usr/bin/env bash
set -euo pipefail

readonly install_root="/opt/vision-x"
readonly service_name="vision-x-backend.service"
readonly source_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

[[ "${EUID}" -eq 0 ]] || fail "Run with sudo: sudo bash deploy/install-raspberry-pi.sh"
[[ "$(uname -m)" == "aarch64" ]] || fail "This installer requires a genuine 64-bit ARM (aarch64) system."
[[ "${source_root}" == "${install_root}" ]] || fail "Clone this repository at ${install_root} before running the installer."

if [[ ! -r /etc/os-release ]]; then
  fail "Cannot identify the operating system."
fi
# shellcheck disable=SC1091
source /etc/os-release
[[ "${ID:-}" == "raspbian" || "${ID:-}" == "debian" ]] || fail "Use Raspberry Pi OS 64-bit (Bookworm)."
[[ "${VERSION_CODENAME:-}" == "bookworm" ]] || fail "This installer targets Raspberry Pi OS Bookworm."

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  build-essential \
  libegl1 \
  libgl1 \
  libglfw3 \
  libgles2 \
  libglib2.0-0 \
  libosmesa6 \
  python3.11 \
  python3.11-dev \
  python3.11-venv

command -v python3.11 >/dev/null || fail "Python 3.11 is required but was not installed."
[[ "$(python3.11 -c 'import platform; print(platform.machine())')" == "aarch64" ]] \
  || fail "Python 3.11 is not running natively on ARM64."
getent group dialout >/dev/null || fail "Required serial-access group 'dialout' is missing."
getent group video >/dev/null || fail "Required camera-access group 'video' is missing."

if ! getent group visionx >/dev/null; then
  groupadd --system visionx
fi
if ! id visionx >/dev/null 2>&1; then
  useradd --system --gid visionx --home-dir "${install_root}" --no-create-home \
    --shell /usr/sbin/nologin visionx
fi
usermod --append --groups dialout,video visionx

if [[ ! -e "${install_root}/.env" ]]; then
  install -o root -g visionx -m 0640 "${install_root}/.env.example" "${install_root}/.env"
else
  chown root:visionx "${install_root}/.env"
  chmod 0640 "${install_root}/.env"
fi

if [[ ! -x "${install_root}/.venv/bin/python" ]]; then
  python3.11 -m venv "${install_root}/.venv"
fi
"${install_root}/.venv/bin/python" -c \
  'import platform, sys; assert sys.version_info[:2] == (3, 11); assert platform.machine() == "aarch64"'
"${install_root}/.venv/bin/python" -m pip install --upgrade pip
"${install_root}/.venv/bin/python" -m pip install -r "${install_root}/backend/requirements.txt"

chown -R root:visionx "${install_root}/.venv" "${install_root}/backend" "${install_root}/robot"
chmod -R g+rX "${install_root}/.venv" "${install_root}/backend" "${install_root}/robot"
install -d -o visionx -g visionx -m 0750 "${install_root}/backend/data"
chown -R visionx:visionx "${install_root}/backend/data"
install -d -o visionx -g visionx -m 0750 "${install_root}/captures"
chown -R visionx:visionx "${install_root}/captures"
chown root:visionx "${install_root}/.env"
chmod 0640 "${install_root}/.env"

install -o root -g root -m 0644 \
  "${install_root}/deploy/vision-x-backend.service" \
  "/etc/systemd/system/${service_name}"
systemctl daemon-reload
systemctl enable "${service_name}"
if systemctl is-active --quiet "${service_name}"; then
  systemctl restart "${service_name}"
else
  systemctl start "${service_name}"
fi
systemctl --no-pager --full status "${service_name}"
