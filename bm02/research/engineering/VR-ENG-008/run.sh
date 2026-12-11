#!/usr/bin/env bash
# Run from a fresh Linux work directory. Arguments: EWA clone and fresh output directory.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-008"
bash "$study/setup.sh" "$archive"
bash "$study/capture.sh" "$out/capture"
.venv/bin/python -B "$study/layout.py" study "$out/capture" "$PWD/visureach" > "$out/layout-raw.json"
.venv/bin/python -B "$study/layout.py" summary "$out/layout-raw.json" > "$out/layout-summary.json"
.venv/bin/python -B "$study/check_outputs.py" "$out/capture" "$PWD/visureach" > "$out/output-checks.json"
