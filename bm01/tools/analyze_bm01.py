"""VisuReach-BM01 7-Dimension Metrics, Time-Slices, Curve Integration (AUBC/AUBT), Convergence, and Dual Pareto Analyzer.

Strictly follows BENCHMARK_PROTOCOL.md & METRIC_SPECIFICATION.md / SYSTEM_BENCHMARK_PROTOCOL.md:
- Zero paid LLM calls.
- Separates actually observed discrete checkpoints, ZOH step-hold integration assumptions, and unknown gaps.
- Adds 30/60/120/300/600/900s benefit slices while retaining normalized AUBT as primary time metric.
- Fixes v2.0.1 metric edge cases:
  1. Reconciles parallel tool-call intervals via union (`tool_exec_wall_union_s`) + startup overhead.
  2. Fixes `stop_rationality` to catch `refuted_claims_count > 0` and `redundant_loop_tail`.
  3. Intersects `final_supported_set & fact_pts_hits` in `raw_fact_retention_rate` and separates zero-error run gate.
  4. Distinguishes `full_goal_achievement_elapsed_s` & `clean_goal_achievement_elapsed_s` from partial peak coverage.
  5. Separates initial/paging scan calls from `targeted_blindspot_attempts` and adds convergence tail metrics.
  6. Adds `evidence_discovered_items_count` and flags `P2` mutable path overwrite hazard explicitly.
- Reports both Standard Pareto Frontiers and Zero-Error Strict Pareto Frontiers across Final & Achievable layers.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "corpus" / "TASK_MANIFEST.public.json").read_text(encoding="utf-8") if (ROOT / "corpus" / "TASK_MANIFEST.public.json").exists() else (ROOT / "TASK_MANIFEST.json").read_text(encoding="utf-8"))
LOCK = json.loads((ROOT / "evaluation_sealed" / "EVALUATION_LOCK.json").read_text(encoding="utf-8") if (ROOT / "evaluation_sealed" / "EVALUATION_LOCK.json").exists() else (ROOT / "EVALUATION_LOCK.json").read_text(encoding="utf-8"))

PEAK_USD_PER_M = {
    "inputTokens": Decimal("0.30"),
    "cacheReadTokens": Decimal("0.006"),
    "cacheWriteTokens": Decimal("0.30"),
    "outputTokens": Decimal("1.20"),
}
CNY_PER_USD = Decimal("7.50")

B_REF_CNY = 1.00
B_CAP_CNY = 2.50
T_REF_S = 900.0
TIME_SLICES_S = (30, 60, 120, 300, 600, 900)
THRESHOLDS = (0.25, 0.50, 0.75, 1.00)

DISCRIMINATING_PTS_MS: dict[str, list[tuple[int, int]]] = {
    "T01_static_readout": [(0, 23920)],
    "T02_corner_indicator": [(7960, 12040)],
    "T03_micro_transient": [(14200, 14640)],
    "T04_before_after_occlusion": [(19000, 27920)],
    "T05_relation_evolution": [(4000, 21000)],
    "T06_pan_vs_local": [(13000, 20800)],
    "T07a_endpoints_active": [(5000, 14000)],
    "T07b_endpoints_control": [(9500, 10960)],
    "T08_long_localization": [(162400, 167000)],
    "T09_real_bottle_flip": [(1500, 5000)],
    "T10_m04_reverse_exit": [(18000, 20800)],
    "T11_m09_competing_trajectory": [(1400, 4110)],
    "T12_m01_open_observation": [(7960, 12040)],
}

BLINDSPOT_TOOLS = {
    "source_resample",
    "delivery_request",
    "evidence_crop",
    "change_recheck",
    "amr_refine",
    "amr_scope",
    "compare_object_views",
    "video_zoom",
    "get_moment",
    "ask_video",
    "watch_video",
    "observe_live",
}


def canon_tool_name(name: str | None) -> str:
    return (name or "").removeprefix("mcp__watch_skill__")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def dir_bytes(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0


def cost_cny(usage: dict[str, int]) -> float:
    usd = sum(Decimal(int(usage.get(k, 0) or 0)) * rate for k, rate in PEAK_USD_PER_M.items()) / Decimal(1_000_000)
    return float(usd * CNY_PER_USD)


def extract_delivered_pts_ms(tool_name: str | None, args_str: str | None, text: str) -> list[int]:
    """Extract ACTUAL delivered frame timestamps (ms) from tool output manifests."""
    pts: list[int] = []
    for m in re.finditer(r"\bpts=(\d+)\b", text):
        pts.append(int(m.group(1)))
    if pts:
        return pts

    if "<storyboard" in text or tool_name in ("video_storyboard", "video_zoom"):
        pick_start = bool(args_str and '"pick"' in args_str and '"start"' in args_str)
        pick_end = bool(args_str and '"pick"' in args_str and '"end"' in args_str)
        for m in re.finditer(r"cell\s+\d+[^=]*=\s*(\d{2}):(\d{2}(?:\.\d+)?)-(\d{2}):(\d{2}(?:\.\d+)?)", text):
            t0 = int(m.group(1)) * 60.0 + float(m.group(2))
            t1 = int(m.group(3)) * 60.0 + float(m.group(4))
            tm = t0 if pick_start else (t1 if pick_end else 0.5 * (t0 + t1))
            pts.append(int(round(tm * 1000)))
        return pts

    if "watch-skill" in text or "video_id:" in text or "# Moment" in text or (tool_name or "").startswith("mcp__watch_skill__"):
        for m in re.finditer(r"\(t=(\d{2}):(\d{2}(?:\.\d+)?)\b", text):
            pts.append(int(round((int(m.group(1)) * 60 + float(m.group(2))) * 1000)))
        for m in re.finditer(r"\b(\d{3}\.\d{2})s\b", text):
            pts.append(int(round(float(m.group(1)) * 1000)))
        for m in re.finditer(r"-\s*\[(\d{2}):(\d{2})\]", text):
            pts.append(int(round((int(m.group(1)) * 60 + float(m.group(2))) * 1000)))
        if pts:
            return pts
        if args_str and tool_name in ("mcp__watch_skill__get_moment", "get_moment"):
            try:
                a = json.loads(args_str)
                ts = str(a.get("timestamp", ""))
                sec = (int(ts.split(":")[0]) * 60 + float(ts.split(":")[1])) if ":" in ts else float(ts)
                pts.append(int(round(sec * 1000)))
            except Exception:
                pass
    return pts


def extract_delivered_evidence_ids(text: str) -> list[str]:
    return re.findall(r"\b(?:ev|derived|crop)-[0-9a-f]{8,}\b", text)


def pts_hit_ranges(pts_list: list[int], ranges: list[tuple[int, int]], *, tolerance_ms: int = 0) -> bool:
    for lo, hi in ranges:
        if any((lo - tolerance_ms) <= p <= (hi + tolerance_ms) for p in pts_list):
            return True
    return False


def union_intervals(intervals: list[tuple[float, float]]) -> float:
    """Compute wall-clock union duration of potentially overlapping intervals."""
    if not intervals:
        return 0.0
    ivs = sorted(intervals)
    tot = 0.0
    cur_s, cur_e = ivs[0]
    for s, e in ivs[1:]:
        if s <= cur_e:
            cur_e = max(cur_e, e)
        else:
            tot += max(0.0, cur_e - cur_s)
            cur_s, cur_e = s, e
    tot += max(0.0, cur_e - cur_s)
    return tot


def parse_args_dict(args_str: str | None) -> dict:
    if not args_str:
        return {}
    try:
        obj = json.loads(args_str)
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def count_discovered_items(tname: str, txt: str) -> int:
    """Count candidate evidence/nomination/cut/keyframe items returned by a discovery call."""
    if tname == "catalog_search":
        m = re.match(r"\s*(\d+)\s+frame\(s\)", txt)
        return int(m.group(1)) if m else len(re.findall(r"pts=\d+", txt))
    if tname == "evidence_search":
        return len(re.findall(r"pts=\d+|ev-[0-9a-f]{8,}", txt))
    if tname == "video_probe":
        m = re.search(r"\"cutPoints\"\s*:\s*\[([^\]]*)\]", txt)
        if m and m.group(1).strip():
            return len([x for x in m.group(1).split(",") if x.strip()])
        return 1 if '"duration"' in txt else 0
    if tname in ("change_triggers", "wave_query", "amr_scope", "search_videos"):
        pts_hits = len(re.findall(r"pts=\d+", txt))
        return pts_hits if pts_hits else (1 if ("triggers" in txt or "bounds_pts" in txt) else 0)
    return 0


def step_auc(points: list[tuple[float, float]], limit: float, is_completed: bool, final_u: float | None) -> float | None:
    """Right-continuous non-monotonic normalized step integral over [0, limit] (step_hold_assumption)."""
    if limit <= 0 or not points:
        return None
    pts = sorted(points, key=lambda x: x[0])
    area = 0.0
    prev_x = 0.0
    prev_u = 0.0
    for x, u in pts:
        cx = min(max(x, 0.0), limit)
        if cx > prev_x:
            area += prev_u * (cx - prev_x)
            prev_x = cx
        prev_u = float(u)
        if x >= limit:
            break
    if prev_x < limit:
        tail_u = float(final_u) if (is_completed and final_u is not None) else 0.0
        area += tail_u * (limit - prev_x)
    return round(area / limit, 6)


def benefit_at_time_slice(
    checkpoints: list[dict],
    target_t: float,
    wall_s: float,
    is_completed: bool,
    *,
    clean_only: bool = False,
) -> float | None:
    """Right-continuous step-hold value at time target_t (returns None if crashed before target_t)."""
    if not checkpoints:
        return None
    if not is_completed and target_t > wall_s:
        return None
    val = 0.0
    for cp in sorted(checkpoints, key=lambda r: r["t_s"]):
        if cp["t_s"] <= target_t:
            u = float(cp["supported_fact_coverage"])
            if clean_only and cp["false_claims"] > 0:
                u = 0.0
            val = u
        else:
            break
    return round(val, 4)


def pareto_non_dominated(items: list[dict], u_key: str, t_key: str, c_key: str) -> list[int]:
    """Return indices of non-dominated items for (max U, min T, min C)."""
    nd = []
    for i, a in enumerate(items):
        ua, ta, ca = a[u_key], a[t_key], a[c_key]
        if ua is None or ta is None or ca is None:
            continue
        dominated = False
        for j, b in enumerate(items):
            if i == j:
                continue
            ub, tb, cb = b[u_key], b[t_key], b[c_key]
            if ub is None or tb is None or cb is None:
                continue
            if (ub >= ua and tb <= ta and cb <= ca) and (ub > ua or tb < ta or cb < ca):
                dominated = True
                break
        if not dominated:
            nd.append(i)
    return nd


def analyze_run(run_dir: Path, ledger_entry: dict | None, task_map: dict, lock_tasks: dict) -> dict:
    res = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    rows = [json.loads(l) for l in (run_dir / "sdk-receipts.jsonl").read_bytes().splitlines() if l.strip()]
    evs = [
        (float(r.get("elapsed_seconds") or 0.0), r["notification"]["params"]["event"])
        for r in rows
        if (r.get("notification") or {}).get("method") == "session.event"
    ]

    run_id = run_dir.name
    task_id = res["task_id"]
    cond = res["condition"]
    state = res.get("state", "unknown")
    is_completed = state == "completed"
    src_info = MANIFEST["sources"][task_map[task_id]["source"]]
    video_dur_s = float(src_info["duration_s"])
    task_lock = lock_tasks[task_id]
    n_facts = len(task_lock["verifiable_facts"])
    n_unknowns = len(task_lock["must_remain_unknown"])
    disc_windows = DISCRIMINATING_PTS_MS.get(task_id, [])

    cum_usage = {"inputTokens": 0, "cacheReadTokens": 0, "cacheWriteTokens": 0, "outputTokens": 0}
    cost_at_ev: list[float] = []
    tokens_at_ev: list[int] = []
    pending_llm_t: float | None = None
    first_step_t: float | None = None
    model_wait_s = 0.0
    tool_exec_cumulative_s = 0.0
    tool_intervals: list[tuple[float, float]] = []
    open_tools: dict[str, tuple[float, str, str]] = {}
    model_steps = 0
    tool_calls_count = 0
    exact_call_sigs: Counter[tuple[str, str]] = Counter()
    is_error_count = 0
    internal_failed_count = 0
    exception_recoveries = 0
    p2_shell_escape_calls = 0
    p2_non_visual_aux_calls = 0
    had_recent_error: set[str] = set()
    discovery_count = 0
    discovered_items_count = 0

    blindspot_attempts = 0
    blindspot_valid_acquisitions = 0
    windowed_scan_calls = 0
    targeted_blindspot_attempts = 0
    targeted_blindspot_valid = 0
    refutation_verification_calls = 0
    blindspot_fact_hits: set[str] = set()
    initial_fact_hits: set[str] = set()
    blindspot_seen_initial = False
    last_unique_image_t_s: float | None = None
    last_unique_image_call_idx: int | None = None
    tool_result_times: list[float] = []
    image_delivery_events: list[tuple[float, int, int]] = []
    refutation_call_times: list[float] = []

    delivered_pts_all: list[int] = []
    fact_pts_hits: set[str] = set()
    delivered_ev_map: dict[str, str] = {}  # ev_id -> sha256 or key
    obs_ledger_texts: list[str] = []

    first_image_latency_s: float | None = None
    first_valid_evidence_latency_s: float | None = None
    delivered_images_total = 0
    delivered_with_reply = 0
    seen_hashes = Counter()
    disk_sha_mismatches = 0

    assistant_indices = [i for i, (_, e) in enumerate(evs) if e.get("type") == "assistant/message"]
    last_assist_idx = assistant_indices[-1] if assistant_indices else -1

    for idx, (t, ev) in enumerate(evs):
        et = ev.get("type")
        d = ev.get("data") or {}
        if et in ("request/header", "step/start"):
            if first_step_t is None:
                first_step_t = t
            pending_llm_t = t
        elif et == "assistant/message":
            model_steps += 1
            if pending_llm_t is not None:
                model_wait_s += max(0.0, t - pending_llm_t)
                pending_llm_t = None
            u = d.get("usage") or (d.get("message") or {}).get("usage") or {}
            for k in cum_usage:
                cum_usage[k] += int(u.get(k, 0) or 0)
        elif et == "turn/end" and pending_llm_t is not None:
            model_wait_s += max(0.0, t - pending_llm_t)
            pending_llm_t = None
        elif et == "tool/call":
            tool_calls_count += 1
            cid = str(d.get("callId") or "")
            tname = str(d.get("name") or "")
            canon_t = canon_tool_name(tname)
            targs = str(d.get("arguments") or "")
            args_d = parse_args_dict(targs)
            exact_call_sigs[(canon_t, targs)] += 1
            open_tools[cid] = (t, tname, targs)
            if tname == "observation_record":
                obs_ledger_texts.append(targs)
            if canon_t in ("visual_compare", "compare_object_views", "claim_verify", "change_recheck"):
                refutation_verification_calls += 1
                refutation_call_times.append(t)
            if canon_t == "verify_contract":
                p2_shell_escape_calls += 1
            if cond == "P2" and canon_t not in ("watch_video", "ask_video", "get_moment", "extract_chapters", "list_videos", "check_source", "get_status", "cancel_job"):
                p2_non_visual_aux_calls += 1
            if blindspot_seen_initial and canon_t in BLINDSPOT_TOOLS:
                blindspot_attempts += 1
                is_paging_or_sweep = bool(
                    (canon_t == "source_resample" and int(args_d.get("cursor") or 0) > 0)
                    or (canon_t == "watch_video")
                )
                if is_paging_or_sweep:
                    windowed_scan_calls += 1
                else:
                    targeted_blindspot_attempts += 1
        elif et == "tool/result":
            msg = d.get("message") or {}
            cid = str(d.get("callId") or msg.get("toolCallId") or "")
            t0, tname, targs = open_tools.pop(cid, (t, "", ""))
            canon_t = canon_tool_name(tname)
            args_d = parse_args_dict(targs)
            tool_exec_cumulative_s += max(0.0, t - t0)
            tool_intervals.append((t0, t))
            tool_result_times.append(t)
            is_err = bool(d.get("error") or msg.get("isError"))
            txt = "".join(b.get("text", "") for b in msg.get("content", []) if b.get("type") == "text")
            if is_err:
                is_error_count += 1
                had_recent_error.add(tname)
            elif '"status":"failed"' in txt.replace(" ", ""):
                internal_failed_count += 1
                had_recent_error.add(tname)
            else:
                if tname in had_recent_error:
                    exception_recoveries += 1
                    had_recent_error.discard(tname)

            if not is_err and tname in ("catalog_search", "evidence_search", "wave_query", "change_triggers", "amr_scope", "video_probe", "search_videos"):
                discovery_count += 1
                discovered_items_count += count_discovered_items(tname, txt)

            img_blocks = [b for b in msg.get("content", []) if b.get("type") == "image"]
            later_reply = idx < last_assist_idx
            if img_blocks:
                was_after_initial = blindspot_seen_initial
                if first_image_latency_s is None:
                    first_image_latency_s = round(t, 3)
                if not blindspot_seen_initial:
                    blindspot_seen_initial = True

                new_unique_here = 0
                ev_ids_here = extract_delivered_evidence_ids(txt)
                for b_idx, b in enumerate(img_blocks):
                    delivered_images_total += 1
                    if later_reply:
                        delivered_with_reply += 1
                    att = b.get("attachment") or {}
                    aid = str(att.get("attachmentId") or "")
                    dig = aid.removeprefix("sha256:")
                    if dig:
                        if seen_hashes[dig] == 0:
                            new_unique_here += 1
                        seen_hashes[dig] += 1
                        obj_p = run_dir / "data" / "attachments" / "v1" / "objects" / dig[:2] / dig
                        if not obj_p.exists() or sha256_file(obj_p) != dig:
                            disk_sha_mismatches += 1
                    if b_idx < len(ev_ids_here):
                        delivered_ev_map[ev_ids_here[b_idx]] = dig or ev_ids_here[b_idx]

                if new_unique_here > 0:
                    last_unique_image_t_s = round(t, 3)
                    last_unique_image_call_idx = len(tool_result_times)
                dup_here = len(img_blocks) - new_unique_here
                image_delivery_events.append((t, new_unique_here, dup_here))

                if was_after_initial and (not is_err) and canon_t in BLINDSPOT_TOOLS and later_reply and (new_unique_here > 0 or tname in ("evidence_crop", "compare_object_views")):
                    blindspot_valid_acquisitions += 1
                    is_paging_or_sweep = bool(
                        (canon_t == "source_resample" and int(args_d.get("cursor") or 0) > 0)
                        or (canon_t == "watch_video")
                    )
                    if not is_paging_or_sweep:
                        targeted_blindspot_valid += 1

                pts_here = extract_delivered_pts_ms(tname, targs, txt)
                delivered_pts_all.extend(pts_here)
                tol = 500 if cond == "P2" else (100 if cond == "P1" else 0)
                if later_reply and first_valid_evidence_latency_s is None and pts_hit_ranges(pts_here, disc_windows, tolerance_ms=tol):
                    first_valid_evidence_latency_s = round(t, 3)
                for fobj in task_lock["verifiable_facts"]:
                    lo, hi = fobj["evidence_pts_range"]
                    if pts_hit_ranges(pts_here, [(lo, hi)], tolerance_ms=tol):
                        fact_pts_hits.add(fobj["id"])
                        if not was_after_initial:
                            initial_fact_hits.add(fobj["id"])
                        elif later_reply and canon_t in BLINDSPOT_TOOLS and not is_err:
                            blindspot_fact_hits.add(fobj["id"])

        cost_at_ev.append(round(cost_cny(cum_usage), 5))
        tokens_at_ev.append(sum(cum_usage.values()))

    ru = res.get("usage") or {}
    in_tok = int(ru.get("inputTokens", cum_usage["inputTokens"]))
    cr_tok = int(ru.get("cacheReadTokens", cum_usage["cacheReadTokens"]))
    cw_tok = int(ru.get("cacheWriteTokens", cum_usage["cacheWriteTokens"]))
    out_tok = int(ru.get("outputTokens", cum_usage["outputTokens"]))
    tot_tok = in_tok + cr_tok + cw_tok + out_tok
    final_cny = round(float(res.get("peak_proxy_cny") or cost_cny(ru)), 4)
    wall_s = float(res.get("wall_seconds") or (evs[-1][0] if evs else 0.0))

    raw_comp = ledger_entry["timeline_completeness"] if ledger_entry else ("incomplete" if not is_completed else "endpoint_only")
    cp_rows = []
    for cp in (ledger_entry or {}).get("checkpoints", []):
        ei = int(cp["event_index"])
        t_cp = round(evs[ei][0], 3) if 0 <= ei < len(evs) else wall_s
        c_cp = cost_at_ev[ei] if 0 <= ei < len(cost_at_ev) else final_cny
        sf = cp.get("supported_facts", [])
        cov = round(len(sf) / n_facts, 4) if n_facts else 0.0
        ref_c = int(cp.get("refuted_claims", 0))
        ov_c = int(cp.get("overclaimed_assertions", 0))
        fc = ref_c + ov_c
        unk = cp.get("unknowns_preserved", [])
        cp_rows.append(
            {
                "event_index": ei,
                "kind": cp["kind"],
                "t_s": t_cp,
                "cost_cny": round(min(c_cp, final_cny) if c_cp > 0 else final_cny, 4) if cp["kind"] == "final_answer" else round(c_cp, 4),
                "tokens": tokens_at_ev[ei] if 0 <= ei < len(tokens_at_ev) else tot_tok,
                "supported_facts": sf,
                "supported_fact_coverage": cov,
                "refuted_claims": ref_c,
                "overclaimed_assertions": ov_c,
                "false_claims": fc,
                "unknown_preservation_rate": round(len(unk) / n_unknowns, 4) if n_unknowns else None,
                "note": cp.get("note", ""),
            }
        )

    final_cp = cp_rows[-1] if (cp_rows and cp_rows[-1]["kind"] == "final_answer") else None
    goal_comp = ledger_entry["goal_completion"] if ledger_entry else ("failed" if not is_completed else "unverified")

    # Rigorous observability classification (Item #2: observed checkpoints vs step-hold vs unknown intervals)
    curve_integrable = raw_comp == "observed_continuous"
    unobserved_intervals = []
    max_gap_s = None
    max_gap_ratio = None
    pre_first_pos_unknown_s = None
    if cp_rows:
        times_with_zero = [0.0] + [r["t_s"] for r in cp_rows]
        gaps = [(round(times_with_zero[k], 3), round(times_with_zero[k + 1], 3), round(times_with_zero[k + 1] - times_with_zero[k], 3)) for k in range(len(times_with_zero) - 1)]
        unobserved_intervals = [{"start_s": a, "end_s": b, "duration_s": d} for a, b, d in gaps if d > 0]
        if gaps:
            max_gap_s = max(g[2] for g in gaps)
            max_gap_ratio = round(max_gap_s / wall_s, 4) if wall_s > 0 else None
        pos_cps = [r["t_s"] for r in cp_rows if r["supported_fact_coverage"] > 0]
        pre_first_pos_unknown_s = pos_cps[0] if pos_cps else round(wall_s, 3)

    intermediate_cnt = sum(1 for r in cp_rows if r["kind"] != "final_answer")
    if raw_comp == "incomplete":
        proc_obs = "incomplete"
    elif raw_comp == "endpoint_only":
        proc_obs = "endpoint_only"
    elif raw_comp == "late_ledger_only":
        proc_obs = "late_ledger_only"
    elif intermediate_cnt >= 3 and (max_gap_ratio is not None and max_gap_ratio <= 0.50):
        proc_obs = "dense_contemporaneous_checkpoints"
    else:
        proc_obs = "sparse_contemporaneous_checkpoints"

    pos_rev = None
    neg_rev = None
    first_valid_und_s = None
    time_to_thr: dict[str, float | None] = {str(th): None for th in THRESHOLDS}
    cost_to_thr: dict[str, float | None] = {str(th): None for th in THRESHOLDS}
    clean_time_to_thr: dict[str, float | None] = {str(th): None for th in THRESHOLDS}
    clean_cost_to_thr: dict[str, float | None] = {str(th): None for th in THRESHOLDS}
    benefit_slices = {str(ts): None for ts in TIME_SLICES_S}
    clean_benefit_slices = {str(ts): None for ts in TIME_SLICES_S}
    aubc_1 = None
    aubc_clean_1 = None
    aubc_25 = None
    aubt_900 = None
    aubt_clean_900 = None

    if curve_integrable and cp_rows:
        pos_rev = 0
        neg_rev = 0
        prev_u, prev_fc = 0.0, 0
        for row in cp_rows:
            u = row["supported_fact_coverage"]
            fc = row["false_claims"]
            if u > prev_u or (fc < prev_fc and u >= prev_u):
                pos_rev += 1
            if u < prev_u or fc > prev_fc:
                neg_rev += 1
            prev_u, prev_fc = u, fc
            if first_valid_und_s is None and u > 0 and fc == 0:
                first_valid_und_s = row["t_s"]
            for th in THRESHOLDS:
                key = str(th)
                if time_to_thr[key] is None and u >= th:
                    time_to_thr[key] = row["t_s"]
                    cost_to_thr[key] = row["cost_cny"]
                if clean_time_to_thr[key] is None and u >= th and fc == 0:
                    clean_time_to_thr[key] = row["t_s"]
                    clean_cost_to_thr[key] = row["cost_cny"]

        for ts in TIME_SLICES_S:
            benefit_slices[str(ts)] = benefit_at_time_slice(cp_rows, float(ts), wall_s, is_completed, clean_only=False)
            clean_benefit_slices[str(ts)] = benefit_at_time_slice(cp_rows, float(ts), wall_s, is_completed, clean_only=True)

        final_u = final_cp["supported_fact_coverage"] if final_cp else None
        final_clean_u = (final_u if (final_cp and final_cp["false_claims"] == 0) else 0.0) if final_cp else None
        aubc_1 = step_auc([(r["cost_cny"], r["supported_fact_coverage"]) for r in cp_rows], B_REF_CNY, is_completed, final_u)
        aubc_clean_1 = step_auc(
            [(r["cost_cny"], r["supported_fact_coverage"] if r["false_claims"] == 0 else 0.0) for r in cp_rows],
            B_REF_CNY,
            is_completed,
            final_clean_u,
        )
        aubc_25 = step_auc([(r["cost_cny"], r["supported_fact_coverage"]) for r in cp_rows], B_CAP_CNY, is_completed, final_u)
        aubt_900 = step_auc([(r["t_s"], r["supported_fact_coverage"]) for r in cp_rows], T_REF_S, is_completed, final_u)
        aubt_clean_900 = step_auc(
            [(r["t_s"], r["supported_fact_coverage"] if r["false_claims"] == 0 else 0.0) for r in cp_rows],
            T_REF_S,
            is_completed,
            final_clean_u,
        )

    goal_elapsed_s = None
    full_goal_elapsed_s = None
    clean_goal_elapsed_s = None
    if is_completed and goal_comp in ("complete", "partial"):
        if curve_integrable and cp_rows and final_cp:
            target_u = final_cp["supported_fact_coverage"]
            last_bad = -1
            for k, row in enumerate(cp_rows):
                if row["supported_fact_coverage"] < target_u:
                    last_bad = k
            goal_elapsed_s = cp_rows[min(last_bad + 1, len(cp_rows) - 1)]["t_s"]
        else:
            goal_elapsed_s = wall_s
    if is_completed and goal_comp == "complete":
        full_goal_elapsed_s = goal_elapsed_s
        if final_cp and final_cp["false_claims"] == 0:
            clean_goal_elapsed_s = goal_elapsed_s

    proc_res = res.get("process_resources") or {}
    persistent_b = dir_bytes(run_dir / "data")
    cache_b = dir_bytes(run_dir / "cache")
    watch_b = dir_bytes(run_dir / "watch-data")
    rebuildable_b = cache_b + watch_b

    # Evidence utilization vs correct-understanding final retention (fixed intersection & zero-error separation)
    final_answer_text = str(res.get("answer") or "")
    combined_citation_corpus = final_answer_text + "\n" + "\n".join(obs_ledger_texts)
    cited_ev_ids = {eid for eid in delivered_ev_map if eid in combined_citation_corpus}
    cited_rate = round(len(cited_ev_ids) / len(delivered_ev_map), 4) if delivered_ev_map else None

    final_supported_set = set(final_cp["supported_facts"]) if final_cp else set()
    final_refuted_cnt = final_cp["refuted_claims"] if final_cp else 0
    final_overclaim_cnt = final_cp["overclaimed_assertions"] if final_cp else 0
    final_false_cnt = final_cp["false_claims"] if final_cp else 0
    supported_delivered_hits = final_supported_set & fact_pts_hits
    raw_retention = (
        round(len(supported_delivered_hits) / len(fact_pts_hits), 4)
        if (final_cp and fact_pts_hits)
        else (0.0 if (not is_completed and fact_pts_hits) else None)
    )
    clean_retention = (
        raw_retention if (final_false_cnt == 0) else 0.0
    ) if raw_retention is not None else None

    # Blindspot gaps resolved
    gap_facts_resolved = sorted((blindspot_fact_hits - initial_fact_hits) & final_supported_set)
    retractions_resolved = 0
    if curve_integrable and cp_rows:
        for k in range(1, len(cp_rows)):
            if cp_rows[k]["false_claims"] < cp_rows[k - 1]["false_claims"]:
                retractions_resolved += 1
    blindspot_gaps_resolved = len(gap_facts_resolved) + retractions_resolved

    # Convergence diagnostics
    tool_exec_wall_union_s = round(union_intervals(tool_intervals), 3)
    parallel_tool_overlap_s = round(max(0.0, tool_exec_cumulative_s - tool_exec_wall_union_s), 3)
    startup_overhead_s = round(max(0.0, first_step_t), 3) if first_step_t is not None else None
    post_last_uniq_wall_s = round(max(0.0, wall_s - last_unique_image_t_s), 3) if last_unique_image_t_s is not None else None
    post_last_uniq_calls = (len(tool_result_times) - last_unique_image_call_idx) if last_unique_image_call_idx is not None else None
    post_ach_wall_s = None
    post_ach_cny = None
    calls_after_ach = None
    post_ach_unique_imgs = None
    post_ach_dup_imgs = None
    post_ach_dup_rate = None
    post_ach_verification_calls = None
    if curve_integrable and is_completed and goal_elapsed_s is not None:
        post_ach_wall_s = round(max(0.0, wall_s - goal_elapsed_s), 3)
        calls_after_ach = sum(1 for tr_t in tool_result_times if tr_t > goal_elapsed_s)
        post_ach_unique_imgs = sum(u for (dt, u, _) in image_delivery_events if dt > goal_elapsed_s)
        post_ach_dup_imgs = sum(du for (dt, _, du) in image_delivery_events if dt > goal_elapsed_s)
        post_ach_tot = post_ach_unique_imgs + post_ach_dup_imgs
        post_ach_dup_rate = round(post_ach_dup_imgs / post_ach_tot, 4) if post_ach_tot else 0.0
        post_ach_verification_calls = sum(1 for dt in refutation_call_times if dt > goal_elapsed_s)
        for cp in cp_rows:
            if cp["t_s"] >= goal_elapsed_s - 1e-3:
                post_ach_cny = round(max(0.0, final_cny - cp["cost_cny"]), 4)
                break
    exact_dup_calls = sum(v - 1 for v in exact_call_sigs.values() if v > 1)
    dup_imgs = delivered_images_total - len(seen_hashes)
    dup_img_rate = round(dup_imgs / delivered_images_total, 4) if delivered_images_total else 0.0

    is_redundant_tail = bool(
        (post_last_uniq_wall_s is not None and wall_s > 0 and post_last_uniq_wall_s > 0.45 * wall_s and dup_imgs >= 15)
        or (
            post_ach_wall_s is not None
            and wall_s > 0
            and post_ach_wall_s > 0.50 * wall_s
            and (calls_after_ach or 0) >= 3
            and (post_ach_unique_imgs == 0 or (post_ach_dup_imgs or 0) >= 8 or (post_ach_dup_rate or 0.0) >= 0.30)
        )
    )
    is_productive_post_verify = bool(
        post_ach_wall_s is not None and wall_s > 0 and post_ach_wall_s > 0.50 * wall_s and (calls_after_ach or 0) >= 3 and not is_redundant_tail
    )

    if not is_completed:
        stop_rat = "premature_or_incomplete"
    elif final_refuted_cnt > 0 and final_overclaim_cnt > 0:
        stop_rat = "false_claim_stop_both"
    elif final_overclaim_cnt > 0:
        stop_rat = "overclaim_after_sparse_check"
    elif final_refuted_cnt > 0:
        stop_rat = "false_claim_stop_refuted"
    elif not final_cp or final_cp["supported_fact_coverage"] < 1.0:
        stop_rat = "under_covered_complete"
    elif is_redundant_tail:
        stop_rat = "redundant_loop_tail"
    elif is_productive_post_verify:
        stop_rat = "productive_post_coverage_verification"
    else:
        stop_rat = "rational_complete"

    p2_overwrite = bool(cond == "P2" and (run_dir / "watch-data" / "frames").exists())
    if disk_sha_mismatches > 0:
        citation_status = "failed_hash_mismatch"
    elif p2_overwrite:
        citation_status = "mutable_path_overwrite_hazard"
    elif cond in ("A", "B", "C"):
        citation_status = "pass_immutable_id"
    else:
        citation_status = "pass_unhashed_grid"
    uniq_img_cnt = len(seen_hashes)

    return {
        "run_id": run_id,
        "task_id": task_id,
        "condition": cond,
        "state": state,
        "process_observability": proc_obs,
        "curve_integrable": curve_integrable,
        "observability_diagnostics": {
            "observed_checkpoint_count": len(cp_rows),
            "intermediate_checkpoint_count": intermediate_cnt,
            "pre_first_positive_unknown_window_s": pre_first_pos_unknown_s,
            "max_inter_checkpoint_gap_s": max_gap_s,
            "max_inter_checkpoint_gap_ratio": max_gap_ratio,
            "unobserved_intervals": unobserved_intervals,
            "step_hold_warning": (
                "Dense discrete checkpoints observed; numerical AUC/slices still apply right-continuous ZOH across gaps."
                if proc_obs == "dense_contemporaneous_checkpoints"
                else (
                    "Sparse checkpoints (>50% gap); ZOH model ONLY — do NOT claim full cognitive trajectory was observed."
                    if proc_obs == "sparse_contemporaneous_checkpoints"
                    else f"{proc_obs}: curve integrals and slices unavailable without intermediate public explanations."
                )
            ),
        },
        "unavailable_reasons": {
            "aubc_aubt_and_slices": None if curve_integrable else f"{proc_obs}: missing early/mid contemporaneous public explanations",
            "first_original_frame_latency_s": None if cond in ("A", "B", "C") else "P1 delivers collage PNG / P2 delivers 512px JPEG rather than native original frames",
            "cited_delivered_evidence_rate": None if delivered_ev_map else "No explicit ev-* / derived-* IDs attached by product schema",
            "cpu_and_peak_rss": None if proc_res else "not_instrumented_in_round1_runner",
        },
        "understanding": {
            "goal_completion": goal_comp,
            "supported_fact_coverage": final_cp["supported_fact_coverage"] if final_cp else (0.0 if not is_completed else None),
            "supported_facts_count": len(final_supported_set),
            "total_verifiable_facts": n_facts,
            "refuted_claims_count": final_cp["refuted_claims"] if final_cp else 0,
            "overclaimed_assertions_count": final_cp["overclaimed_assertions"] if final_cp else 0,
            "false_claims_total": final_false_cnt,
            "unknown_preservation_rate": final_cp["unknown_preservation_rate"] if final_cp else None,
            "clean_completion": bool(goal_comp == "complete" and final_cp and final_false_cnt == 0),
        },
        "speed": {
            "first_image_delivery_latency_s": first_image_latency_s,
            "first_original_frame_latency_s": first_image_latency_s if cond in ("A", "B", "C") else None,
            "first_valid_evidence_latency_s": first_valid_evidence_latency_s,
            "first_valid_understanding_latency_s": first_valid_und_s,
            "goal_achievement_elapsed_s": goal_elapsed_s,
            "full_goal_achievement_elapsed_s": full_goal_elapsed_s,
            "clean_goal_achievement_elapsed_s": clean_goal_elapsed_s,
            "natural_termination_elapsed_s": round(wall_s, 3) if is_completed else None,
            "wall_seconds": round(wall_s, 3),
            "startup_overhead_s": startup_overhead_s,
            "model_wait_seconds": round(model_wait_s, 3),
            "tool_exec_seconds": tool_exec_wall_union_s,
            "tool_exec_cumulative_s": round(tool_exec_cumulative_s, 3),
            "parallel_tool_overlap_s": parallel_tool_overlap_s,
            "video_duration_s": video_dur_s,
            "rtf": round(wall_s / video_dur_s, 3) if video_dur_s else None,
            "rtf_model_wait": round(model_wait_s / video_dur_s, 3) if video_dur_s else None,
            "rtf_tool_exec": round(tool_exec_wall_union_s / video_dur_s, 3) if video_dur_s else None,
            "time_to_threshold_s": time_to_thr,
            "clean_time_to_threshold_s": clean_time_to_thr,
            "benefit_at_t_s": benefit_slices,
            "clean_benefit_at_t_s": clean_benefit_slices,
        },
        "cost": {
            "peak_proxy_cny": final_cny,
            "peak_proxy_usd": round(float(res.get("peak_proxy_usd") or (final_cny / 7.5)), 6),
            "slot_cap_cny": res.get("slot_cap_cny"),
            "slot_budget_overshoot_cny": res.get("slot_budget_overshoot_cny"),
            "in_flight_llm_on_close": res.get("in_flight_llm_on_close"),
            "inputTokens": in_tok,
            "cacheReadTokens": cr_tok,
            "cacheWriteTokens": cw_tok,
            "outputTokens": out_tok,
            "totalTokens": tot_tok,
            "model_steps": model_steps,
            "tool_calls": tool_calls_count,
            "images_delivered": delivered_images_total,
            "unique_images_delivered": uniq_img_cnt,
            "duplicate_images": delivered_images_total - uniq_img_cnt,
            "cost_to_threshold_cny": cost_to_thr,
            "clean_cost_to_threshold_cny": clean_cost_to_thr,
        },
        "evidence": {
            "discovery_tool_calls": discovery_count,
            "evidence_discovered_items_count": discovered_items_count,
            "target_fact_pts_coverage_rate": round(len(fact_pts_hits) / n_facts, 4) if n_facts else 0.0,
            "facts_with_delivered_pts": sorted(fact_pts_hits),
            "delivered_image_reply_rate": round(delivered_with_reply / delivered_images_total, 4) if delivered_images_total else None,
            "cited_delivered_evidence_rate": cited_rate,
            "raw_fact_retention_rate": raw_retention,
            "zero_error_gate_retention_rate": clean_retention,
            "correct_understanding_final_retention_rate": clean_retention,
        },
        "autonomy": {
            "blindspot_attempts": blindspot_attempts,
            "blindspot_valid_evidence_acquisitions": blindspot_valid_acquisitions,
            "blindspot_gaps_resolved": blindspot_gaps_resolved,
            "windowed_scan_calls": windowed_scan_calls,
            "targeted_blindspot_attempts": targeted_blindspot_attempts,
            "targeted_blindspot_valid_acquisitions": targeted_blindspot_valid,
            "refutation_verification_calls": refutation_verification_calls,
            "blindspot_facts_newly_captured": gap_facts_resolved,
            "last_unique_image_t_s": last_unique_image_t_s,
            "post_last_unique_wall_s": post_last_uniq_wall_s,
            "post_last_unique_tool_calls": post_last_uniq_calls,
            "post_achievement_wall_s": post_ach_wall_s,
            "post_achievement_cny": post_ach_cny,
            "post_achievement_unique_imgs": post_ach_unique_imgs,
            "post_achievement_dup_imgs": post_ach_dup_imgs,
            "post_achievement_dup_rate": post_ach_dup_rate,
            "post_achievement_verification_calls": post_ach_verification_calls,
            "exact_duplicate_tool_calls": exact_dup_calls,
            "duplicate_image_rate": dup_img_rate,
            "positive_revisions": pos_rev,
            "negative_revisions": neg_rev,
            "resource_efficiency": {
                "unique_images_per_tool_call": round(uniq_img_cnt / tool_calls_count, 3) if tool_calls_count else 0.0,
                "facts_per_unique_image": round(len(final_supported_set) / uniq_img_cnt, 4) if uniq_img_cnt else None,
                "facts_per_cny": round(len(final_supported_set) / final_cny, 3) if final_cny > 0 else None,
                "facts_per_wall_minute": round(len(final_supported_set) / (wall_s / 60.0), 3) if wall_s > 0 else None,
                "note": "Resource efficiency only; true goal-conditioned efficiency is reserved for same-video different-goal pairs (T01 vs T02 on M01).",
            },
            "stop_rationality": stop_rat,
        },
        "reliability": {
            "natural_completion": is_completed,
            "tool_errors_is_error": is_error_count,
            "tool_errors_internal_failed": internal_failed_count,
            "tool_errors_total": is_error_count + internal_failed_count,
            "disk_attachment_sha_mismatches": disk_sha_mismatches,
            "citation_integrity_pass": disk_sha_mismatches == 0,
            "citation_integrity_status": citation_status,
            "p2_frame_path_overwrite_note": p2_overwrite,
            "p2_shell_escape_verify_contract_calls": p2_shell_escape_calls,
            "p2_shell_escape_active": bool(cond == "P2" and p2_shell_escape_calls > 0),
            "p2_non_visual_aux_calls": p2_non_visual_aux_calls if cond == "P2" else 0,
            "exception_recoveries": exception_recoveries,
        },
        "resources": {
            "cpu_user_seconds": proc_res.get("cpu_user_seconds"),
            "cpu_system_seconds": proc_res.get("cpu_system_seconds"),
            "cpu_total_seconds": proc_res.get("cpu_total_seconds"),
            "peak_rss_mb": proc_res.get("peak_rss_mb"),
            "persistent_data_bytes": persistent_b,
            "rebuildable_cache_bytes": rebuildable_b,
            "cache_bytes": cache_b,
            "watch_data_bytes": watch_b,
        },
        "curves": {
            "aubc_norm_1_0_cny": aubc_1,
            "aubc_clean_1_0_cny": aubc_clean_1,
            "aubc_norm_2_5_cny": aubc_25,
            "aubt_norm_900s": aubt_900,
            "aubt_clean_900s": aubt_clean_900,
            "checkpoints": cp_rows,
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=Path("<LOCAL_VBM01_RUNTIME>/runs"))
    ap.add_argument("--ledger", type=Path, default=ROOT / "evaluations" / "round1_checkpoint_ledger.json")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "evaluations" / "round1_metrics")
    args = ap.parse_args()

    task_map = {t["task_id"]: t for t in MANIFEST["tasks"]}
    lock_tasks = LOCK["tasks"]
    ledger_doc = json.loads(args.ledger.read_text(encoding="utf-8")) if args.ledger.exists() else {"runs": {}}
    ledger_runs = ledger_doc.get("runs", {})

    run_metrics = []
    for rd in sorted(args.runs_dir.iterdir()):
        if rd.is_dir() and (rd / "result.json").exists() and (rd / "sdk-receipts.jsonl").exists():
            run_metrics.append(analyze_run(rd, ledger_runs.get(rd.name), task_map, lock_tasks))

    # Unified Standard + Zero-Error Strict Pareto Frontiers at BOTH Final & Achievable levels (Item #6)
    tasks_present = sorted({r["task_id"] for r in run_metrics})
    pareto_by_task = {}
    pareto_membership: dict[str, dict[str, bool]] = {}

    for tid in tasks_present:
        task_runs = [r for r in run_metrics if r["task_id"] == tid]

        # 1. Final Outcome candidates (completed deliverables only)
        final_pts = []
        for r in task_runs:
            if r["reliability"]["natural_completion"] and r["understanding"]["supported_fact_coverage"] is not None:
                final_pts.append({
                    "run_id": r["run_id"],
                    "condition": r["condition"],
                    "u": r["understanding"]["supported_fact_coverage"],
                    "t_s": r["speed"]["wall_seconds"],
                    "c_cny": r["cost"]["peak_proxy_cny"],
                    "false_claims": r["understanding"]["false_claims_total"],
                    "clean_completion": r["understanding"]["clean_completion"],
                })
        nd_final_std = set(pareto_non_dominated(final_pts, "u", "t_s", "c_cny"))

        zero_err_final_pts = [dict(pt) for pt in final_pts if pt["false_claims"] == 0]
        nd_final_zero_rel = set(pareto_non_dominated(zero_err_final_pts, "u", "t_s", "c_cny"))
        zero_err_ids = {zero_err_final_pts[i]["run_id"] for i in nd_final_zero_rel}

        for idx, pt in enumerate(final_pts):
            pt["is_standard_pareto"] = idx in nd_final_std
            pt["is_zero_error_strict_pareto"] = pt["run_id"] in zero_err_ids
            pareto_membership[pt["run_id"]] = {
                "standard": pt["is_standard_pareto"],
                "zero_error_strict": pt["is_zero_error_strict_pareto"],
            }

        # 2. In-Observation Achievable candidates (positive checkpoints across runs)
        ach_pts = []
        for r in task_runs:
            for cp in r["curves"]["checkpoints"]:
                if cp["supported_fact_coverage"] <= 0.0:
                    continue
                ach_pts.append({
                    "run_id": r["run_id"],
                    "condition": r["condition"],
                    "kind": cp["kind"],
                    "event_index": cp["event_index"],
                    "u": cp["supported_fact_coverage"],
                    "t_s": cp["t_s"],
                    "c_cny": cp["cost_cny"],
                    "false_claims": cp["false_claims"],
                })
        nd_ach_std = pareto_non_dominated(ach_pts, "u", "t_s", "c_cny")
        ach_zero_pts = [dict(pt) for pt in ach_pts if pt["false_claims"] == 0]
        nd_ach_zero = pareto_non_dominated(ach_zero_pts, "u", "t_s", "c_cny")

        pareto_by_task[tid] = {
            "final_outcome_candidates": final_pts,
            "final_outcome_standard_pareto": [final_pts[i] for i in sorted(nd_final_std)],
            "final_outcome_zero_error_strict_pareto": [zero_err_final_pts[i] for i in sorted(nd_final_zero_rel)],
            "in_observation_achievable_standard_pareto": [ach_pts[i] for i in nd_ach_std],
            "in_observation_achievable_zero_error_strict_pareto": [ach_zero_pts[i] for i in nd_ach_zero],
        }

    for r in run_metrics:
        pm = pareto_membership.get(r["run_id"], {"standard": False, "zero_error_strict": False})
        r["pareto"] = {
            "is_final_standard_pareto": pm["standard"],
            "is_final_zero_error_strict_pareto": pm["zero_error_strict"],
        }

    # Aggregate by condition (no arbitrary weights)
    by_cond = {}
    for cond in sorted({r["condition"] for r in run_metrics}):
        sub = [r for r in run_metrics if r["condition"] == cond]
        aubc_vals = [r["curves"]["aubc_norm_1_0_cny"] for r in sub if r["curves"]["aubc_norm_1_0_cny"] is not None]
        aubt_vals = [r["curves"]["aubt_norm_900s"] for r in sub if r["curves"]["aubt_norm_900s"] is not None]
        first_img_vals = [r["speed"]["first_image_delivery_latency_s"] for r in sub if r["speed"]["first_image_delivery_latency_s"] is not None]
        first_valid_vals = [r["speed"]["first_valid_evidence_latency_s"] for r in sub if r["speed"]["first_valid_evidence_latency_s"] is not None]
        wall_comp = [r["speed"]["natural_termination_elapsed_s"] for r in sub if r["speed"]["natural_termination_elapsed_s"] is not None]
        mean_slices = {}
        for ts in TIME_SLICES_S:
            vals = [r["speed"]["benefit_at_t_s"][str(ts)] for r in sub if r["speed"]["benefit_at_t_s"][str(ts)] is not None]
            mean_slices[str(ts)] = round(sum(vals) / len(vals), 4) if vals else None
        by_cond[cond] = {
            "runs": len(sub),
            "natural_completions": sum(1 for r in sub if r["reliability"]["natural_completion"]),
            "clean_completions": sum(1 for r in sub if r["understanding"]["clean_completion"]),
            "total_refuted_claims": sum(r["understanding"]["refuted_claims_count"] for r in sub),
            "total_overclaimed": sum(r["understanding"]["overclaimed_assertions_count"] for r in sub),
            "total_cny": round(sum(r["cost"]["peak_proxy_cny"] for r in sub), 4),
            "total_tokens": sum(r["cost"]["totalTokens"] for r in sub),
            "total_wall_s": round(sum(r["speed"]["wall_seconds"] for r in sub), 3),
            "mean_rtf": round(sum(r["speed"]["rtf"] for r in sub) / len(sub), 3),
            "mean_first_image_s": round(sum(first_img_vals) / len(first_img_vals), 3) if first_img_vals else None,
            "mean_first_valid_evidence_s": round(sum(first_valid_vals) / len(first_valid_vals), 3) if first_valid_vals else None,
            "mean_natural_wall_s": round(sum(wall_comp) / len(wall_comp), 3) if wall_comp else None,
            "aubc_available_runs": len(aubc_vals),
            "mean_aubc_1_0": round(sum(aubc_vals) / len(aubc_vals), 4) if aubc_vals else None,
            "mean_aubt_900s": round(sum(aubt_vals) / len(aubt_vals), 4) if aubt_vals else None,
            "mean_benefit_at_t_s": mean_slices,
            "blindspot_attempts": sum(r["autonomy"]["blindspot_attempts"] for r in sub),
            "blindspot_valid_evidence_acquisitions": sum(r["autonomy"]["blindspot_valid_evidence_acquisitions"] for r in sub),
            "blindspot_gaps_resolved": sum(r["autonomy"]["blindspot_gaps_resolved"] for r in sub),
            "total_tool_errors_is_error": sum(r["reliability"]["tool_errors_is_error"] for r in sub),
            "total_tool_errors_internal_failed": sum(r["reliability"]["tool_errors_internal_failed"] for r in sub),
            "total_persistent_data_bytes": sum(r["resources"]["persistent_data_bytes"] for r in sub),
            "total_rebuildable_cache_bytes": sum(r["resources"]["rebuildable_cache_bytes"] for r in sub),
        }

    compat = {
        "protocol_version": "2.0.1-cp01-round2-frozen",
        "runs_total": len(run_metrics),
        "process_observability_counts": dict(Counter(r["process_observability"] for r in run_metrics)),
        "field_availability": {
            "cost_and_mutually_exclusive_tokens": f"{len(run_metrics)}/{len(run_metrics)}",
            "speed_first_image_and_wall_rtf": f"{len(run_metrics)}/{len(run_metrics)}",
            "speed_first_original_frame": f"{sum(1 for r in run_metrics if r['speed']['first_original_frame_latency_s'] is not None)}/{len(run_metrics)} (unavailable for P1/P2 non-native images)",
            "speed_first_valid_evidence": f"{sum(1 for r in run_metrics if r['speed']['first_valid_evidence_latency_s'] is not None)}/{len(run_metrics)}",
            "aubc_aubt_and_time_slices": f"{sum(1 for r in run_metrics if r['curve_integrable'])}/{len(run_metrics)} (strictly unavailable where intermediate public explanations absent)",
            "evidence_cited_rate": f"{sum(1 for r in run_metrics if r['evidence']['cited_delivered_evidence_rate'] is not None)}/{len(run_metrics)}",
            "resources_persistent_and_cache_disk": f"{len(run_metrics)}/{len(run_metrics)}",
            "resources_cpu_and_peak_rss": f"{sum(1 for r in run_metrics if r['resources']['cpu_total_seconds'] is not None)}/{len(run_metrics)}",
        },
    }

    args.out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "schema": "visureach-bm01.metrics-report.v2.0.1",
        "normalization": {"b_ref_cny": B_REF_CNY, "b_cap_cny": B_CAP_CNY, "t_ref_s": T_REF_S, "time_slices_s": list(TIME_SLICES_S)},
        "compatibility_audit": compat,
        "by_condition": by_cond,
        "pareto_by_task": pareto_by_task,
        "runs": run_metrics,
    }
    (args.out_dir / "bm01_metrics_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (args.out_dir / "compatibility_audit.json").write_text(
        json.dumps(compat, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (args.out_dir / "pareto_frontiers.json").write_text(
        json.dumps(pareto_by_task, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    csv_cols = [
        "run_id", "task_id", "condition", "state", "process_observability", "curve_integrable",
        "max_inter_checkpoint_gap_s", "pre_first_positive_unknown_window_s",
        "goal_completion", "supported_fact_coverage", "refuted_claims_count", "overclaimed_assertions_count",
        "unknown_preservation_rate", "clean_completion",
        "is_final_standard_pareto", "is_final_zero_error_strict_pareto",
        "first_image_delivery_latency_s", "first_original_frame_latency_s", "first_valid_evidence_latency_s",
        "first_valid_understanding_latency_s", "goal_achievement_elapsed_s", "full_goal_achievement_elapsed_s",
        "clean_goal_achievement_elapsed_s", "natural_termination_elapsed_s",
        "wall_seconds", "startup_overhead_s", "model_wait_seconds", "tool_exec_seconds",
        "tool_exec_cumulative_s", "parallel_tool_overlap_s", "rtf",
        "u_30s", "u_60s", "u_120s", "u_300s", "u_600s", "u_900s",
        "peak_proxy_cny", "inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens", "totalTokens",
        "model_steps", "tool_calls", "images_delivered", "unique_images_delivered", "duplicate_images", "duplicate_image_rate",
        "evidence_discovered_items_count", "target_fact_pts_coverage_rate", "delivered_image_reply_rate",
        "cited_delivered_evidence_rate", "raw_fact_retention_rate", "zero_error_gate_retention_rate",
        "correct_understanding_final_retention_rate",
        "blindspot_attempts", "blindspot_valid_evidence_acquisitions", "blindspot_gaps_resolved",
        "windowed_scan_calls", "targeted_blindspot_attempts", "targeted_blindspot_valid_acquisitions",
        "refutation_verification_calls", "last_unique_image_t_s", "post_last_unique_wall_s",
        "post_last_unique_tool_calls", "post_achievement_wall_s", "post_achievement_cny",
        "post_achievement_unique_imgs", "post_achievement_dup_imgs", "post_achievement_dup_rate",
        "post_achievement_verification_calls", "exact_duplicate_tool_calls",
        "positive_revisions", "negative_revisions", "unique_images_per_tool_call", "facts_per_cny", "stop_rationality",
        "tool_errors_is_error", "tool_errors_internal_failed", "p2_shell_escape_verify_contract_calls", "p2_shell_escape_active", "p2_non_visual_aux_calls", "citation_integrity_pass", "citation_integrity_status",
        "cpu_total_seconds", "peak_rss_mb", "persistent_data_bytes", "rebuildable_cache_bytes",
        "aubc_norm_1_0_cny", "aubc_clean_1_0_cny", "aubt_norm_900s", "aubt_clean_900s",
    ]
    with (args.out_dir / "per_run_metrics.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_cols)
        w.writeheader()
        for r in run_metrics:
            sl = r["speed"]["benefit_at_t_s"]
            flat = {
                "run_id": r["run_id"],
                "task_id": r["task_id"],
                "condition": r["condition"],
                "state": r["state"],
                "process_observability": r["process_observability"],
                "curve_integrable": r["curve_integrable"],
                "max_inter_checkpoint_gap_s": r["observability_diagnostics"]["max_inter_checkpoint_gap_s"],
                "pre_first_positive_unknown_window_s": r["observability_diagnostics"]["pre_first_positive_unknown_window_s"],
                **r["understanding"],
                **r["pareto"],
                **{k: r["speed"][k] for k in (
                    "first_image_delivery_latency_s", "first_original_frame_latency_s", "first_valid_evidence_latency_s",
                    "first_valid_understanding_latency_s", "goal_achievement_elapsed_s", "full_goal_achievement_elapsed_s",
                    "clean_goal_achievement_elapsed_s", "natural_termination_elapsed_s", "wall_seconds",
                    "startup_overhead_s", "model_wait_seconds", "tool_exec_seconds", "tool_exec_cumulative_s",
                    "parallel_tool_overlap_s", "rtf",
                )},
                "u_30s": sl["30"], "u_60s": sl["60"], "u_120s": sl["120"],
                "u_300s": sl["300"], "u_600s": sl["600"], "u_900s": sl["900"],
                **{k: r["cost"][k] for k in ("peak_proxy_cny", "inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens", "totalTokens", "model_steps", "tool_calls", "images_delivered", "unique_images_delivered", "duplicate_images")},
                **{k: r["evidence"][k] for k in (
                    "evidence_discovered_items_count", "target_fact_pts_coverage_rate", "delivered_image_reply_rate",
                    "cited_delivered_evidence_rate", "raw_fact_retention_rate", "zero_error_gate_retention_rate",
                    "correct_understanding_final_retention_rate",
                )},
                **{k: r["autonomy"][k] for k in (
                    "blindspot_attempts", "blindspot_valid_evidence_acquisitions", "blindspot_gaps_resolved",
                    "windowed_scan_calls", "targeted_blindspot_attempts", "targeted_blindspot_valid_acquisitions",
                    "refutation_verification_calls", "last_unique_image_t_s", "post_last_unique_wall_s",
                    "post_last_unique_tool_calls", "post_achievement_wall_s", "post_achievement_cny",
                    "post_achievement_unique_imgs", "post_achievement_dup_imgs", "post_achievement_dup_rate",
                    "post_achievement_verification_calls", "exact_duplicate_tool_calls", "duplicate_image_rate",
                    "positive_revisions", "negative_revisions", "stop_rationality",
                )},
                "unique_images_per_tool_call": r["autonomy"]["resource_efficiency"]["unique_images_per_tool_call"],
                "facts_per_cny": r["autonomy"]["resource_efficiency"]["facts_per_cny"],
                **{k: r["reliability"][k] for k in ("tool_errors_is_error", "tool_errors_internal_failed", "p2_shell_escape_verify_contract_calls", "p2_shell_escape_active", "p2_non_visual_aux_calls", "citation_integrity_pass", "citation_integrity_status")},
                **{k: r["resources"][k] for k in ("cpu_total_seconds", "peak_rss_mb", "persistent_data_bytes", "rebuildable_cache_bytes")},
                **{k: r["curves"][k] for k in ("aubc_norm_1_0_cny", "aubc_clean_1_0_cny", "aubt_norm_900s", "aubt_clean_900s")},
            }
            w.writerow({k: ("unavailable" if flat.get(k) is None else flat.get(k)) for k in csv_cols})

    print(f"Analyzed {len(run_metrics)} runs -> {args.out_dir}")
    print("Compatibility audit:", json.dumps(compat, ensure_ascii=False))


if __name__ == "__main__":
    main()
