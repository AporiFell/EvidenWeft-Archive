"""Replay BM02-07 through the frozen Linux static MCP product transport."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pstats
import sys
import tempfile

p = argparse.ArgumentParser()
for key in ("archive", "plugin", "ew", "pl", "python", "media", "receipts", "out"):
    p.add_argument("--"+key, type=Path, required=True)
p.add_argument("--unprofiled", action="store_true")
p.add_argument("--round", type=int, choices=[2,3], required=True)
a = p.parse_args()
sys.path.insert(0, str(a.archive / "bm01/research/isi-02/tools"))
import telemetry as t
prior = t.prior
assert prior.sha(a.media.read_bytes()) == "02ec5a0867074edfeca1fdf26059519f2f1e62edcc2ddcc0d09d817a80375799"
os.environ.update(EVIDENWEFT_PATH=str(a.ew), PREDILOOM_PATH=str(a.pl),
                  PYTHONPATH=str(Path(__file__).resolve().parent / "probe"))
trace = next(r for r in prior.load(a.receipts)["runs"] if r["condition"]=="C" and r["round"]==a.round)
calls = list(trace["calls"])
base = next(c for c in calls if c["name"]=="observation_query" and "roi" in c["arguments"])
for label, overrides in [("exact",{}), ("roi-only",{"roi":[100,200,190,140]}), ("dimension-only",{"dimensions":["D4"]})]:
    calls.append(dict(base,event_index=label,arguments=base["arguments"] | overrides))
    if a.unprofiled and label=="roi-only":
        calls.append(dict(calls[-1],event_index="immediate-exact"))
conf = dict(isi02FeatureStorage="zlib",isi02LazyTriggerRasters=True,unobservedAxis=True,
            evidenweftPath=str(a.ew),prediloomPath=str(a.pl))
rows=[]
with tempfile.TemporaryDirectory(prefix="vr001-") as temp:
    root=Path(temp)
    if not a.unprofiled:
        os.environ["VR_PROFILE_DIR"]=temp
    else:
        os.environ.pop("VR_PROFILE_DIR",None)
    seen=set()
    seen_native=set()
    catalog_hashes={}
    delivered={}
    calls.append(dict(event_index="valid-crop", name="evidence_crop", arguments={}))
    with prior.product(a.plugin/"mcp_stdio.js",a.python,root,[a.media.parent],conf) as (mcp,names):
        for c in calls:
            name,idx=c["name"],c["event_index"]
            args=c["arguments"] if name!="video_open" else {"path":str(a.media)}
            # The R2 crop reasons and panel labels uniquely specify their parents by PTS.
            # R3 crop parent PTS is absent from the public receipt. Keep its actual error.
            if a.round==2 and idx in (76,78):
                args=args | {"evidence_id":delivered["165000"]}
            if a.round==2 and idx==83:
                args=args | {"views":[v | {"evidence_id":delivered[str(pts)]}
                           for v,pts in zip(args["views"],(162300,162400,167000,167100),strict=True)]}
            if idx == "valid-crop":
                args = {"evidence_id": next(iter(delivered.values())), "native_xywh":[20,20,200,100],
                        "scale":2,"reason":"Inspect the first delivered native frame."}
            error,text,images,timing=t.run_call(mcp,name,args)
            delivered.update(prior.FRAME_LINE.findall(text))
            value=prior.decoded(text)
            scope=value.get("computed_scope",{})
            row=dict(event=idx,name=name,error=error,**timing,images=images,
                     evidence=prior.FRAME_LINE.findall(text),demand=prior.demand_delta(root,seen))
            if error:
                row["error_text"]=text.replace(temp,"<run>").replace(str(a.media),"<source>")
            if name=="observation_query":
                row.update(hit=scope.get("demand_cache_hit"),dims=value.get("query_understanding",{}).get("mapped_dimensions"),
                           candidates=t.digest(value.get("candidates")),candidate_count=value.get("candidates",{}).get("total_matching"),
                           bounds=scope.get("bounds_pts"),roi=scope.get("roi_native_xywh"),
                           unknown_hash=t.digest(value.get("uncomputed_scope")))
            for f in root.glob("*.prof"):
                stats=pstats.Stats(str(f)).stats
                row["stages"]={func:{"calls":sum(v[1] for k,v in stats.items() if k[2]==func),
                                      "inclusive_s":round(sum(v[3] for k,v in stats.items() if k[2]==func),5)}
                               for func in ("read_rasters","quality","pair_metrics","_nominate_guarded_roi","nominate","index_demand_source","build_catalog")}
                f.unlink()
            row["native"]=[(f.stem,hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted((root/"cache").rglob("*.png")) if "native" in f.parts]
            row["native"]=[(k,h) for k,h in row["native"] if k not in seen_native]
            seen_native.update(k for k,h in row["native"])
            if name=="observation_query":
                # Logical evidence IDs bind to a random MCP session; retain both PNG hashes.
                for item in value.get("candidates",{}).get("items",[]):
                    original=item.get("original",{})
                    if "evidence_id" in original:
                        assert delivered[str(item["pts"])]==original["evidence_id"]
                        original["evidence_id"]="delivered-at-"+str(item["pts"])
                row["canonical_candidates"]=t.digest(value.get("candidates"))
                for f in (root/"cache").glob("**/requests/*/**/catalog.json"):
                    if f not in catalog_hashes:
                        frames=prior.load(f)["frames"]
                        for frame in frames:
                            src=frame.get("full_resolution_reference",{})
                            if src.get("source_path")==str(a.media):
                                src["source_path"]="<locked-M08>"
                        catalog_hashes[f]=t.digest(frames)
                row["catalogues"]=sorted(catalog_hashes.values())
                row["semantic"]={k:value.get(k) for k in ("candidates","uncomputed_scope")}
                row["semantic"]["scope"]={k:scope.get(k) for k in ("measurements","bounds_pts","roi_native_xywh","actual_computed_region_native_xywh","support_neighborhood_px","ranking_scope","parity_with_global_filtered","global_shared_context")}
                row["semantic"]=t.digest(row["semantic"])
                row["motion_equal"]=dict()
                for feature in (root/"cache").rglob("*-motion.zlib"):
                    import zlib
                    window=feature.name.split("-")[0]
                    regs=list((root/"cache").rglob(f"win-{window}-motion.json"))
                    if len(regs)==1:
                        raw=feature.read_bytes()
                        assert hashlib.sha256(raw[32:]).digest()==raw[:32]
                        row["motion_equal"][window]=json.loads(zlib.decompress(raw[32:]))==prior.load(regs[0])
            if idx=="valid-crop" and a.unprofiled:
                from source_check import check_native_pixels
                row["independent_source"]=check_native_pixels(root/"cache",a.media)
            if idx=="valid-crop":
                row["cache_by_area"]=t.cache(root)
            rows.append(row)
            prior.dump(a.out,rows)
            print(idx,name,error,round(timing["wall_s"],3),row.get("error_text","")[:100],flush=True)
            if name=="video_open" and error:
                raise RuntimeError(row["error_text"])
