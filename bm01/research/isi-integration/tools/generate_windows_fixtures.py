"""Create the ISI-02 VFR and static controls locally, without model access."""
import argparse
import os
from pathlib import Path
import sys
import types


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "isi-02" / "tools"))
    sys.modules["resource"] = types.ModuleType("resource")
    previous = getattr(os, "sysconf", None)
    os.sysconf = lambda _name: 100
    try:
        from controls import make_media
    finally:
        if previous is None:
            del os.sysconf
        else:
            os.sysconf = previous
    import json
    data = {"vfr": make_media(args.out / "vfr.mp4"),
            "static": make_media(args.out / "static.mp4", static=True)}
    (args.out / "sources.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(json.dumps({key: {"sha256": val["sha256"], "count": val["count"],
                           "first_s": val["first_s"]} for key, val in data.items()}))


if __name__ == "__main__":
    main()
