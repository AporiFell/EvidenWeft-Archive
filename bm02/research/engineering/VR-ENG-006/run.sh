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
for run in history-a history-profile cold-a foreground-a foreground-b cold-b history-b cold-profile foreground-profile; do
    mode=${run%-*}
    options=()
    if [[ "$run" == *-profile ]]; then
        options+=(--profile)
    fi
    .venv/bin/python -B "$study/replay.py" "$PWD" "$out/$run.json" --mode "$mode" "${options[@]}"
done
.venv/bin/python -B "$study/verify.py" "$out" > "$out/summary.json"
