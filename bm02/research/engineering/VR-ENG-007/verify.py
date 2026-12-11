"""Evaluate the two frozen D5 product pairs against the predeclared threshold."""
from pathlib import Path
import argparse
import json
import importlib.util

HERE=Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("vr006_verify", HERE.parent/"VR-ENG-006/verify.py")
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
at, check_parity, describe, read_json = prior.at, prior.check_parity, prior.describe, prior.read


def compare_pair(baseline,candidate):
    check_parity(baseline,candidate)
    assert baseline["cache_end"]==candidate["cache_end"]
    assert all(at(baseline,event)["new_demand"]==at(candidate,event)["new_demand"]
               for event in (30,37,"exact-warm","verify-d5"))
    arms=[]
    for result in (baseline,candidate):
        data=describe(result)
        row=data["event_37"]
        arms.append({**{k:row[k] for k in ("wall_s","cpu_s","peak_tree_rss_bytes","cache_after","node_proc_io_delta")},
                     **{k:data[k] for k in ("foreground_compute_wall_s","prefix_wall_s_through_37",
                                            "exact_warm_wall_s","native_images_checked","delivery_transport_images")}})
    b,c=arms
    delta=lambda k:100*(c[k]/b[k]-1)
    gain=-delta("wall_s")
    return {"baseline":b,"candidate":c,"full_query_improvement_pct":gain,"cpu_delta_pct":delta("cpu_s"),
            "rss_delta_pct":delta("peak_tree_rss_bytes"),"threshold_passed":gain>=5,"semantic_parity":True}


def fixture_parity(a,b):
    keys_a=set(a)-{"steps"}
    keys_b=set(b)-{"steps"}
    assert keys_a==keys_b and all(a[k]==b[k] for k in keys_a)
    assert a["candidates"]>=2 and len(set(a["full_catalogue_pts"]))>=2
    assert a["steps"].keys()==b["steps"].keys()
    for label,left in a["steps"].items():
        right=b["steps"][label]
        assert {k:v for k,v in left.items() if k!="timing"}=={k:v for k,v in right.items() if k!="timing"},label
    return {"fixture":a["fixture"],"source_sha256": a["media_sha256"],"ordered_pts":a["full_catalogue_pts"],
            "count":a["candidates"],"keywords_and_evidence_parity":True,
            "evidence_images":len(a["native"]),"full_catalogue_digest":a["full_catalogue_digest"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("results",nargs="?",type=Path,default=HERE/"results")
    args=p.parse_args()
    result={}
    for order in ("ab","ba"):
        b,c=(read_json(args.results/f"{arm}-{order}.json") for arm in ("baseline","candidate"))
        assert b["mode"]==c["mode"]=="history" and not b["profile"] and not c["profile"]
        result[order]=compare_pair(b,c)
    a,b=(read_json(args.results/f"fixture-{arm}.json") for arm in ("baseline","candidate"))
    equivalent=fixture_parity(a,b)
    low=read_json(args.results/"numeric.json")
    base,cand=(read_json(args.results/f"foreground-{arm}.json") for arm in ("baseline","candidate"))
    assert base==cand
    passed=sum(row["threshold_passed"] for row in result.values())
    print(json.dumps({"pairs":result,"semantic_numeric_cases":len(low),"foreground_scenarios":len(base),
                      "nonempty_control":equivalent,"threshold_pairs_passed":passed},indent=2))


if __name__=="__main__":
    main()
