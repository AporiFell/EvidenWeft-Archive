#!/usr/bin/env bash
# Invoke from a new empty directory. Results are written here, outside the archive.
set -euo pipefail
export PYTHONHASHSEED=0
study=$(cd "$(dirname "$0")" && pwd)
archive=$(git -C "$study" rev-parse --show-toplevel)
previous=$archive/bm02/research/engineering
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
bash "$previous/VR-ENG-008/setup.sh" "$archive"
git -C "$archive" show "$pin:bm01/corpus/media/bm01_micro_transient.mp4" > M02.mp4
git -C "$archive" show "$pin:bm01/corpus/media/bm01_camera_pan_local.mp4" > pan.mp4
git -C "$archive" show "$pin:bm02/02/observations/bm02_02_9_receipts_sanitized.json" > receipts-t03.json
for arm in parallel arch; do
    ref=f6788dc7b18afb08fb068a86b5eb157c97d3c583
    if [[ $arm == arch ]]; then ref=63710d578dccbe80d2682a5c1d3a57a1b407d82f; fi
    git clone --no-checkout https://github.com/AporiFell/EvidenWeft.git "ew-$arm"
    git -C "ew-$arm" checkout --detach "$ref"
done
mkdir results
.venv/bin/python -B "$study/provenance.py" "$PWD" > results/provenance.json
bash "$study/run_history.sh" results cp-a par-a
bash "$study/unit.sh" > results/unit.txt 2>&1
bash "$study/run_history.sh" results arch-a arch-b par-b cp-b
.venv/bin/python -B "$study/matrix.py" "$PWD" results M03-cp M03-arch M02-arch M02-cp M05-cp M05-arch M08-arch M08-cp
.venv/bin/python -B "$study/trajectory.py" "$PWD" results/trajectory.json arch &
trajectory=$!
.venv/bin/python -B "$study/closure.py" "$PWD" results
.venv/bin/python -B "$study/transient.py" "$PWD" results
.venv/bin/python -B "$study/carrier.py" "$PWD" results
wait "$trajectory"
.venv/bin/python -B "$study/path_control.py" "$PWD" results
.venv/bin/python -B "$study/trajectory.py" "$PWD" results/trajectory-cp.json baseline
.venv/bin/python -B "$study/verify.py" results > results/summary.json
