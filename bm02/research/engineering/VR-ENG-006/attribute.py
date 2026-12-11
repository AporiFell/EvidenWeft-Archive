"""Build mutually exclusive stage totals from a D5-only cProfile artifact."""
from pathlib import PurePath
import pstats


def report(path):
    entries = pstats.Stats(str(path)).stats

    def select(name, basename=None):
        return [v for (file, _, fn), v in entries.items()
                if name == fn and (basename is None or PurePath(file).name == basename)]

    def summed(name, basename=None):
        matches = select(name, basename)
        return {"calls": sum(v[1] for v in matches), "self_s": sum(v[2] for v in matches),
                "cumulative_s": sum(v[3] for v in matches)}

    names = {
        "index": ("index_demand_source", "indexing.py"),
        "rasters": ("read_rasters", "demand.py"),
        "pak_read": ("_load_pak_ordinals", "demand.py"),
        "pak_save": ("_save_pak_batch", "demand.py"),
        "quality": ("quality", "core.py"),
        "nominate": ("nominate", "nominate.py"),
        "foreground": ("foreground", "nominate.py"),
        "motion": ("charts", "nominate.py"),
        "object_nominations": ("object_observations", "nominate.py"),
        "pair_nominations": ("pair_observations", "nominate.py"),
        "feature_read_write": ("__call__", "window_features.py"),
        "merge": ("merge", "select.py"),
        "catalogue": ("build_catalog", "catalog.py"),
        "write_json": ("write_json", "demand.py"),
        "bridge": ("_demand_compute", "ic01_bridge.py"),
    }
    parts = {k: summed(*match) for k, match in names.items()}
    secs = {k: v["cumulative_s"] for k,v in parts.items()}
    write_direct = 0
    for (file, _, name), v in entries.items():
        if name != "write_json" or PurePath(file).name != "demand.py":
            continue
        for (parent_file, _, parent), edge in v[4].items():
            if (PurePath(parent_file).name, parent) in {
                ("indexing.py", "index_demand_source"), ("ic01_bridge.py", "_demand_compute"),
            }:
                write_direct += edge[3]
    # The computations run beneath WindowFeatures.__call__, which itself also
    # reads/decompresses cache entries and serializes newly computed entries.
    stage = {
        "raster_io_decode": secs["rasters"],
        "frame_quality": secs["quality"],
        "foreground_core": secs["foreground"],
        "motion_core": secs["motion"],
        "feature_cache_io_codec_dispatch": secs["feature_read_write"] - secs["foreground"] - secs["motion"],
        "object_and_pair_nominations": secs["object_nominations"] + secs["pair_nominations"],
        "merge_and_order_nominations": secs["merge"],
        "materialize_catalogue": secs["catalogue"],
        "nomination_manifest_and_completion_json": write_direct,
    }
    stage["bridge_unattributed"] = secs["bridge"] - sum(stage.values())
    assert min(stage.values()) > -0.001 and secs["index"] > 0 and secs["bridge"] > 0

    children = {}
    for (file, _, name), value in entries.items():
        for (caller_file, _, caller_name), edge in value[4].items():
            if (PurePath(caller_file).name, caller_name) == ("nominate.py", "foreground"):
                key = f"{PurePath(file).name}:{name}"
                count = children.setdefault(key, {"calls": 0, "wall_s": 0.0})
                count["calls"] += edge[1]
                count["wall_s"] += edge[3]
    fg_sorted = sorted(children.items(),key=lambda pair:pair[1]["wall_s"],reverse=True)
    return {"inclusive_functions": parts, "bridge_disjoint_wall_s": stage,
            "foreground_direct_callees_top": dict(fg_sorted[:16]),
            "foreground_remaining_self_and_other_s": secs["foreground"] - sum(v["wall_s"] for _,v in fg_sorted[:16])}
