#!/usr/bin/env bash
# Reproduce from a fresh Linux working directory. Arguments: EWA checkout, fresh output directory.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-009"
bash "$study/../VR-ENG-008/setup.sh" "$archive"
bash "$study/capture.sh" "$out/capture"
.venv/bin/python -B "$study/residual.py" study "$out/capture" "$PWD/visureach" > "$out/residual-raw.json"
.venv/bin/python -B "$study/residual.py" summary "$out/residual-raw.json" > "$out/residual-summary.json"
.venv/bin/python -B "$study/check_outputs.py" "$out/capture" "$PWD/visureach" > "$out/output-checks.json"
