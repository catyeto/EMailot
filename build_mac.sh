#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
[ -f ".venv/bin/python" ] || python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pyinstaller
.venv/bin/pyinstaller --noconfirm --windowed --name "YouDianDuo" --add-data "static:static" bridge_server.py
echo "[DONE] dist/YouDianDuo.app"
