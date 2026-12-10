#!/usr/bin/env bash
# Run inside the reproduce.sh working directory after both arms have completed.
set -euo pipefail
study=$(realpath "$1")
results=$(realpath "$2")
prior="$study/../VR-ENG-001"
export PYTHONDONTWRITEBYTECODE=1
for arm in baseline candidate; do
    .venv/bin/python "$prior/fallback_check.py" "$PWD/ew-$arm" "$PWD/visureach/video_observer_offline060" > "$results/direct-$arm.json"
    .venv/bin/python "$study/mcp_fixture.py" --inputs inputs --plugin visureach/video_observer_offline060 \
        --ew "ew-$arm" --pl pl --study "$prior" > "$results/fixture-$arm.json"
done
