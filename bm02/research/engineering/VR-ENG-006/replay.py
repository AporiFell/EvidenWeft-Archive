"""Attribute frozen D5 through the real Linux static MCP product."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from attribute import report

MEDIA = "02ec5a0867074edfeca1fdf26059519f2f1e62edcc2ddcc0d09d817a80375799"
INCLUDE = (14, 16, 21, 23, 28, 30, 35, 37, 47, 87, 89)
COUNTERS = {"rchar", "wchar", "syscr", "syscw", "read_bytes", "write_bytes", "cancelled_write_bytes"}


def io(pid):
    return {k: int(v) for k,v in (line.split(":",1) for line in Path(f"/proc/{pid}/io").read_text().splitlines())
            if k in COUNTERS}


def counts(cache):
    patterns = {"D5_nominations": "*-D5.json", "foreground": "*-foreground.zlib",
                "motion": "*-motion.zlib", "analysis_raster_paks": "*.pak", "native_png": "frame_*.png"}
    result = {}
    for key, pattern in patterns.items():
        files = [p for p in cache.rglob(pattern) if key != "native_png" or p.parent.name == "native"]
        result[key] = {"files": len(files), "bytes": sum(p.stat().st_size for p in files)}
    return result


def scoped_calls(trace, mode):
    for call in trace["calls"]:
        idx = call["event_index"]
        if idx not in INCLUDE or (idx in (30,35) and mode == "cold"):
            continue
        if idx == 37 and mode == "foreground":
            yield "foreground-prelude", call["name"], call["arguments"] | {"dimension":"D1"}
        yield idx, call["name"], call["arguments"]
        if idx == 37:
            yield "exact-warm", call["name"], call["arguments"]
            yield "verify-d5", "observation_query", {
                "goal":"Inspect measured conflicts and retain unknown boundaries.", "dimensions":["D5"],
                "bounds_pts":[0,240000], "page_size":24,
            }


def sanitize(value, root, source):
    if isinstance(value, dict):
        return {key:sanitize(v,root,source) for key,v in value.items()}
    if isinstance(value, list):
        return [sanitize(v,root,source) for v in value]
    if isinstance(value, str):
        return value.replace(str(source),"<M08>").replace(str(root),"<run>")
    return value


def catalog_result(text, prior):
    head, suffix = text.split(" Visual coverage: ", 1)
    start = head.rfind("\n") + 1
    version = json.loads(head[start:])
    data, end = json.JSONDecoder().raw_decode(suffix)
    assert data["catalogue"]["capabilities"] == ["D5"], data
    scope = data["catalogue"]
    scope.pop("computation", None)
    return {"rendered_frame_page_sha256": prior.sha(head[:start].encode()),
            "scope_sha256":prior.sha(json.dumps(data,sort_keys=True).encode()),
            "rendered_pts":[int(v) for v in re.findall(r"pts=(\d+)",head[:start])],
            "tail_unknown_note_sha256":prior.sha(suffix[end:].encode()),
            "reported_version_keys":sorted(version)}


def feature_rows(cache, seen):
    telemetry = []
    for path in sorted(cache.rglob("window-features.json")):
        if path not in seen:
            seen.add(path)
            telemetry.extend(json.loads(path.read_bytes()))
    windows = []
    for record in telemetry:
        if record["feature"] == "foreground" or not windows:
            windows.append({})
        target = windows[-1]
        # A motion-only D2 request contains one motion record per support window.
        if record["feature"] in target:
            windows.append({})
            target = windows[-1]
        target[record["feature"]] = record
    return windows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=lambda s:Path(s).resolve())
    p.add_argument("out", type=Path)
    p.add_argument("--mode",required=True,choices=("history","cold","foreground"))
    p.add_argument("--profile",action="store_true")
    a=p.parse_args()
    sys.path[:0]=[str(a.work/"inputs/bm01/research/isi-02/tools"),
                  str(Path(__file__).resolve().parents[1]/"VR-ENG-001")]
    import telemetry
    from source_check import check_native_pixels
    prior=telemetry.prior
    source=a.work/"M08.mp4"
    assert hashlib.sha256(source.read_bytes()).hexdigest()==MEDIA
    historical=next(v for v in prior.load(a.work/"receipts-t08.json")["runs"]
                    if v["run_id"]=="T08_long_localization__C__R3")
    config = dict(isi02FeatureStorage="zlib",isi02LazyTriggerRasters=True,unobservedAxis=True,
                  evidenweftPath=str(a.work/"ew-baseline"),prediloomPath=str(a.work/"pl"))
    output = {"mode":a.mode,"profile":a.profile,"source_sha256":MEDIA,"rows":[]}
    with TemporaryDirectory(prefix="vr006-") as temp:
        root=Path(temp)
        cache=root/"cache"
        if a.profile:
            os.environ.update(PYTHONPATH=str(Path(__file__).with_name("probe").resolve()),
                              VR006_PROFILE_DIR=temp)
        published=set()
        features=set()
        discovered=set()
        with prior.product(a.work/"visureach/video_observer_offline060/mcp_stdio.js",
                           a.work/".venv/bin/python",root,[source.parent],config) as (mcp,names):
            for idx, name, call in scoped_calls(historical,a.mode):
                assert name in names
                args = {"path":str(source)} if idx==14 else dict(call)
                before_cache=counts(cache) if idx in (37,"exact-warm") else None
                begin=io(mcp.proc.pid)
                error,text,images,timing=telemetry.run_call(mcp,name,args)
                end=io(mcp.proc.pid)
                assert error == (idx in (87,89)), (idx,error,text[:150])
                row={"event":idx,"tool":name,**timing,"error":error,"image_sha256":images,
                     "evidence_pts":[int(pts) for pts,_ in prior.FRAME_LINE.findall(text)],
                     "node_proc_io_delta":{k:end[k]-v for k,v in begin.items()},
                     "new_demand":prior.demand_delta(root,published),
                     "per_window_feature_io":feature_rows(cache,features)}
                if error:
                    row["error_text"]=sanitize(text,root,source)
                if idx in (37,"exact-warm"):
                    row["d5_page"]=catalog_result(text,prior)
                    row["cache_before"]=before_cache
                    row["cache_after"]=counts(cache)
                if idx=="verify-d5":
                    v=json.loads(re.sub(r"\bev-[a-f0-9]+\b","<same-session-evidence-id>",text))
                    row["uncomputed_scope"]=v["uncomputed_scope"]
                    row["d5_candidates_sha256"]=telemetry.digest(v["candidates"])
                    row["d5_measurement"]=v["computed_scope"]["measurements"]["dimensions"]["D5"]
                    row["output_pts_count"]=v["computed_scope"]["output_pts_count"]
                for artifact in (cache).glob("**/requests/*/complete.json"):
                    if artifact not in discovered:
                        discovered.add(artifact)
                        doc=json.loads(artifact.read_bytes())
                        if doc.get("catalogue",{}).get("coverage",{}).get("capabilities")==["D5"]:
                            doc=json.loads((artifact.parent/"catalog.json").read_bytes())
                            row["full_d5_catalogue_sha256"]=telemetry.digest(sanitize(doc,root,source))
                            row["full_d5_catalogue_frames"]=len(doc["frames"])
                for file in root.glob("*.prof"):
                    assert idx==37 and "profile_attribution" not in row, idx
                    row["profile_attribution"]=report(file)
                    row["profile_interval"]=json.loads(file.with_suffix(".meta").read_bytes())
                    file.unlink()
                output["rows"].append(row)
                prior.dump(a.out,output)
                print(a.mode,a.profile,idx,round(timing["wall_s"],4),error,flush=True)
        native=list(cache.rglob("native/frame_*.png"))
        output["native_png_hashes"]={f.stem:prior.sha(f.read_bytes()) for f in sorted(native)}
        output["source_rgb"]=check_native_pixels(cache,source)
        assert all(r["equal"] for r in output["source_rgb"])
        output["cache_end"]=counts(cache)
        output["complete"]=True
        prior.dump(a.out,output)


if __name__=="__main__":
    main()
