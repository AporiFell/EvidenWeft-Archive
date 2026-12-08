"""Verify the frozen BM01 corpus with its current M09 manifest placeholder."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import verify_corpus_integrity as original


def resolve_media(raw_path):
    if raw_path == "<EXTERNAL_CC_BY_SA_4_MEDIA:Water_bottle_flipping.webm>" and os.environ.get("BM01_EXTERNAL_M09"):
        return Path(os.environ["BM01_EXTERNAL_M09"])
    return original_resolve(raw_path)


original_resolve = original.resolve_media
original.resolve_media = resolve_media

if __name__ == "__main__":
    original.main()
