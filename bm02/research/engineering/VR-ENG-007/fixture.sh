#!/usr/bin/env bash
# Run in the work directory prepared by VR-ENG-003/setup.sh.
set -euo pipefail
archive=$(realpath "$1")
baseline=$(realpath "$2")
candidate=$(realpath "$3")
out=$(realpath "$4")
study="$archive/bm02/research/engineering/VR-ENG-007"
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
for spec in 'M03 bm01_occluded_swap.mp4' 'M04 bm01_multi_relation.mp4' 'M05 bm01_camera_pan_local.mp4'; do
    read -r id file <<< "$spec"
    git -C "$archive" show "$pin:bm01/corpus/media/$file" > "$file"
    .venv/bin/python -B "$study/nonempty.py" --work "$PWD" --plugin "$baseline" --media "$file"         --out "$out/discovery-$id.json" --fixture "$id"
    if .venv/bin/python -c 'import json,sys;x=json.load(open(sys.argv[1]));exit(x["candidates"]<2)' "$out/discovery-$id.json"; then
        cp "$out/discovery-$id.json" "$out/fixture-baseline.json"
        .venv/bin/python -B "$study/nonempty.py" --work "$PWD" --plugin "$candidate" --media "$file"             --out "$out/fixture-candidate.json" --fixture "$id"
        exit
    fi
done
.venv/bin/python -B "$study/make_fixture.py" "$PWD/d5-two-cuts.mkv"
for arm in baseline candidate; do
    case $arm in baseline) plugin=$baseline ;; candidate) plugin=$candidate ;; esac
    .venv/bin/python -B "$study/nonempty.py" --work "$PWD" --plugin "$plugin" --media d5-two-cuts.mkv \
        --out "$out/fixture-$arm.json" --fixture generated
done
