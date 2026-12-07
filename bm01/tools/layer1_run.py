"""Run Layer 1 deterministic checks across A, B, C, P1, and P2 (0 paid model calls)."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm01_runner as runner  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LAYER1_DIR = Path("<LOCAL_VBM01_RUNTIME>/layer1")
PROBE_SCRIPT = Path(__file__).resolve().parent / "layer1_dsh_probe.mjs"


def dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def main() -> None:
    LAYER1_DIR.mkdir(parents=True, exist_ok=True)

    media_map = {
        k: v["file"]
        for k, v in runner.MANIFEST["sources"].items()
        if k in ("M02_micro_transient", "M06_same_endpoints_a", "M08_long_monitor")
    }

    conditions = sys.argv[1:] if len(sys.argv) > 1 else ["C", "A", "B", "P1", "P2"]
    summary_path = LAYER1_DIR / "layer1_summary.json"
    all_results: dict[str, dict] = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    for cond in conditions:
        out_dir = LAYER1_DIR / cond
        if out_dir.exists():
            shutil.rmtree(out_dir)
        probe_out = out_dir / "probe_result.json"
        probe_cfg = {
            "condition": cond,
            "out": str(probe_out),
            "work": str(out_dir / "work"),
            "home": str(out_dir / "data"),
            "checkAccount": cond == "C",
            "media": media_map,
        }
        print(f"Running Layer 1 deterministic probe for condition {cond}...", flush=True)
        session_res = runner.run_session(
            run_dir=out_dir,
            condition=cond,
            task_id="LAYER1_DETERMINISTIC",
            prompt="Layer 1 deterministic tool-contract verification under fail-closed transport guard.",
            budget_cap_cny=runner.Decimal("0"),
            offline_probe=PROBE_SCRIPT,
            probe_config=probe_cfg,
        )
        assert probe_out.exists(), f"Missing probe output for {cond}"
        probe_data = json.loads(probe_out.read_text(encoding="utf-8"))
        assert probe_data["paid_model_requests"] == 0, f"Paid request leaked in {cond}!"
        assert probe_data["provider_start_intercepted"] >= 1, f"Guard did not fire in {cond}!"
        assert session_res["usage"] == {}, f"Unexpected usage in {cond}: {session_res['usage']}"
        probe_data["disk_usage_bytes"] = {
            "cache": dir_size_bytes(out_dir / "cache"),
            "data": dir_size_bytes(out_dir / "data"),
            "watch_data": dir_size_bytes(out_dir / "watch-data"),
        }
        probe_data["session_wall_seconds"] = session_res["wall_seconds"]
        probe_data["journal_lines"] = session_res["journal_lines"]
        all_results[cond] = probe_data
        print(
            f"  -> {cond}: finish={probe_data.get('finish')} tools={probe_data.get('tool_count')} "
            f"images={len(probe_data.get('attachments_verified', []))} wall={session_res['wall_seconds']}s",
            flush=True,
        )

    summary_path = LAYER1_DIR / "layer1_summary.json"
    summary_path.write_text(json.dumps(all_results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "layer1_summary.json").write_text(json.dumps(all_results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved Layer 1 results to {summary_path} and {ROOT / 'layer1_summary.json'}")


if __name__ == "__main__":
    main()
