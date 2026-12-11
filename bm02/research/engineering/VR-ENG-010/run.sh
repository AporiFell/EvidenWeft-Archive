#!/usr/bin/env bash
# Reproduce from a fresh Linux work directory. Arguments: EWA clone and fresh results directory.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-010"
revision=25dc37a4e5670a0a7aab87b60cc8d3e4c93e6244
bash "$study/prepare.sh" "$archive"
mkdir -p "$out"
python3 -B "$study/historical.py" "$PWD/input" > "$out/T11-history.json"
git -C visureach fetch origin "$revision"
git -C visureach worktree add --detach "$PWD/native-trial" "$revision"
run() { .venv/bin/python -B "$study/replay.py" "$PWD" "$1" "$2" "$out/$3.json" "${@:4}"; }
run visureach T12 T12-screen-1 --prefix-only
run visureach T12 T12-screen-2 --prefix-only
run visureach T12 T12-baseline-ab
run native-trial T12 T12-candidate-ab
run native-trial T12 T12-candidate-ba
run visureach T12 T12-baseline-ba
run visureach T03 T03-baseline
run native-trial T03 T03-candidate
run native-trial T12 T12-fallback --inject-batch-failure
run native-trial T12 T12-untraced-candidate --prefix-only --untraced
run visureach T12 T12-untraced-baseline --prefix-only --untraced
python3 -B "$study/verify.py" "$out" > "$out/summary.json"
