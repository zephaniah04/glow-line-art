#!/usr/bin/env bash
# One-shot setup: Python venv + analysis dependencies + environment check.
#   bash setup.sh            # then:  source .venv/bin/activate && python tools/selftest.py
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
command -v ffmpeg >/dev/null || { echo "ffmpeg not found: apt install ffmpeg | brew install ffmpeg"; exit 1; }
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python tools/doctor.py
echo
echo "Next:  source .venv/bin/activate && python tools/selftest.py     # proves every tool against known ground truth (~2 min)"
