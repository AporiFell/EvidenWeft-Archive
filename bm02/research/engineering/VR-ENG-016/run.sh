#!/usr/bin/env bash
# From a new Linux working directory: run.sh ARCHIVE OUTPUT.
# VR016_DSH_INSTALL may point to a previously installed, verifiable 005 npm tree.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-016"
cp04=e7735762fd1abdf306a3c689bf4430e86d3575ee
bm02=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
candidate=f6788dc7b18afb08fb068a86b5eb157c97d3c583
mkdir -p input "$out"
if [[ -n ${VR016_DSH_INSTALL:-} ]]; then
    ln -s "$(realpath "$VR016_DSH_INSTALL")" host
else
    mkdir -p host
    cp "$study/../VR-ENG-005/npm/"{package.json,package-lock.json} host/
    npm --prefix host ci --legacy-peer-deps --ignore-scripts --no-fund --no-audit
fi
cmp host/package-lock.json "$study/../VR-ENG-005/npm/package-lock.json"
bash "$study/../VR-ENG-008/setup.sh" "$archive"
git -C ew-baseline fetch origin "$candidate"
git -C ew-baseline worktree add --detach "$PWD/ew" "$candidate"
git -C "$archive" show "$cp04:bm01/research/isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json" > input/cp04-lock.json
git -C "$archive" show "$bm02:bm02/01/tools/bm02_profile.py" > input/bm02_profile.py
bash "$study/../VR-ENG-014/make_fixture.sh" bm01_occluded_swap.mp4 input/two-window.mp4
python3 -B "$study/../VR-ENG-005/verify.py" --verify-install "$PWD" > "$out/installation.json"
for mode in real one cancel; do
    .venv/bin/python -B "$study/host_pair.py" --work "$PWD" --out "$out/$mode" --mode "$mode"
done
python3 -B "$study/verify.py" "$out" > "$out/summary.json"
