#!/usr/bin/env bash
# Run from the working directory created with setup.sh.
set -euo pipefail
study=$(realpath "$1")
arm=$2
scenario=$3
output=$(realpath -m "$4")
case "$arm" in baseline|candidate) ;; *) exit 2 ;; esac
export PYTHONDONTWRITEBYTECODE=1
.venv/bin/python "$study/replay_m01.py" --inputs inputs --plugin visureach/video_observer_offline060 \
    --ew "ew-$arm" --pl pl --out "$output" --case "$scenario"
