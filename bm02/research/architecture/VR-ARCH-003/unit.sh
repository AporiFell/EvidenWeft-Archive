set -eu
export EVIDENWEFT_VISUREACH_RUNTIME="$PWD/visureach/video_observer_offline060"
export PYTHONPATH="$PWD/ew-decode:$EVIDENWEFT_VISUREACH_RUNTIME/vendor/P2_24"
export PYTHONHASHSEED=0
.venv/bin/python -B -m unittest discover -s ew-decode/tests -v
