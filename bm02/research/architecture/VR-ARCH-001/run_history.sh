#!/usr/bin/env bash
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "$1")
shift
mkdir -p "$out"
for trial in "$@"; do
    arm=${trial%-*}
    workers=1
    case "$arm" in
        cp) ew=ew-baseline ;;
        par) ew=ew-parallel; workers=2 ;;
        arch) ew=ew-arch ;;
        *) exit 1 ;;
    esac
    echo "$trial"
    dir=$(mktemp -d "$PWD/replay.XXXXXXXX")
    for f in .venv inputs visureach pl receipts-t08.json; do ln -s "$PWD/$f" "$dir/$f"; done
    cp M08.mp4 "$dir/"
    ln -s "$PWD/$ew" "$dir/ew-baseline"
    mkdir -m700 "$dir/leases"
    EVIDENWEFT_D5_WINDOW_WORKERS=$workers EVIDENWEFT_D5_ADMISSION_DIR="$dir/leases" \
        .venv/bin/python -B "$study/history.py" "$dir" "$out/$trial.json"
done
