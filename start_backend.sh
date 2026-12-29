#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -f ".venv/bin/python" ]; then
    python3 -m venv .venv
    .venv/bin/python -m pip install --upgrade pip
    .venv/bin/pip install -r requirements.txt
else
    .venv/bin/python -c "import flask, flask_cors, pandas, openpyxl, requests, bs4" >/dev/null 2>&1 || .venv/bin/pip install -r requirements.txt
fi
.venv/bin/python bridge_server.py
