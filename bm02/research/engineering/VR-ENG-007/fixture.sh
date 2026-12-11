#!/usr/bin/env bash
# Run in the work directory prepared by VR-ENG-003/setup.sh.
set -euo pipefail
archive=$(realpath "$1")
baseline=$(realpath "$2")
candidate=$(realpath "$3")
out=$(realpath "$4")
study="$archive/bm02/research/engineering/VR-ENG-007"
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
file=bm01_occluded_swap.mp4
git -C "$archive" show "$pin:bm01/corpus/media/$file" > "$file"
.venv/bin/python -B "$study/nonempty.py" --work "$PWD" --plugin "$baseline" --media "$file" \
    --out "$out/fixture-baseline.json"
.venv/bin/python -B "$study/nonempty.py" --work "$PWD" --plugin "$candidate" --media "$file" \
    --out "$out/fixture-candidate.json"
