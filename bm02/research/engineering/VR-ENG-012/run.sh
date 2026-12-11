#!/usr/bin/env bash
# Run in a new Linux work directory. Arguments: EWA checkout and fresh output folder.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-012"
bash "$study/../VR-ENG-008/setup.sh" "$archive"
bash "$study/capture.sh" "$out/capture"
.venv/bin/python -B "$study/measure.py" capture-check "$out/capture" > "$out/capture-check.json"
.venv/bin/python -B "$study/measure.py" study "$out/capture" > "$out/graph-raw.json"
.venv/bin/python -B "$study/measure.py" summary "$out/graph-raw.json" > "$out/graph-summary.json"
.venv/bin/python -B "$study/controls.py" > "$out/controls.json"
