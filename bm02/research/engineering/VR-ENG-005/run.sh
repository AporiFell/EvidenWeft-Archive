#!/usr/bin/env bash
# Run from a fresh work directory. Argument 1 is the EWA checkout.
set -euo pipefail
archive=$(realpath "$1")
out=$(realpath -m "$2")
study="$archive/bm02/research/engineering/VR-ENG-005"
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
cp04=e7735762fd1abdf306a3c689bf4430e86d3575ee
mkdir -p host input "$out"
cp "$study/npm/package.json" "$study/npm/package-lock.json" host/
npm --prefix host --cache "$PWD/npm-cache" ci --legacy-peer-deps --ignore-scripts --no-fund --no-audit
bash "$study/../VR-ENG-003/setup.sh" "$archive"
git -C "$archive" fetch origin "$cp04"
git -C "$archive" show "$cp04:bm01/research/isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json" > input/cp04-lock.json
git -C "$archive" show "$pin:bm02/01/observations/bm02_01_27_receipts_sanitized.json" > input/receipts.json
git -C "$archive" show "$pin:bm02/01/tools/bm02_profile.py" > input/bm02_profile.py
python -B "$study/verify.py" --verify-install "$PWD" > "$out/installation.json"
python -B "$study/capture.py" "$PWD" --out "$out/smoke.json"
python -B "$study/capture.py" "$PWD" --trace T12_m01_open_observation__C__R3 --out "$out/t12.json"
python -B "$study/capture.py" "$PWD" --trace T01_static_readout__C__R1 --out "$out/t01.json"
python -B "$study/capture.py" "$PWD" --trace T02_corner_indicator__C__R3 --out "$out/t02.json"
python -B "$study/verify.py" "$out" > "$out/summary.json"
