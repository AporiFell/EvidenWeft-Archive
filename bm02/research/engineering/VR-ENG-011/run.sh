#!/usr/bin/env bash
# Reproduce from an independent Linux directory. Arguments: EWA checkout and output directory.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-011"
archive_pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
candidate=25dc37a4e5670a0a7aab87b60cc8d3e4c93e6244
bash "$study/../VR-ENG-008/setup.sh" "$archive"
git -C "$archive" show "$archive_pin:bm02/01/EXPERIMENT_LOCK.json" > T02-lock.json
git -C "$archive" show "$archive_pin:bm02/01/observations/bm02_01_27_receipts_sanitized.json" > T02-receipt.json
git -C "$archive" show "$archive_pin:bm01/corpus/media/bm01_static_board.mp4" > M01.mp4
sha256sum -c "$study/inputs.sha256"
git -C visureach fetch origin "$candidate"
git -C visureach worktree add --detach "$PWD/vr011-candidate" "$candidate"
mkdir -p "$out"
replay() { .venv/bin/python -B "$study/replay.py" "$PWD" "$1" "$2" "$out/$3.json"; }
for mode in historical single; do
    replay visureach "$mode" "$mode-baseline-ab"
    replay vr011-candidate "$mode" "$mode-candidate-ab"
    replay vr011-candidate "$mode" "$mode-candidate-ba"
    replay visureach "$mode" "$mode-baseline-ba"
done
replay vr011-candidate partial partial-candidate
python3 -B "$study/verify.py" "$out" > "$out/summary.json"
