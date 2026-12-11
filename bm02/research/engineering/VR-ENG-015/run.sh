#!/usr/bin/env bash
# From a fresh Linux working directory: run.sh ARCHIVE OUTPUT
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-015"
base=45b1fd5c177997982a63ccd72e0440118960c5f9
candidate=f6788dc7b18afb08fb068a86b5eb157c97d3c583
fixture=d31d5968bc6dbb08530962d7c7b200be42cab170196adc9a3abfa93cdaee0e8b
unset EVIDENWEFT_D5_ADMISSION_DIR VR015_FIRST VR015_INJECT
bash "$study/../VR-ENG-008/setup.sh" "$archive"
git -C ew-baseline fetch origin "$base" "$candidate"
git -C ew-baseline worktree add --detach "$PWD/ew-014" "$base"
git -C ew-baseline worktree add --detach "$PWD/ew-coordinated" "$candidate"
bash "$study/../VR-ENG-014/make_fixture.sh" "$PWD/bm01_occluded_swap.mp4" "$PWD/two-window.mp4"
[[ $(sha256sum two-window.mp4 | cut -d' ' -f1) == "$fixture" ]]
mkdir -p "$out"

pair() {
    local name=$1 arm=$2
    shift 2
    .venv/bin/python -B "$study/pair.py" --work "$PWD" --evidenweft "$PWD/$arm" \
        --media "$PWD/two-window.mp4" --out "$out/$name" "$@"
}
pair real-base-ab ew-014
pair one-base-ab ew-014 --inject one --first A
pair real-coord-ab ew-coordinated --coordinate
pair one-coord-ab ew-coordinated --coordinate --inject one --first A
pair one-coord-ba ew-coordinated --coordinate --inject one --first B --launch-first B
pair one-base-ba ew-014 --inject one --first B --launch-first B
pair real-coord-ba ew-coordinated --coordinate --launch-first B
pair real-base-ba ew-014 --launch-first B

coordination_dir=$(mktemp -d)
export EVIDENWEFT_D5_ADMISSION_DIR="$coordination_dir"
trap 'rm -rf -- "$coordination_dir"' EXIT
verify_product() {
    .venv/bin/python -B "$study/../VR-ENG-014/mcp.py" --work "$PWD" --evidenweft "$PWD/ew-coordinated" \
        --media "$PWD/two-window.mp4" --out "$out/$1.json" --workers "$2" --mode "$3"
}
verify_product failure-retry 2 fault
verify_product default-serial 1 audit
.venv/bin/python -B "$study/lease_checks.py" "$PWD/ew-coordinated" > "$out/lease-checks.json"
EVIDENWEFT_VISUREACH_RUNTIME="$PWD/visureach/video_observer_offline060" \
    PYTHONPATH="$PWD/ew-coordinated:$PWD/visureach/video_observer_offline060/vendor/P2_24" \
    .venv/bin/python -B -m unittest discover -s ew-coordinated/tests -v > "$out/unit.log" 2>&1
python3 -B "$study/verify.py" "$out" "$candidate" > "$out/summary.json"
