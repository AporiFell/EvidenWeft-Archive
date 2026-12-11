#!/usr/bin/env bash
# Reproduce from a new cloud Linux working directory. Arguments: archive checkout, output directory.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-014"
revision=45b1fd5c177997982a63ccd72e0440118960c5f9
fixture=d31d5968bc6dbb08530962d7c7b200be42cab170196adc9a3abfa93cdaee0e8b
bash "$study/../VR-ENG-008/setup.sh" "$archive"
git -C ew-baseline fetch origin "$revision"
git -C ew-baseline worktree add --detach "$PWD/ew-memory-trial" "$revision"
mkdir -p "$out"
bash "$study/make_fixture.sh" "$PWD/bm01_occluded_swap.mp4" "$PWD/two-window.mp4"
[[ $(sha256sum two-window.mp4 | cut -d' ' -f1) == "$fixture" ]]
run() { .venv/bin/python -B "$study/mcp.py" --work "$PWD" --evidenweft "$PWD/$1" --media "$PWD/two-window.mp4" --workers "$2" --mode "$3" --out "$out/$4.json"; }
run ew-baseline 1 plain fixture-screen
run ew-baseline 1 plain baseline-ab
run ew-memory-trial 2 plain live-ab
run ew-memory-trial 2 low low-ab
run ew-memory-trial 2 low low-ba
run ew-memory-trial 2 plain live-ba
run ew-baseline 1 plain baseline-ba
run ew-memory-trial 2 audit live-audit
run ew-memory-trial 2 unknown unknown
run ew-memory-trial 2 fault failure-retry
run ew-memory-trial 1 audit candidate-default
python3 -B "$study/policy_checks.py" "$PWD/ew-memory-trial/evidenweft_runtime/window_budget.py" > "$out/policy-checks.json"
EVIDENWEFT_VISUREACH_RUNTIME="$PWD/visureach/video_observer_offline060" \
    PYTHONPATH="$PWD/ew-memory-trial:$PWD/visureach/video_observer_offline060/vendor/P2_24" \
    .venv/bin/python -B -m unittest discover -s ew-memory-trial/tests -v > "$out/unit.log" 2>&1
python3 -B "$study/verify.py" "$out" > "$out/summary.json"
