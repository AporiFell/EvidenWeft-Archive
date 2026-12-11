#!/usr/bin/env bash
# Run from a fresh Linux working directory. Argument: the EWA research checkout.
set -euo pipefail
archive=$(realpath "$1")
study="$archive/bm02/research/engineering/VR-ENG-008"
cp04=e7735762fd1abdf306a3c689bf4430e86d3575ee
bm02=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
git -C "$archive" fetch origin "$cp04" "$bm02"
archive_file() {
    local path=$1 file=$2 pin=${3:-$bm02}
    mkdir -p "$(dirname "$file")"
    git -C "$archive" show "$pin:$path" > "$file"
}
archive_file bm01/research/isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json inputs/cp04.json "$cp04"
archive_file bm02/07/EXPERIMENT_LOCK.json inputs/bm02-lock.json
archive_file bm02/07/observations/bm02_07_9_receipts_sanitized.json receipts-t08.json
archive_file bm01/corpus/media/bm01_long_monitor.mp4 M08.mp4
archive_file bm01/corpus/media/bm01_occluded_swap.mp4 bm01_occluded_swap.mp4
for path in bm01/research/isi-01/tools/replay.py bm01/research/isi-02/tools/telemetry.py; do
    archive_file "$path" "inputs/$path"
done
sha256sum -c "$study/inputs.sha256"
checkout() {
    local dest=$1 repo=$2 sha=$3
    if [[ ! -d "$dest" ]]; then
        git clone --filter=blob:none --no-checkout "https://github.com/AporiFell/$repo.git" "$dest"
        git -C "$dest" checkout --detach "$sha"
    fi
    [[ $(git -C "$dest" rev-parse HEAD) == "$sha" ]]
    [[ -z $(git -C "$dest" status --porcelain --untracked-files=no) ]]
}
checkout visureach dsh-visureach 6466eebe6b618598b6e1a8c33a34f2d33ed62dbe
checkout pl PrediLoom 9e212088c930bce2e02d24ef74dbc337ab0a0726
checkout ew-baseline EvidenWeft 323df669bb806984e18c25b3a75756504d646491
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
fi
.venv/bin/pip install -r ew-baseline/requirements.txt
.venv/bin/python -c 'import cv2, numpy, PIL; assert (cv2.__version__, numpy.__version__, PIL.__version__) == ("5.0.0", "2.5.5", "13.0.0")'
