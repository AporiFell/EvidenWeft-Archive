#!/usr/bin/env bash
# Run in the working directory prepared with setup.sh. Argument: fresh results directory.
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "$1")
mkdir -p "$out"
export PYTHONPATH="$study/probe"
export PYTHONDONTWRITEBYTECODE=1
export VR008_CAPTURE_DIR="$out/M08"
mkdir "$VR008_CAPTURE_DIR"
.venv/bin/python -B "$study/../VR-ENG-006/replay.py" "$PWD" "$out/M08-entry.json" --mode history
export VR008_CAPTURE_DIR="$out/M03"
mkdir "$VR008_CAPTURE_DIR"
.venv/bin/python -B "$study/../VR-ENG-007/nonempty.py" --work "$PWD" --plugin "$PWD/visureach" \
    --media "$PWD/bm01_occluded_swap.mp4" --out "$out/M03-entry.json"
