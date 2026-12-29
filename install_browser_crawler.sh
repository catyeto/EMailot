#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
[ -f ".venv/bin/python" ] || python3 -m venv .venv
.venv/bin/pip install playwright
.venv/bin/python -m playwright install chromium
echo "[DONE] Playwright installed. Restart ./start_backend.sh to enable browser login crawler."
