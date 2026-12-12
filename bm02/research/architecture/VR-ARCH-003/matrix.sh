#!/usr/bin/env bash
set -euo pipefail
study=$(cd "$(dirname "$0")" && pwd)
export PYTHONHASHSEED=0
.venv/bin/python -B "$study/run.py" M08-E-1 Short-E-1 \
  Short-E-2 Short-D-2 Short-C-2 Short-B-2 M08-E-2 M08-D-2 M08-C-2 M08-B-2 \
  M08-C-3 M08-B-3 M08-E-3 M08-D-3 Short-C-3 Short-B-3 Short-E-3 Short-D-3 \
  M03-E-1 M02-E-1 M05-E-1 dense-E-1 wide-E-1 VFR-E-1 Long-E-1 islands-E-1 \
  recover-D-1 bad-D-1 bare-E-1 fault-B-1 fault-E-1
