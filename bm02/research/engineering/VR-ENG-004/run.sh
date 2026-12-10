#!/usr/bin/env bash
# Run from a fresh work directory. Argument 1 is the EWA research checkout.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-004"
setup="$study/../VR-ENG-003/setup.sh"
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
bash "$setup" "$archive"
mkdir -p "$out"
git -C "$archive" show "$pin:bm02/08/observations/bm02_08_18_receipts_sanitized.json" > receipts-t09.json
git -C "$archive" show "$pin:bm02/08/evaluations/FRAME_PROVENANCE.json" > provenance-t09.json
git -C "$archive" show "$pin:bm01/corpus/media/bm01_camera_pan_local.mp4" > engineering.mp4
export PYTHONDONTWRITEBYTECODE=1
.venv/bin/python "$study/audit_receipts.py" --frame-provenance provenance-t09.json receipts-t09.json > "$out/historical-t09.json"
for repeat in a b; do
    .venv/bin/python "$study/wire_replay.py" --work "$PWD" --source engineering.mp4 --out "$out/engineering-$repeat.json"
done
.venv/bin/python "$study/verify.py" "$out" > "$out/summary.json"
