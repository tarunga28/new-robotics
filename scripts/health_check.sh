#!/usr/bin/env bash
# VISION-X Health Check Script
set -euo pipefail
API_URL="${1:-http://127.0.0.1:8000/api/v1/system/readiness}"
curl -fsS "$API_URL" | python3 -m json.tool
