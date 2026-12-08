"""Document PAK truncation and equal-length corruption on synthetic bytes."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from evidenweft_runtime.demand import _load_pak_ordinals, _save_pak_batch


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = {}
    for kind in ("equal_length", "truncated"):
        with TemporaryDirectory(prefix="pak-check-") as temp:
            root = Path(temp)
            original = np.arange(12, dtype=np.uint8).reshape(2, 2, 3)
            _save_pak_batch(root, {0: original}, original.nbytes)
            pak = next(root.glob("*.pak"))
            data = bytearray(pak.read_bytes())
            if kind == "equal_length":
                data[0] ^= 1
            else:
                data.pop()
            pak.write_bytes(data)
            wanted = {0}
            loaded = _load_pak_ordinals(root, wanted, 2, 2, original.nbytes)
            result[kind] = {"returned_frame": 0 in loaded, "still_requested": 0 in wanted,
                            "index_survived": bool(list(root.glob("*.idx.json"))),
                            "matches_original": bool(0 in loaded and np.array_equal(loaded[0], original))}
    assert result["equal_length"] == {"returned_frame": True, "still_requested": False,
                                      "index_survived": True, "matches_original": False}
    assert result["truncated"] == {"returned_frame": False, "still_requested": True,
                                   "index_survived": False, "matches_original": False}
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
