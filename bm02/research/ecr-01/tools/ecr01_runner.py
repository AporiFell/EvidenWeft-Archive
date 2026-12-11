"""ECR-01 batch runner.

Reuses the BM02-01 runner unchanged for transport, receipts, route verification,
watchdog, timing and index. Only four things differ, all deliberate:

1. **Two conditions, one product.** A and B both mount the identical VisuReach
   CP04 row. The only experimental variable is the observation prompt: B appends
   the frozen structured-evidence-state instruction. `build_profile` is wrapped so
   that "A" and "B" both resolve to the "C" row, which makes the tool surface
   byte-identical between conditions by construction rather than by assertion.

2. **Condition-aware prompt.** The shared runner's `run_batch` builds one prompt
   for all conditions. `run_batch` is therefore reimplemented here so B receives
   the addendum and A does not, and so the prompt hash of each run records exactly
   what was sent.

3. **Public state trace.** Every assistant message is already captured by
   `parse_events` into `public_intermediate` with its event index. The receipt
   journal supplies the elapsed time of the same event, so each public state
   emission can be placed on the run's own clock without reading anything hidden.

4. **Frozen six-run order** R1 A->B, R2 B->A, R3 A->B, asserted before dispatch.

Frozen identity:
  media   M09_real_bottle_flip, sha256 9468eef...72789, 6.91 s
  task    T09_real_bottle_flip (verbatim from TASK_MANIFEST)
  route   deepseek-account / deepseek-flash / max / 32768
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
runner.TASK_MANIFEST_EXTRACT = HERE / "ecr01_tasks.json"
runner.TASK_ROUND_SHIFT = {"T09_real_bottle_flip": 0}

runner.PRODUCTS = ["A", "B"]

profile_mod.PRODUCTS["A"] = {
    "label": "VisuReach CP04 (condition A: frozen baseline)",
    "version": "0.7.0-rc.3 / EvidenWeft 0.7.0rc3 / PrediLoom 0.4.0rc1",
}
profile_mod.PRODUCTS["B"] = {
    "label": "VisuReach CP04 (condition B: + structured evidence state)",
    "version": "0.7.0-rc.3 / EvidenWeft 0.7.0rc3 / PrediLoom 0.4.0rc1",
}

_original_build_profile = profile_mod.build_profile


def build_profile(condition, run_dir, probe_script=None, probe_config=None):
    """Map A and B onto the single frozen VisuReach row."""
    mapped = "C" if condition in ("A", "B") else condition
    return _original_build_profile(mapped, run_dir, probe_script, probe_config)


profile_mod.build_profile = build_profile
runner.profile_mod.build_profile = build_profile

runner.PREFLIGHT_PROBE = HERE / "ecr01_preflight_probe.mjs"

CONDITION_B_ADDENDUM = (HERE / "ecr01_condition_b.md").read_text(encoding="utf-8")

# Frozen execution order. Written out explicitly rather than derived, so a later
# edit to ROUND_ORDER cannot silently reorder the study.
FROZEN_ORDER = {1: ["A", "B"], 2: ["B", "A"], 3: ["A", "B"]}


def ecr_plan() -> list[dict]:
    plan = []
    for round_no in (1, 2, 3):
        for condition in FROZEN_ORDER[round_no]:
            plan.append({
                "run_id": f"T09_real_bottle_flip__{condition}__R{round_no}",
                "task_id": "T09_real_bottle_flip",
                "condition": condition,
                "round": round_no,
            })
    return plan


def prompt_for(task: dict, common: str, condition: str) -> str:
    """Baseline prompt for A; baseline plus the frozen addendum for B."""
    base = runner.build_prompt(task, common)
    if condition == "A":
        return base
    return base + "\n\n" + CONDITION_B_ADDENDUM


def run_batch(max_runs: int | None, total_cap_cny: float) -> None:
    """Same flow as the shared runner, but condition-aware prompting."""
    tasks, common = runner.load_tasks()
    index = runner.load_index()
    runner.save_index(index)

    done = {e["run_id"] for e in index["plan"] if e["status"] == "completed"}
    spent = sum(float(e.get("peak_proxy_cny") or 0.0)
                for e in index["plan"] if e["status"] == "completed")

    executed = 0
    for item in ecr_plan():
        if max_runs is not None and executed >= max_runs:
            print("[STOP] reached --max-runs", flush=True)
            return
        run_id = item["run_id"]
        if run_id in done:
            continue
        run_dir = runner.RUNS_ROOT / run_id
        if (run_dir / "dispatch.json").exists() and not (run_dir / "result.json").exists():
            runner.update_index_entry(run_id, status="interrupted",
                                      failure_reason="dispatch without result")
            print(f"[SKIP] {run_id}: interrupted dispatch", flush=True)
            continue
        if spent >= total_cap_cny:
            print(f"[STOP] batch cap reached: CNY {spent:.4f}", flush=True)
            return

        remaining = Decimal(str(total_cap_cny - spent))
        slot_cap = min(Decimal("1.20"), remaining)
        if slot_cap <= Decimal("0.05"):
            print(f"[STOP] remaining CNY {remaining:.4f} too small", flush=True)
            return

        prompt = prompt_for(tasks[item["task_id"]], common, item["condition"])
        runner.update_index_entry(run_id, status="running", started_at=runner.now_iso())
        print(f"[RUN] {run_id}  (slot_cap=CNY {slot_cap:.2f}, spent=CNY {spent:.4f}, "
              f"prompt_bytes={len(prompt.encode())})", flush=True)
        try:
            result = runner.run_one(
                item["task_id"], item["condition"], item["round"], prompt, slot_cap
            )
            spent += result["peak_proxy_cny"]
            executed += 1
            print(f"  -> state={result['state']} stop={result['stop']} "
                  f"calls={result['tool_calls']} imgs={result['image_attachment_count']} "
                  f"wall={result['wall_seconds']}s cny={result['peak_proxy_cny']:.4f} "
                  f"total=CNY {spent:.4f}", flush=True)
        except Exception as error:  # noqa: BLE001 - runner fault is recorded, not raised
            runner.update_index_entry(
                run_id, status="failed",
                failure_reason=f"runner_exception: {type(error).__name__}: {error}",
                finished_at=runner.now_iso(),
            )
            print(f"  !! runner fault on {run_id}: {error}", flush=True)
            executed += 1


if __name__ == "__main__":
    runner.ordered_plan = ecr_plan
    runner.run_batch = run_batch
    runner.main()
