#!/usr/bin/env bash
# Run with a frozen three-repo work directory. Argument: fresh output folder.
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "$1")
mkdir -p "$out"
export PYTHONPATH="$study/probe"
export PYTHONDONTWRITEBYTECODE=1
export VR012_CAPTURE_DIR="$out/M08"
mkdir "$VR012_CAPTURE_DIR"
.venv/bin/python -B "$study/../VR-ENG-006/replay.py" "$PWD" "$out/M08-entry.json" --mode history
export VR012_CAPTURE_DIR="$out/M03"
mkdir "$VR012_CAPTURE_DIR"
.venv/bin/python -B "$study/../VR-ENG-007/nonempty.py" --work "$PWD" --plugin "$PWD/visureach" \
    --media "$PWD/bm01_occluded_swap.mp4" --out "$out/M03-entry.json"
