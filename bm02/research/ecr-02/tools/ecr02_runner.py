"""ECR-02 batch runner.

Reuses the verified BM02-01 runner and the ECR-01 two-condition overlay. The only
change from ECR-01 is the B-group addendum: mandatory evidence-commitment tables
instead of a permissive evidence-state table.

Two-stage protocol (§4 of the task):
  1. Zero-paid preflight (existing runner --preflight).
  2. One B adoption preflight run, which must be judged before any formal run.
     This runner never decides adoption itself; the analysis tool does, and only
     after that may formal runs be dispatched with --run-formal.

Frozen identity:
  media   M09_real_bottle_flip, sha256 9468eef...72789, 6.91 s
  task    T09_real_bottle_flip verbatim
  route   deepseek-account / deepseek-flash / max / 32768
  order   R1 A->B, R2 B->A, R3 A->B
"""
from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path("<LOCAL_WORKSPACE>")))

import bm02_profile as profile_mod  # noqa: E402
import bm02_runner as runner  # noqa: E402

BATCH_ROOT = Path("<LOCAL_WORKSPACE>")

runner.BM02_ROOT = BATCH_ROOT
runner.RUNS_ROOT = BATCH_ROOT / "runs"
runner.PREFLIGHT_ROOT = BATCH_ROOT / "preflight"
runner.RUN_INDEX = BATCH_ROOT / "RUN_INDEX.json"
runner.LOG_DIR = BATCH_ROOT / "logs"

runner.MEDIA = BATCH_ROOT / "media" / "bm01_real_bottle_flip.webm"
runner.MEDIA_SHA256 = "9468eefac873f6c065b57c3f61f3d62ee89e35581881eedafb00c15092d72789"
runner.MEDIA_DURATION_S = 6.91
runner.MEDIA_FRAME_COUNT = 208
runner.MEDIA_FIRST_PTS = 3

runner.TASKS = ["T09_real_bottle_flip"]
runner.TASK_MANIFEST_EXTRACT = HERE / "ecr02_tasks.json"
runner.TASK_ROUND_SHIFT = {"T09_real_bottle_flip": 0}
runner.PRODUCTS = ["A", "B"]

profile_mod.PRODUCTS["A"] = {
    "label": "VisuReach CP04 (ECR-02 condition A: raw baseline)",
    "version": "0.7.0-rc.3 / EvidenWeft 0.7.0rc3 / PrediLoom 0.4.0rc1",
}
profile_mod.PRODUCTS["B"] = {
    "label": "VisuReach CP04 (ECR-02 condition B: evidence commitment)",
    "version": "0.7.0-rc.3 / EvidenWeft 0.7.0rc3 / PrediLoom 0.4.0rc1",
}

_orig_build_profile = profile_mod.build_profile


def build_profile(condition, run_dir, probe_script=None, probe_config=None):
    mapped = "C" if condition in ("A", "B") else condition
    return _orig_build_profile(mapped, run_dir, probe_script, probe_config)


profile_mod.build_profile = build_profile
runner.profile_mod.build_profile = build_profile
runner.PREFLIGHT_PROBE = HERE / "ecr02_preflight_probe.mjs"

ADDENDUM = (HERE / "ecr02_condition_b.md").read_text(encoding="utf-8")

FROZEN_ORDER = {1: ["A", "B"], 2: ["B", "A"], 3: ["A", "B"]}
ADOPTION_RUN_ID = "T09_real_bottle_flip__B__PF"


def formal_plan() -> list[dict]:
    plan = []
    for round_no in (1, 2, 3):
        for condition in FROZEN_ORDER[round_no]:
            plan.append({
                "run_id": f"T09_real_bottle_flip__{condition}__R{round_no}",
                "task_id": "T09_real_bottle_flip", "condition": condition, "round": round_no,
            })
    return plan


def prompt_for(task: dict, common: str, condition: str) -> str:
    base = runner.build_prompt(task, common)
    return base if condition == "A" else base + "\n\n" + ADDENDUM


def dispatch_one(condition: str, round_no: int, slot_cap: Decimal, run_id: str | None = None) -> dict:
    """Single run with condition-aware prompt and an explicit run id."""
    tasks, common = runner.load_tasks()
    rid = run_id or f"T09_real_bottle_flip__{condition}__R{round_no}"
    prompt = prompt_for(tasks["T09_real_bottle_flip"], common, condition)
    runner.update_index_entry(rid, status="running", started_at=runner.now_iso())
    print(f"[RUN] {rid}  prompt_bytes={len(prompt.encode())}", flush=True)
    # run_one derives its directory from run_id_for(); pin it so the adoption
    # preflight writes to its own directory instead of a formal run's slot.
    original = runner.run_id_for
    runner.run_id_for = lambda t, c, n, _rid=rid: _rid
    try:
        result = runner.run_one("T09_real_bottle_flip", condition, round_no, prompt, slot_cap)
    finally:
        runner.run_id_for = original
    print(f"  -> state={result['state']} stop={result['stop']} calls={result['tool_calls']} "
          f"wall={result['wall_seconds']}s cny={result['peak_proxy_cny']:.4f}", flush=True)
    return result


def run_adoption_preflight(cap: float) -> None:
    tasks, _ = runner.load_tasks()
    idx = runner.load_index()
    entry = next((e for e in idx["plan"] if e["run_id"] == ADOPTION_RUN_ID), None)
    if entry is None:
        idx["plan"].append({
            "run_id": ADOPTION_RUN_ID, "task_id": "T09_real_bottle_flip",
            "condition": "B", "round": 0, "status": "not_started",
            "role": "adoption_preflight_not_counted_in_formal_six",
        })
    runner.save_index(idx)
    try:
        res = dispatch_one("B", 0, Decimal(str(cap)), run_id=ADOPTION_RUN_ID)
        runner.update_index_entry(ADOPTION_RUN_ID, status=res["state"],
                                  wall_seconds=res["wall_seconds"],
                                  peak_proxy_cny=res["peak_proxy_cny"])
    except Exception as e:  # noqa: BLE001
        runner.update_index_entry(ADOPTION_RUN_ID, status="runner_fault", failure_reason=str(e))
        print(f"  !! runner fault: {e}", flush=True)


def run_formal(cap: float, max_runs: int | None) -> None:
    """Formal six only after adoption has been judged positively by ecr02_adoption.py."""
    gate = BATCH_ROOT / "evaluation" / "ADOPTION_GATE.json"
    if not gate.exists():
        raise SystemExit("ABORT: adoption gate missing; run the adoption preflight and ecr02_adoption.py first")
    g = json.loads(gate.read_text(encoding="utf-8")) if (json := __import__("json")) else None
    if not g.get("adopted") and not g.get("partial_adoption_continue"):
        raise SystemExit("ABORT: adoption gate says NOT adopted; formal runs must not start")

    idx = runner.load_index()
    runner.save_index(idx)
    done = {e["run_id"] for e in idx["plan"] if e["status"] == "completed"}
    spent = sum(float(e.get("peak_proxy_cny") or 0) for e in idx["plan"]
                if e["status"] == "completed")
    executed = 0
    for item in formal_plan():
        if max_runs is not None and executed >= max_runs:
            print("[STOP] reached --max-runs", flush=True)
            return
        rid = item["run_id"]
        if rid in done:
            continue
        rd = runner.RUNS_ROOT / rid
        if (rd / "dispatch.json").exists() and not (rd / "result.json").exists():
            runner.update_index_entry(rid, status="interrupted", failure_reason="dispatch without result")
            continue
        if spent >= cap:
            print(f"[STOP] cap reached CNY {spent:.4f}", flush=True)
            return
        slot = min(Decimal("1.20"), Decimal(str(cap - spent)))
        if slot <= Decimal("0.05"):
            print("[STOP] remaining too small", flush=True)
            return
        try:
            res = dispatch_one(item["condition"], item["round"], slot)
            spent += res["peak_proxy_cny"]
            executed += 1
        except Exception as e:  # noqa: BLE001
            runner.update_index_entry(rid, status="failed", failure_reason=f"{type(e).__name__}: {e}")
            executed += 1


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--adoption", action="store_true")
    parser.add_argument("--run-formal", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--max-runs", type=int, default=None)
    parser.add_argument("--cap-cny", type=float, default=8.0)
    args = parser.parse_args()
    BATCH_ROOT.mkdir(parents=True, exist_ok=True)
    for d in (runner.RUNS_ROOT, runner.PREFLIGHT_ROOT, runner.LOG_DIR):
        d.mkdir(exist_ok=True)
    if args.status:
        runner.print_status()
        return
    runner.ordered_plan = formal_plan
    if args.preflight:
        runner.run_preflight()
    elif args.adoption:
        run_adoption_preflight(args.cap_cny)
    elif args.run_formal:
        run_formal(args.cap_cny, args.max_runs)
    else:
        parser.error("choose --preflight, --adoption, --run-formal or --status")


if __name__ == "__main__":
    main()
