#!/usr/bin/env bash
# Run from a fresh Linux working directory. Argument 1 is the research checkout.
set -euo pipefail
archive=$(realpath "$1")
pin=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
git -C "$archive" fetch origin "$pin"
for path in bm01/research/isi-01/tools/replay.py bm01/research/isi-02/tools/telemetry.py bm01/corpus/media/bm01_static_board.mp4 bm02/01/observations/bm02_01_27_receipts_sanitized.json bm02/01/EXPERIMENT_LOCK.json; do
    mkdir -p "inputs/$(dirname "$path")"
    git -C "$archive" show "$pin:$path" > "inputs/$path"
done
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
checkout ew-candidate EvidenWeft 87f41cc242458f422821e18de9f971d0205e07cc
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
fi
.venv/bin/pip install -r ew-baseline/requirements.txt
