#!/usr/bin/env bash
# VISION-X Dashboard Production Build Script
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/dashboard"
npm ci
npx tsc --noEmit
npm run build
echo "VISION-X dashboard production build complete."
