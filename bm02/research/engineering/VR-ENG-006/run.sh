#!/usr/bin/env bash
# Run in a fresh Linux working directory with an EWA research checkout.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-006"
prior="$study/../VR-ENG-003/setup.sh"
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
bash "$prior" "$archive"
mkdir -p "$out"
git -C "$archive" show "$pin:bm01/corpus/media/bm01_long_monitor.mp4" > M08.mp4
git -C "$archive" show "$pin:bm02/07/observations/bm02_07_9_receipts_sanitized.json" > receipts-t08.json
export PYTHONDONTWRITEBYTECODE=1
for mode in history cold foreground; do
    .venv/bin/python -B "$study/replay.py" "$PWD" "$out/$mode-a.json" --mode "$mode"
done
for mode in foreground cold history; do
    .venv/bin/python -B "$study/replay.py" "$PWD" "$out/$mode-b.json" --mode "$mode"
done
for mode in history cold foreground; do
    .venv/bin/python -B "$study/replay.py" "$PWD" "$out/$mode-profile.json" --mode "$mode" --profile
done
.venv/bin/python -B "$study/verify.py" "$out" > "$out/summary.json"
