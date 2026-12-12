"""Verify inventory, resummarize traces and validate the no-hook comparisons."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import sys
import tempfile
import subprocess

root = Path(sys.argv[1]).resolve()
study = Path(__file__).resolve().parent


def load(path):
    return json.loads((root/path).read_bytes())


lock = load("EXPERIMENT_LOCK.json")
assert lock["runtime_trees"]["adaptive"] == lock["runtime_trees"]["tested_tip"]
for p in (root/"reference").glob("*.json"):
    doc = load(p)
    index,stats = doc["index"], doc["costs"]
    assert index["source"] == stats["sha256"] == lock["assets"][p.stem+".mp4"]
    assert index["version"] == lock["ffmpeg"]
    assert len(index["types"])==len(index["pts"])==len(index["rgb"])==stats["frames"]
    assert sorted(set(index["pts"])) == index["pts"]
    index["types"]="".join(index["types"])
    assert sha256(json.dumps(index,separators=(",",":")).encode()).hexdigest()==stats["index_digest"]
    if p.stem in ("Short","Long"):
        assert stats["encoder_args"]==lock[p.stem]
        assert 'B' in index["types"] and len({j-i for i,j in zip(index["pts"],index["pts"][1:])})>1

with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    for k in ("reference","raw"):
        (tmp/k).symlink_to(root/k,target_is_directory=True)
    subprocess.run([sys.executable,"-B",study/"analyze.py",tmp],check=True)
    for k in ("PERFORMANCE_BREAKDOWN.json","DECODE_PARITY.json","DECODE_TRACE.jsonl"):
        assert (root/k).read_bytes()==(tmp/k).read_bytes(),k

stats=load("PERFORMANCE_BREAKDOWN.json")
assert len(stats["runs"])==67 and len(stats["medians"])==8
for tag,v in stats["runs"].items():
    data=load("raw/"+tag+".json")
    if tag.endswith("-preflight"):
        continue
    if tag in ("recover-D-1","bad-D-1"):
        rejected=[s.get("rejected") for c in data["calls"] for s in c.get("plan",{}).get("segments",[]) if s["key"]]
        assert rejected==["clock" if tag.startswith("recover") else "rgb"]*4
    else:
        assert not v["rejected"]
    if tag=="bare-E-1":
        assert v["index_fallback"]==4 and v["seeks"]==0
    if tag=="fault-E-1":
        calls={r["event"]:r for r in data["calls"]}
        assert calls['fail']['failed'] and calls['cancel']['failed']
        assert calls['1']['receipt']['windows'][0]['invalid_memo']
        assert not calls['0']['receipt']['windows'][0]['reads']
    if tag.startswith(("M08-","Short-")) and not tag.startswith("M08-A"):
        baseline=stats["runs"][tag.split("-")[0]+"-B-1"]
        for k in ["targets","misses","phaseCorrelate","pair_metrics","warpAffine","support","output"]:
            assert v[k]==baseline[k],(tag,k)
for name,info in load("DELIVERY.json").items():
    arm=load("raw/"+name+"-E-1.json")
    assert info["images"]==next(c["images"] for c in arm["calls"] if c["event"]=="deliver")

plain=load("PLAIN.json")
groups=defaultdict(list)
for tag,v in plain.items():
    name,arm,*_=tag.split("-")
    rows=v["rows"]
    gold=load("raw/"+name+"-B-1.json")
    for r,b in zip(rows,gold["calls"],strict=True):
        for k in ["event","query_digest","catalog","images"]:
            assert r.get(k)==b.get(k),(tag,k)
    assert v["wall"]==sum(r["wall_s"] for r in rows)
    assert v["cpu"]==sum(r["cpu_s"] for r in rows)
    assert v["peak"]==max(r["peak_tree_rss_bytes"] for r in rows)
    groups[name+"-"+arm].append(v)
assert len(groups)==6 and all(len(v)==3 for v in groups.values())
for tag,group in sorted(groups.items()):
    print(tag,*(round(median(r[k] for r in group),5) for k in ("wall","cpu","peak")))
print("PASS: references, physical frames, logical support, injected failures, deliveries and plain MCP")
