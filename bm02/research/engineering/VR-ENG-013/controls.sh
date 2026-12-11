#!/usr/bin/env bash
# Run after timing, from the locked working directory. Argument: results folder.
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
out=$(realpath "$1")
python="$PWD/.venv/bin/python"
"$python" -B "$study/resources.py" > "$out/resources.json"
EVIDENWEFT_D5_WINDOW_WORKERS=1 "$python" -B "$study/fault.py" "$PWD/candidate-arm" "$out/audit-candidate-one.json"
EVIDENWEFT_D5_WINDOW_WORKERS=2 "$python" -B "$study/fault.py" "$PWD/candidate-arm" "$out/audit-candidate-two.json"
EVIDENWEFT_D5_WINDOW_WORKERS=1 "$python" -B "$study/fault.py" "$PWD/baseline-arm" "$out/fault-baseline.json" --fault
EVIDENWEFT_D5_WINDOW_WORKERS=2 "$python" -B "$study/fault.py" "$PWD/candidate-arm" "$out/fault-candidate.json" --fault
EVIDENWEFT_D5_WINDOW_WORKERS=2 "$python" -B "$study/fault.py" "$PWD/candidate-arm" "$out/fault-candidate-later-ready.json" --fault --hold-for-later
for arm in baseline candidate; do
    workers=1
    if [[ $arm == candidate ]]; then workers=2; fi
    EVIDENWEFT_D5_WINDOW_WORKERS=$workers "$python" -B "$study/../VR-ENG-007/nonempty.py" \
        --work "$PWD/$arm-arm" --plugin "$PWD/visureach" --media "$PWD/$arm-arm/bm01_occluded_swap.mp4" \
        --out "$out/fixture-$arm.json"
done
EVIDENWEFT_VISUREACH_RUNTIME="$PWD/visureach/video_observer_offline060" \
    PYTHONPATH="$PWD/ew-window-trial:$PWD/visureach/video_observer_offline060/vendor/P2_24" \
    "$python" -B -m unittest discover -s ew-window-trial/tests -v > "$out/unit.log" 2>&1
python3 -B "$study/verify.py" "$out" > "$out/summary.json"
