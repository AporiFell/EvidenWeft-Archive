"""Independent cold ROI, warm ROI, global-first and damaged-feature comparisons."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

p = argparse.ArgumentParser()
p.add_argument("ew", type=Path)
p.add_argument("plugin", type=Path)
a = p.parse_args()
sys.path[:0] = [str(a.ew), str(a.ew / "tests")]
from evidenweft_runtime.demand import bind_source
from evidenweft_runtime.indexing import index_demand_source
from test_so02_spatial_demand import _make_competition_and_closure_clip

report = []
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    media = _make_competition_and_closure_clip(root / "fixture.mp4")
    stream, clock, _ = bind_source(media)
    for storage in ("off", "json", "zlib"):
        for order in ("roi-first", "global-first", "damaged"):
            cache = root / storage / order
            sequence = [None, [40, 260, 120, 80], [80, 260, 140, 80]]
            if order == "roi-first":
                sequence = sequence[1:] + sequence[:1]
            if order == "damaged" and storage == "off":
                continue
            for step, roi in enumerate(sequence):
                if order == "damaged" and step == 1:
                    features = list(cache.glob(f"features/*-motion.{storage}"))
                    assert len(features) == 1
                    raw = bytearray(features[0].read_bytes())
                    raw[-1] ^= 1
                    features[0].write_bytes(raw)
                out = cache.parent / f"{order}-query-{step}"
                result = index_demand_source(media, out, runtime_root=a.plugin, source_binding=(stream, clock),
                                             dimensions=["D2"], cache_dir=cache, roi=roi,
                                             ranking_scope="roi_local" if roi else "global_filtered",
                                             feature_storage=storage)
                frames = json.loads((out / "catalog.json").read_text())["frames"]
                for f in frames:
                    for key in ("full_resolution_reference", "source_image"):
                        reference = f.get(key)
                        if reference and reference.get("source_path") == str(media):
                            reference["source_path"] = "<fixture>"
                semantic = {"coverage": result["coverage"], "frames": frames}
                digest = sha256(json.dumps(semantic, sort_keys=True).encode()).hexdigest()
                report.append({"storage": storage, "order": order, "step": step, "roi": roi,
                               "digest": digest, "counts": result["stage_counts"]})
print(json.dumps(report, indent=2))
