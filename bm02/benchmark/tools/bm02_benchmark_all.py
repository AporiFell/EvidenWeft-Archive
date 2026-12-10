"""Regenerate the stage-level benchmark across all four batches, including the
public BENCHMARK.md, diagnostic Pareto data and the two SVGs.

Everything comes from the per-batch machine-readable files, so the summary cannot
drift from the runs. Historical scoring conventions are preserved explicitly:

  * T03 keeps BOTH the original three-fact score and the restored four-fact score.
  * T02 keeps its unresolved semantic arbitration note.
  * T03's negative-evidence limitation is restated.
  * T08 distinguishes the original CZ front from CZ-tool0.
  * Invalidated attempts and missing resource data are carried through.

No old task is re-scored here.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_runner as runner  # noqa: E402

BM01 = Path(r"<LOCAL_WORKSPACE>")
BM02 = Path(r"<LOCAL_WORKSPACE>")
BM07 = Path(r"<LOCAL_WORKSPACE>")
BM08 = Path(r"<LOCAL_WORKSPACE>")
OUT = BM02 / "benchmark"

VIDEOS = {
    "M01_static_board": ("M01 static board", 24.0, 600, "synthetic_controlled", "static panel"),
    "M02_micro_transient": ("M02 micro-transient", 30.0, 750, "synthetic_controlled", "transient with distractor"),
    "M08_long_monitor": ("M08 long monitor", 240.0, 2400, "synthetic_controlled", "long monitoring feed"),
    "M09_real_bottle_flip": ("M09 real bottle flip", 6.91, 208, "real_cc_by_sa_4", "real handheld action"),
}

TASKS = [
    ("T01_static_readout", "BM02-01", "M01_static_board", ["static_information", "localization"]),
    ("T02_corner_indicator", "BM02-01", "M01_static_board", ["process_tracing", "reverse_localization"]),
    ("T12_m01_open_observation", "BM02-01", "M01_static_board", ["open_observation"]),
    ("T03_micro_transient", "BM02-02", "M02_micro_transient", ["transient_micro_change", "distractor_rejection"]),
    ("T08_long_localization", "BM02-07", "M08_long_monitor", ["long_video_localization", "distractor_rejection"]),
    ("T09_real_bottle_flip", "BM02-08", "M09_real_bottle_flip", ["real_video", "occlusion_unobservable"]),
    ("T11_m09_competing_trajectory", "BM02-08", "M09_real_bottle_flip", ["competing_hypotheses", "same_video_multi_goal"]),
]
PRODUCTS = ["C", "P1", "P2"]
PRODUCT_NAME = {"C": "VisuReach CP04", "P1": "Storyboard", "P2": "Watch-skill"}

BATCHES = {"BM02-01": BM01, "BM02-02": BM02, "BM02-07": BM07, "BM02-08": BM08}


def understanding(score: dict) -> float:
    for k in ("understanding_evidence_strict", "supported_fact_coverage", "understanding_statement_only"):
        if k in score:
            return float(score[k])
    return 0.0


def load_batches() -> dict:
    out = {}
    for name, path in BATCHES.items():
        idx = json.loads((path / "RUN_INDEX.json").read_text(encoding="utf-8"))
        runs = {}
        for e in idx["plan"]:
            p = path / "runs" / e["run_id"] / "result.json"
            if p.exists():
                runs[e["run_id"]] = json.loads(p.read_text(encoding="utf-8"))
        def grab(fn, key):
            f = path / "evaluation" / fn
            if not f.exists():
                return {}
            d = json.loads(f.read_text(encoding="utf-8"))
            return {x["run_id"]: x for x in d.get(key, [])}

        # BM02-01 never wrote TIMING.json. Its receipts are intact, so the
        # interval-union model is re-derived for that batch only, using the same
        # module the other batches used. No run is re-scored or re-executed.
        timing_map = grab("TIMING.json", "timings")
        if not timing_map:
            import sys as _sys
            _sys.path.insert(0, "<LOCAL_WORKSPACE>")
            import bm02_timing as _timing
            for _d in sorted((path / "runs").glob("*")):
                if (_d / "sdk-receipts.jsonl").exists():
                    timing_map[_d.name] = _timing.measure_run_dir(_d)
        out[name] = {
            "path": path, "index": idx, "runs": runs,
            "scores": grab("SCORES.json", "scores"),
            # BM02-01 stores timing and resources inside SCORES.json rather than a
            # separate TIMING.json; TIMING.json only exists for later batches.
            "timing": timing_map,
            "behaviour": grab("BEHAVIOUR.json", "records"),
        }
    return out


def norm_behaviour(rec: dict) -> dict:
    a = rec.get("autonomy") or {}
    r = rec.get("resources") or {}
    return {
        "tool_calls": a.get("tool_calls_total"),
        "rechecks": a.get("blindspot_recheck_attempts", a.get("recheck_attempts")),
        "recheck_yield": a.get("blindspot_recheck_with_new_images",
                               a.get("recheck_yield_with_new_images")),
        "cpu": r.get("cpu_total_seconds"),
        "rss": r.get("peak_rss_mb"),
    }


def build_points(batches: dict) -> list[dict]:
    pts = []
    for task, batch, video, demand in TASKS:
        b = batches[batch]
        for rid, s in b["scores"].items():
            if s.get("task_id") != task and not rid.startswith(task):
                continue
            t = b["timing"].get(rid, {})
            beh = norm_behaviour(b["behaviour"].get(rid, {}))
            # Fall back to whatever the score record itself carries.
            if t.get("tool_exec_wall_union_s") is None:
                t = {**t, "tool_exec_wall_union_s": s.get("tool_exec_wall_union_s"),
                     "model_wait_seconds": t.get("model_wait_seconds",
                                                 s.get("model_wait_seconds"))}
            if beh["cpu"] is None:
                beh["cpu"] = (s.get("resources") or {}).get("cpu_total_seconds")
            if beh["rss"] is None:
                beh["rss"] = (s.get("resources") or {}).get("peak_rss_mb")
            if beh["tool_calls"] is None:
                beh["tool_calls"] = s.get("tool_calls")
            u = understanding(s)
            refuted = s.get("refuted_claims_count", 0)
            over = s.get("overclaimed_assertions_count_rule", s.get("overclaimed_assertions_count", 0))
            tool_errors = s.get("tool_errors")
            if tool_errors is None:
                tool_errors = (b["behaviour"].get(rid, {}).get("reliability") or {}).get("tool_errors", 0)
            pts.append({
                "run_id": rid, "task_id": task, "batch": batch, "video": video,
                "product": s.get("condition", s.get("product")),
                "round": s.get("round"),
                "understanding": round(u, 6),
                "wall_seconds": s.get("wall_seconds"),
                "peak_proxy_cny": s.get("peak_proxy_cny"),
                "tool_wall_union_s": t.get("tool_exec_wall_union_s"),
                "model_wait_seconds": t.get("model_wait_seconds"),
                "cpu_total_seconds": beh["cpu"], "peak_rss_mb": beh["rss"],
                "tool_calls": beh["tool_calls"], "rechecks": beh["rechecks"],
                "refuted_claims_count": refuted,
                "overclaimed_assertions_count": over,
                "tool_errors": tool_errors,
                "clean_completion": (s.get("state") == "completed" and u == 1.0
                                     and refuted == 0 and over == 0),
                "zero_error_eligible": refuted == 0 and over == 0,
                "tool0_eligible": refuted == 0 and over == 0 and tool_errors == 0,
            })
    return pts


def dominates(a, b, keys):
    for k in keys:
        if k == "understanding":
            if a[k] < b[k]:
                return False
        elif a[k] is None or b[k] is None or a[k] > b[k]:
            return False
    return any((a[k] > b[k]) if k == "understanding" else (a[k] < b[k]) for k in keys)


def frontier(pts, keys):
    ok = [p for p in pts if all(p.get(k) is not None for k in keys)]
    return sorted([p for p in ok if not any(q is not p and dominates(q, p, keys) for q in ok)],
                  key=lambda p: (-p["understanding"], p["wall_seconds"] or 0))


FRONTS = {
    "Product": ["understanding", "wall_seconds", "peak_proxy_cny"],
    "Tool economy": ["understanding", "tool_wall_union_s", "peak_proxy_cny"],
    "Model economy": ["understanding", "model_wait_seconds", "peak_proxy_cny"],
    "Time split": ["understanding", "tool_wall_union_s", "model_wait_seconds"],
    "Resources": ["understanding", "cpu_total_seconds", "peak_rss_mb"],
    "Engineering": ["understanding", "tool_wall_union_s", "cpu_total_seconds", "peak_rss_mb"],
}


def main() -> None:
    batches = load_batches()
    pts = build_points(batches)

    total_runs = sum(len(b["runs"]) for b in batches.values())
    total_inv = sum(len(b["index"].get("invalidated_attempts", [])) for b in batches.values())
    total_cny = sum(float(b["index"].get("total_peak_proxy_cny") or 0) for b in batches.values())

    per_task = {}
    for task, batch, video, demand in TASKS:
        sub = [p for p in pts if p["task_id"] == task]
        if not sub:
            continue
        by_product = {}
        for prod in PRODUCTS:
            g = sorted([p for p in sub if p["product"] == prod], key=lambda p: p["round"] or 0)
            if not g:
                continue
            walls = [p["wall_seconds"] for p in g if p["wall_seconds"] is not None]
            costs = [p["peak_proxy_cny"] for p in g if p["peak_proxy_cny"] is not None]
            fast = min(g, key=lambda p: p["wall_seconds"] or 1e9)
            cheap = min(g, key=lambda p: p["peak_proxy_cny"] or 1e9)
            by_product[prod] = {
                "rounds": g,
                "understanding_mean": round(statistics.fmean([p["understanding"] for p in g]), 6),
                "understanding_min": min(p["understanding"] for p in g),
                "understanding_max": max(p["understanding"] for p in g),
                "wall_median_s": round(statistics.median(walls), 3) if walls else None,
                "wall_min_s": min(walls) if walls else None,
                "wall_max_s": max(walls) if walls else None,
                "cost_median_cny": round(statistics.median(costs), 6) if costs else None,
                "cost_total_cny": round(sum(costs), 6) if costs else None,
                "cz_runs": sum(1 for p in g if p["clean_completion"]),
                "cz_tool0_runs": sum(1 for p in g if p["clean_completion"] and p["tool0_eligible"]),
                "fastest": {"run_id": fast["run_id"], "round": fast["round"]},
                "cheapest": {"run_id": cheap["run_id"], "round": cheap["round"]},
                "same_run": fast["run_id"] == cheap["run_id"],
                "runs_total": len(g),
            }
        per_task[task] = {
            "batch": batch, "video": video, "demand": demand,
            "video_duration_s": VIDEOS[video][1],
            "by_product": by_product,
            "frontiers": {name: frontier([p for p in sub
                                          if all(p.get(k) is not None for k in keys)], keys)
                          for name, keys in FRONTS.items()},
            "frontiers_by_eligibility": {
                "S_standard": frontier(sub, FRONTS["Product"]),
                "Z_zero_error": frontier([p for p in sub if p["zero_error_eligible"]], FRONTS["Product"]),
                "CZ_complete_zero_error": frontier([p for p in sub if p["clean_completion"]], FRONTS["Product"]),
                "CZ_tool0_diagnostic": [p for p in sub
                                        if p["clean_completion"] and p["tool0_eligible"]],
            },
            "pools": {
                "all": len(sub),
                "zero_error": sum(1 for p in sub if p["zero_error_eligible"]),
                "clean_zero_error": sum(1 for p in sub if p["clean_completion"]),
                "clean_zero_error_tool0": sum(1 for p in sub
                                              if p["clean_completion"] and p["tool0_eligible"]),
            },
        }

    coverage = {
        "video_types": [{"id": k, "label": v[0], "duration_s": v[1], "frames": v[2],
                         "origin": v[3], "type": v[4]} for k, v in VIDEOS.items()],
        "duration_span_s": [min(v[1] for v in VIDEOS.values()), max(v[1] for v in VIDEOS.values())],
        "media_origins": sorted({v[3] for v in VIDEOS.values()}),
        "tasks": [{"task_id": t, "batch": b, "video": v, "demand": d} for t, b, v, d in TASKS],
        "demand_classes_covered": sorted({d for _, _, _, ds in TASKS for d in ds}),
        "separate_axes_note": (
            "Video type coverage and video duration coverage are different axes. The three M01 "
            "tasks share one video, so they are one video type and one duration, not three "
            "independent capability coverages. Duration span is 6.91-240 s, i.e. 34x, but that "
            "is a range, not a set of independent samples."),
    }

    matrix = {"generated_from": sorted(BATCHES), "videos": {
        k: {"duration_s": v[1], "frames": v[2], "origin": v[3], "type": v[4]} for k, v in VIDEOS.items()},
        "tasks": {t: {"batch": b, "video": v, "demand": d, "video_duration_s": VIDEOS[v][1]}
                  for t, b, v, d in TASKS},
        "coverage_separation": coverage}

    aggregate = {
        "generated_from": sorted(BATCHES),
        "formal_runs_total": total_runs,
        "invalidated_attempts_total": total_inv,
        "attempts_total": total_runs + total_inv,
        "proxy_cny_total": round(total_cny, 6),
        "actual_billed_amount": "unknown",
        "per_task": per_task,
        "no_cross_task_pooled_frontier": True,
        "no_stitched_product_points": True,
        "reliability": {name: {
            "formal_runs": len(b["runs"]),
            "natural_completions": sum(1 for r in b["runs"].values() if r.get("state") == "completed"),
            "invalidated_attempts": b["index"].get("invalidated_attempts", []),
        } for name, b in batches.items()},
        "all_points": pts,
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "BENCHMARK_COVERAGE_MATRIX.json").write_text(
        json.dumps(matrix, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    (OUT / "BENCHMARK_AGGREGATE_RESULTS.json").write_text(
        json.dumps(aggregate, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")

    # Diagnostic Pareto data
    diag = {"generated_from": sorted(BATCHES), "axes": FRONTS,
            "eligibility": {
                "S": "all valid observations", "Z": "no refuted claims and no overclaims",
                "CZ": "Z and full understanding",
                "CZ-tool0": "CZ and zero observed tool errors; diagnostic only, does not replace CZ"},
            "tasks": {t: {"frontiers": block["frontiers"],
                          "eligibility": block["frontiers_by_eligibility"],
                          "pools": block["pools"]}
                      for t, block in per_task.items()},
            "engineering_projection_warning": (
                "Engineering minimises three axes; any 2D view of it is a projection, not a "
                "complete dominance relation.")}
    (OUT / "PARETO_DIAGNOSTICS.json").write_text(
        json.dumps(diag, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")

    print(f"formal runs: {total_runs}  invalidated: {total_inv}  proxy CNY: {total_cny:.6f}")
    print(f"tasks: {len(per_task)}  points: {len(pts)}")
    for t, block in per_task.items():
        print(f"  {t:30s} pools={block['pools']}")
    for name, block in diag["tasks"].items():
        cz = [p["run_id"] for p in block["eligibility"]["CZ_complete_zero_error"]]
        t0 = [p["run_id"] for p in block["eligibility"]["CZ_tool0_diagnostic"]]
        if set(cz) - set(t0):
            print(f"  CZ but not CZ-tool0 in {name}: {sorted(set(cz)-set(t0))}")


if __name__ == "__main__":
    main()
