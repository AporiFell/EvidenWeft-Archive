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
old=$study/../VR-ARCH-001
mkdir results published diag
for arm in arch next j; do
    ref=$(python3 -c 'import sys,json;print(json.load(open(sys.argv[1]))["pins"]["ew-"+sys.argv[2]])' "$study/results/lock.json" "$arm")
    git clone --no-checkout https://github.com/AporiFell/EvidenWeft.git "ew-$arm"
    git -C "ew-$arm" checkout --detach "$ref"
done
run_python() { .venv/bin/python -B "$@"; }
run_python "$study/fixture.py"
run_python "$study/lock.py" > published/lock.json
run_python - "$study/results/lock.json" <<'PY'
import json,sys
before,after = [json.load(open(f)) for f in (sys.argv[1],"published/lock.json")]
for key in ("assets","trees","pins","numpy","cv2","pillow","ffmpeg","ffprobe"):
    assert before[key]==after[key],key
PY
cp "$old/results/M03-cp.json" diag
run_python "$old/carrier.py" "$PWD" diag
cp diag/carrier.json published
run_python "$study/run.py" VFR-A M08-A M03-A M02-A M05-A dense-A wide-A fault-A \
    VFR-C M08-C M03-C M02-C M05-C dense-C wide-C \
    fault-I M08-I M03-I M02-I M05-I VFR-I dense-I wide-I \
    wide-P dense-P VFR-P M05-P M02-P M03-P M08-P M08-A-2 M08-I-2
bash "$study/unit.sh" > published/unit.txt 2>&1
sed 's/ew-next/ew-j/g' "$study/unit.sh" | bash > published/unit-j.txt 2>&1
run_python "$study/run.py" wide-J bridge-A bridge-I bridge-J bridge-J-2 bridge-I-2
run_python "$study/collect.py" "$PWD" published
run_python "$study/oracle.py" published > published/oracle.json
run_python "$study/delivery.py" published > published/delivery.json
run_python "$study/verify.py" published > published/summary.json
run_python "$study/costs.py" published/summary.json > published/sparse.json
