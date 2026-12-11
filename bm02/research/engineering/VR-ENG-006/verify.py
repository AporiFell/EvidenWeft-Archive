"""Verify D5 coverage, evidence, and numerical attribution; summarize repeated runs."""
import argparse
from pathlib import Path
import json
from statistics import median

HERE = Path(__file__).resolve().parent
MODES = ("history", "cold", "foreground")


def read(path):
    return json.loads(path.read_bytes())


def at(result, event):
    row, = [r for r in result["rows"] if r["event"] == event]
    return row


def check_parity(a, b):
    keys = ("d5_page","full_d5_catalogue_sha256","full_d5_catalogue_frames","image_sha256")
    assert all(at(a,37)[k] == at(b,37)[k] for k in keys)
    assert a["native_png_hashes"] == b["native_png_hashes"]
    assert a["source_rgb"] == b["source_rgb"]
    for event in (23,28,47,87,89):
        left,right=(at(c,event) for c in (a,b))
        assert all(left.get(k)==right.get(k) for k in
                   ("image_sha256","evidence_pts","error","error_text")), event
    left,right=(at(c,"verify-d5") for c in (a,b))
    assert all(left[k]==right[k] for k in ("d5_candidates_sha256","d5_measurement","output_pts_count"))
    # Cross-arm dependency warmups differ on per-dimension prior work. Preserve
    # each disclosed list in the receipt and compare all other unknowns exactly.
    other_unknown=lambda row: {k:v for k,v in row["uncomputed_scope"].items() if k!="uncomputed_dimensions"}
    assert other_unknown(left)==other_unknown(right)


def check_previous(rep):
    """Anchor native deliveries and recovery errors to the existing 001 R3 replay."""
    rows = read(HERE.parent/"VR-ENG-001/results/u3b.json")
    for event in (23,28,47,87,89):
        historical = next(r for r in rows if r["event"]==event)
        fresh = at(rep,event)
        assert historical["images"] == fresh["image_sha256"]
        assert [int(pts) for pts,_ in historical["evidence"]] == fresh["evidence_pts"]
        assert historical["error"] == fresh["error"]
        if fresh["error"]:
            assert historical["error_text"] == fresh["error_text"]


def describe(rep):
    main=at(rep,37)
    repeat=at(rep,"exact-warm")
    assert rep["complete"] and main["d5_page"]==repeat["d5_page"]
    assert not repeat["new_demand"] and not repeat["per_window_feature_io"]
    assert len(main["new_demand"])==1
    assert all(main["new_demand"][0][k]==v for k,v in (
        ("type","catalogue"),("capabilities",["D5"]),("requested_pts",[0,240000]),("support",2400),("output",2400)))
    assert not main["image_sha256"] and not repeat["image_sha256"]
    assert len(rep["native_png_hashes"])==len(rep["source_rgb"])
    verify=at(rep,"verify-d5")
    assert verify["output_pts_count"]==2400 and verify["d5_measurement"]["status"]=="computed"
    assert "D5" not in verify["uncomputed_scope"]["uncomputed_dimensions"]
    assert verify["uncomputed_scope"]["uncomputed_relations"]
    assert len(main["per_window_feature_io"])==8
    expected={
        "history":{"motion":"hit","foreground":"miss"},
        "cold":{"motion":"miss","foreground":"miss"},
        "foreground":{"motion":"hit","foreground":"hit"},
    }[rep["mode"]]
    for window in main["per_window_feature_io"]:
        assert {feature:row["status"] for feature,row in window.items()}==expected
    assert main["new_demand"][0]["stages"]["raster_emitted_by_decoder"]==(2400 if rep["mode"]=="cold" else 0)
    check_previous(rep)
    background_time=sum(w["foreground"].get("compute_ns",0) for w in main["per_window_feature_io"])/1e9
    fields=("wall_s","cpu_s","peak_tree_rss_bytes","node_proc_io_delta","cache_after","per_window_feature_io",
            "new_demand","profile_attribution","profile_interval","cache_before")
    result={"event_37":{k:main[k] for k in fields if k in main},
            "exact_warm_wall_s":repeat["wall_s"],
            "foreground_compute_wall_s":background_time,
            "foreground_pct_of_event":100*background_time/main["wall_s"],
            "compute_for_support_frames":verify["output_pts_count"],
            "d5_catalogue_rows":main["full_d5_catalogue_frames"],
            "prefix_wall_s_through_37":sum(r["wall_s"] for r in rep["rows"][:rep["rows"].index(main)+1]),
            "delivery_calls_wall_s":sum(at(rep,e)["wall_s"] for e in (23,28,47)),
            "delivery_transport_images":sum(len(at(rep,e)["image_sha256"]) for e in (23,28,47)),
            "native_images_checked":len(rep["source_rgb"])}
    if rep["mode"]=="foreground":
        result["d1_prelude_wall_s"]=at(rep,"foreground-prelude")["wall_s"]
        result["d1_prelude_foreground_compute_s"]=sum(
            w["foreground"]["compute_ns"] for w in at(rep,"foreground-prelude")["per_window_feature_io"])/1e9
    if rep["profile"]:
        result["outside_profiled_bridge_wall_s"]=main["wall_s"]-sum(
            main["profile_attribution"]["bridge_disjoint_wall_s"].values())
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",nargs="?",type=Path,default=HERE/"results")
    p=parser.parse_args()
    base=read(p.results/"history-a.json")
    results={}
    for mode in MODES:
        paths={tag:p.results/f"{mode}-{tag}.json" for tag in ("a","b","profile")}
        raw={tag:read(path) for tag,path in paths.items()}
        for tag, result in raw.items():
            assert result["profile"]==(tag=="profile") and result["mode"]==mode
            check_parity(base,result)
        trials={tag:describe(result) for tag,result in raw.items()}
        walls=[trials[k]["event_37"]["wall_s"] for k in ("a","b")]
        # Different runs, not a precise paired profiler overhead estimate.
        results[mode]={"runs":trials,"native_wall_range_s":[min(walls),max(walls)],
                       "profiled_minus_native_median_wall_s":trials["profile"]["event_37"]["wall_s"]-median(walls)}
    print(json.dumps({"cases":results,"parity":"matched","epoch_class":"offline_linux_static_MCP",
                      "production_candidate":None,"provider_requests":0},indent=2))


if __name__=="__main__":
    main()
