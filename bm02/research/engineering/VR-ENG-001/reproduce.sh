#!/usr/bin/env bash
# Run from a fresh writable Linux directory with git, node, ffmpeg, ffprobe and Python.
# Supply the artifact directory as argument 1. All application caches are per process.
set -euo pipefail
study=$(realpath "$1")
round=${2:-2}
arm=${3:-baseline}
tag=${4:-trial}
profiling=${5:-profiled}
root=$PWD
ensure_repo() {
    local label=$1 repo=$2 revision=$3
    if [[ ! -d $label ]]; then
        git clone --filter=blob:none --no-checkout "https://github.com/AporiFell/$repo.git" "$label"
        git -C "$label" checkout --detach "$revision"
    fi
    [[ $(git -C "$label" rev-parse HEAD) == "$revision" ]]
    [[ -z $(git -C "$label" status --porcelain --untracked-files=no) ]]
}
ewa=e78cdabf09af45101ff4cc1f4b5b4337db8edf12
# Sparse extraction avoids materializing the entire archive. Keep the original directory
# structure because ISI-02 telemetry imports its ISI-01 MCP client by relative path.
if [[ ! -d inputs ]]; then
    git clone --filter=blob:none --no-checkout https://github.com/AporiFell/EvidenWeft-Archive.git inputs
fi
for path in bm01/research/isi-01/tools/replay.py bm01/research/isi-02/tools/telemetry.py bm01/corpus/media/bm01_long_monitor.mp4 bm02/07/observations/bm02_07_9_receipts_sanitized.json; do
    mkdir -p "inputs/$(dirname "$path")"
    git -C inputs show "$ewa:$path" > "inputs/$path"
done
ensure_repo visureach dsh-visureach 6466eebe6b618598b6e1a8c33a34f2d33ed62dbe
ensure_repo pl PrediLoom 9e212088c930bce2e02d24ef74dbc337ab0a0726
case $arm in
    baseline) rev=323df669bb806984e18c25b3a75756504d646491 ;;
    candidate) rev=87f41cc242458f422821e18de9f971d0205e07cc ;;
    *) exit 2 ;;
esac
ensure_repo "ew-$arm" EvidenWeft "$rev"
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
    .venv/bin/pip install -r "ew-$arm/requirements.txt"
fi
extra=()
case $profiling in profiled) ;; unprofiled) extra+=(--unprofiled) ;; *) exit 2 ;; esac
.venv/bin/python "$study/measure.py" --archive "$root/inputs" \
    --plugin "$root/visureach/video_observer_offline060" --pl "$root/pl" --ew "$root/ew-$arm" \
    --python "$root/.venv/bin/python" --media "$root/inputs/bm01/corpus/media/bm01_long_monitor.mp4" \
    --receipts "$root/inputs/bm02/07/observations/bm02_07_9_receipts_sanitized.json" \
    --out "$root/$arm-R$round-$tag.json" --round "$round" "${extra[@]}"
