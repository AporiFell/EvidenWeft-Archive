#!/usr/bin/env bash
# From an empty disposable directory, with a full Archive checkout available.
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
prior=$study/../VR-ARCH-002
archive=$(git -C "$study" rev-parse --show-toplevel)
export PYTHONHASHSEED=0
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
bash "$archive/bm02/research/engineering/VR-ENG-008/setup.sh" "$archive"
git -C "$archive" show "$pin:bm01/corpus/media/bm01_micro_transient.mp4" > M02.mp4
git -C "$archive" show "$pin:bm01/corpus/media/bm01_camera_pan_local.mp4" > pan.mp4
git -C "$archive" show "$pin:bm02/02/observations/bm02_02_9_receipts_sanitized.json" > receipts-t03.json
mkdir results published published/raw
run_python() { .venv/bin/python -B "$@"; }
locked() {
    run_python -c 'import sys,json;print(json.load(open(sys.argv[1]))[sys.argv[2]][sys.argv[3]])' "$study/EXPERIMENT_LOCK.json" "$1" "$2"
}
for dest in ew-arch ew-next ew-j ew-decode; do
    git clone --no-checkout https://github.com/AporiFell/EvidenWeft.git "$dest"
    if [[ "$dest" == ew-decode ]]; then ref=$(locked algorithm_versions tested_tip)
    else ref=$(locked pins "$dest"); fi
    git -C "$dest" checkout --detach "$ref"
done
run_python "$prior/fixture.py"
run_python "$study/fixture.py"
run_python "$study/lock.py" > published/EXPERIMENT_LOCK.json
run_python - "$study/EXPERIMENT_LOCK.json" <<'PY'
import sys,json
a,b=[json.load(open(f)) for f in [sys.argv[1],'published/EXPERIMENT_LOCK.json']]
for k in ('assets','trees','runtime_trees','numpy','cv2','pillow','ffmpeg','ffprobe','pins','algorithm_versions'):
    assert a[k]==b[k],k
PY
run_python "$study/run.py" M08-B-profile VFR-B-profile M08-B-1 M03-B-1 M02-B-1 M05-B-1 VFR-B-1 dense-B-1 wide-B-1
run_python "$study/run.py" Short-B-1 Long-B-1 islands-B-1 M08-A-1 M03-A-1 M02-A-1 M05-A-1 VFR-A-1 dense-A-1 wide-A-1
run_python "$study/reference.py" Short Long M08 VFR M02 bm01_occluded_swap pan
run_python "$study/export.py" "$PWD" published
git -C ew-decode checkout --detach "$(locked algorithm_versions preflight)"
run_python "$study/run.py" M08-C-1 M08-D-1 Short-C-1 Short-D-1 islands-G-1 islands-D-1 Long-D-1 VFR-D-1
run_python "$study/crossover.py" > published/CROSSOVER.json
run_python "$study/keep_preflight.py"
git -C ew-decode checkout --detach "$(locked algorithm_versions version_fix)"
run_python "$study/run.py" M08-D-1 Short-D-1 islands-G-1 islands-D-1 Long-D-1 VFR-D-1
git -C ew-decode checkout --detach "$(locked algorithm_versions tested_tip)"
bash "$study/matrix.sh"
run_python "$study/run.py" far-B-1 far-D-1 far-E-1
bash "$study/unit.sh" > published/unit.txt 2>&1
run_python "$study/collect.py" "$PWD" published/raw
run_python "$study/analyze.py" published
run_python "$study/plain.py" published
run_python "$study/initialization.py" > published/INITIALIZATION.json
run_python "$study/direct.py" published/raw > published/DELIVERY.json
run_python "$study/verify.py" published
