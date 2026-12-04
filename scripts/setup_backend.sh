#!/usr/bin/env bash
# VISION-X Backend Setup Script (Raspberry Pi 5 / Linux)
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 -m venv "$ROOT_DIR/.venv"
"$ROOT_DIR/.venv/bin/pip" install --upgrade pip
"$ROOT_DIR/.venv/bin/pip" install -r "$ROOT_DIR/backend/requirements.txt"
echo "VISION-X backend environment ready at $ROOT_DIR/.venv"
