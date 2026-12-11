#!/usr/bin/env bash
# Run in a fresh Linux working directory. Arguments: EWA checkout, output directory.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-007"
prior="$study/../VR-ENG-006"
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
bash "$study/../VR-ENG-003/setup.sh" "$archive"
mkdir -p "$out" baseline-arm candidate-arm
git -C visureach worktree add --detach "$PWD/median-trial" 6466eebe6b618598b6e1a8c33a34f2d33ed62dbe
file=median-trial/video_observer_offline060/vendor/P2_24/if16_research/nominate.py
# Construct exactly the isolated trial source. Preserve other file bytes including line endings.
python3 - "$file" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
data=p.read_bytes()
old=b'        bg=np.median(np.stack([im for im,_ in warps]),axis=0)'
new=b'        # The temporary stack owns its pixels and is consumed only by the median.\n        bg=np.median(np.stack([im for im,_ in warps]),axis=0,overwrite_input=True)'
assert data.count(old)==1
p.write_bytes(data.replace(old,new))
PY
git -C median-trial add video_observer_offline060/vendor/P2_24/if16_research/nominate.py
[[ $(git -C median-trial write-tree) == 2cb109de53f38d1511c69f4c5fa68dfd178ed74c ]]
git -C "$archive" show "$pin:bm01/corpus/media/bm01_long_monitor.mp4" > M08.mp4
git -C "$archive" show "$pin:bm02/07/observations/bm02_07_9_receipts_sanitized.json" > receipts-t08.json
for arm in baseline-arm candidate-arm; do
    for artifact in inputs ew-baseline pl .venv receipts-t08.json; do
        ln -s "$PWD/$artifact" "$arm/$artifact"
    done
    # The real-path admission guard requires the copy here rather than a symlink.
    cp M08.mp4 "$arm/M08.mp4"
done
ln -s "$PWD/visureach" baseline-arm/visureach
ln -s "$PWD/median-trial" candidate-arm/visureach
export PYTHONDONTWRITEBYTECODE=1
.venv/bin/python -B "$study/bitwise.py" "$PWD/visureach" "$PWD/median-trial" > "$out/numeric.json"
.venv/bin/python -B "$study/bitwise.py" "$PWD/visureach" > "$out/foreground-baseline.json"
.venv/bin/python -B "$study/bitwise.py" "$PWD/median-trial" > "$out/foreground-candidate.json"
for run in baseline-ab candidate-ab candidate-ba baseline-ba; do
    arm=${run%-*}
    .venv/bin/python -B "$prior/replay.py" "$PWD/$arm-arm" "$out/$run.json" --mode history
done
bash "$study/fixture.sh" "$archive" "$PWD/visureach" "$PWD/median-trial" "$out"
.venv/bin/python -B "$study/verify.py" "$out" > "$out/summary.json"
