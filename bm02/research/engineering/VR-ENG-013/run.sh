#!/usr/bin/env bash
# Reproduce from a fresh Linux work directory. Pass archive checkout and result directory.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-013"
revision=49e633c382dde1b700d3703f43f63d636888c20d
bash "$study/../VR-ENG-008/setup.sh" "$archive"
git -C ew-baseline fetch origin "$revision"
git -C ew-baseline worktree add --detach "$PWD/ew-window-trial" "$revision"
for arm in baseline candidate; do
    mkdir "$arm-arm"
    for input in inputs pl .venv receipts-t08.json visureach; do ln -s "$PWD/$input" "$arm-arm/$input"; done
    cp M08.mp4 "$arm-arm/M08.mp4"
    cp bm01_occluded_swap.mp4 "$arm-arm/bm01_occluded_swap.mp4"
done
ln -s "$PWD/ew-baseline" baseline-arm/ew-baseline
ln -s "$PWD/ew-window-trial" candidate-arm/ew-baseline
mkdir -p "$out"
for result in baseline-ab candidate-ab candidate-ba baseline-ba; do
    workers=1
    if [[ $result == candidate-* ]]; then workers=2; fi
    EVIDENWEFT_D5_WINDOW_WORKERS=$workers .venv/bin/python -B "$study/../VR-ENG-006/replay.py" \
        "$PWD/${result%-*}-arm" "$out/$result.json" --mode history
done
bash "$study/controls.sh" "$out"
