"""Compare CP03 and the unified candidate on VFR trigger controls on Windows."""
import argparse
import importlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import types


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path, required=True)
    p.add_argument("--base-python", type=Path, required=True)
    p.add_argument("--candidate", type=Path, required=True)
    p.add_argument("--candidate-python", type=Path, required=True)
    p.add_argument("--temp-root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    args.temp_root.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "isi-02" / "tools"))
    sys.modules["resource"] = types.ModuleType("resource")
    old = getattr(os, "sysconf", None)
    os.sysconf = lambda _name: 100
    try:
        telemetry = importlib.import_module("telemetry")
    finally:
        if old is None:
            del os.sysconf
        else:
            os.sysconf = old

    def call(mcp, name, arguments):
        error, text, images, wall = mcp.call(name, arguments)
        return error, text, images, {"wall_s": round(wall, 5), "cpu_s": None,
                                    "peak_tree_rss_bytes": None, "rss_samples": 0}

    telemetry.run_call = call
    controls = importlib.import_module("controls")

    def comparable(value):
        if isinstance(value, list):
            return [comparable(x) for x in value]
        if isinstance(value, dict):
            ignored = {"runtime_key", "data_version", "session_scope", "demand_cache_hit",
                       "computation_cache_hit", "stage_counts", "computation"}
            return {k: comparable(v) for k, v in value.items() if k not in ignored}
        if isinstance(value, str):
            value = value.replace("\\", "/")
            value = re.sub(r"(/observer-index-v5/)[^/]+", r"\1<binding>", value)
            value = re.sub(r"(-(?:source|ic01)-)[0-9a-f]{64}(?=/)", r"\1<runtime>", value)
            return re.sub(r"(/requests/)[0-9a-f]{64}(?=/)", r"\1<request>", value)
        return value

    result = {"paid_model_calls": 0, "controls": {}}
    with TemporaryDirectory(prefix="projection-", dir=args.temp_root) as directory:
        root = Path(directory)
        for name, codec, static, suffix in (("vfr_h264", "libx264", False, "mp4"),
                                            ("vfr_ffv1", "ffv1", False, "mkv"),
                                            ("vfr_static", "libx264", True, "mp4")):
            print("Running", name, flush=True)
            video = root / f"{name}.{suffix}"
            source = controls.make_media(video, codec=codec, static=static)
            arms = {}
            for label, entry, python, lazy in (("CP03", args.base, args.base_python, False),
                                               ("candidate", args.candidate, args.candidate_python, True)):
                work = root / f"{name}-{label}"
                work.mkdir()
                arms[label] = controls.run_projections(entry, python, work, video, source, lazy, name == "vfr_h264")
            pairs = {}
            for key in arms["CP03"]["cases"]:
                pairs[key] = all(comparable(arms["CP03"]["cases"][key][field]) ==
                                 comparable(arms["candidate"]["cases"][key][field])
                                 for field in ("visible", "stored"))
            data = {"source": source, "arms": arms, "response_parity": pairs,
                    "analysis_png_parity": arms["CP03"]["analysis_png_sha256_by_pts"] ==
                                           arms["candidate"]["analysis_png_sha256_by_pts"]}
            result["controls"][name] = data
            args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    if not all(all(row["response_parity"].values()) and row["analysis_png_parity"]
               for row in result["controls"].values()):
        raise SystemExit("Projection responses or analysis PNGs differ; inspect recorded results")


if __name__ == "__main__":
    main()
