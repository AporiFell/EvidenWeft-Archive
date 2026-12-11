#!/usr/bin/env bash
# Run in an independent working directory. Argument: the EWA research checkout.
set -euo pipefail
archive=$(realpath "$1")
study="$archive/bm02/research/engineering/VR-ENG-010"
bm02=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
bash "$study/../VR-ENG-008/setup.sh" "$archive"
mkdir -p input
for file in bm02/01/observations/bm02_01_27_receipts_sanitized.json bm02/02/observations/bm02_02_9_receipts_sanitized.json \
    bm02/08/observations/bm02_08_18_receipts_sanitized.json bm02/08/EXPERIMENT_LOCK.json \
    bm02/08/evaluations/TIMING.json bm02/08/evaluations/FRAME_PROVENANCE.json bm02/08/MEDIA_PROVENANCE.json \
    bm02/benchmark/PARETO_DIAGNOSTICS.json; do
    git -C "$archive" show "$bm02:$file" > "input/$(basename "$file")"
done
git -C "$archive" show "$bm02:bm01/corpus/media/bm01_static_board.mp4" > M01.mp4
git -C "$archive" show "$bm02:bm01/corpus/media/bm01_micro_transient.mp4" > M02.mp4
sha256sum -c "$study/inputs.sha256"
