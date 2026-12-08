"""Run existing BM01 Windows SDK probes against explicitly selected packages.

The historical scripts and receipts are read in place. The caller must supply a
new output directory; no historical run directory is cleaned or overwritten.
All host probes intercept model-provider calls before they can be dispatched.
"""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
import traceback


def record_candidate_digests(cache_dir, steps):
    """Inspect saved outputs only after all timed runs have ended."""
    ignored = {"path", "source_path", "runtime_key", "data_version", "session_scope",
               "computation", "stage_counts", "computation_cache_hit", "demand_cache_hit"}

    def canonical(value):
        if isinstance(value, list):
            return [canonical(item) for item in value]
        if isinstance(value, dict):
            return {key: canonical(item) for key, item in value.items() if key not in ignored}
        return value

    files = {path.stem: path for path in cache_dir.rglob("vo-*.json")}
    for step in steps:
        ref = step.get("result_ref")
        if ref not in files:
            if isinstance(ref, str) and ref.startswith("vo-"):
                step["persisted_result_status"] = "not_found"
            continue
        raw = files[ref].read_bytes()
        if "vo-" + hashlib.sha256(raw).hexdigest() != ref:
            raise ValueError("Persisted result reference does not match its bytes")
        step["persisted_result_status"] = "digest_verified"
        data = json.loads(raw).get("data", {})
        candidates = data.get("candidates") if isinstance(data, dict) else None
        if not isinstance(candidates, list):
            continue
        encoded = json.dumps(canonical(candidates), sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")
        step["persisted_candidates"] = {
            "count": len(candidates), "normalized_sha256": hashlib.sha256(encoded).hexdigest(),
            "first_pts": [[(row.get("observation_a") or {}).get("pts", row.get("pts")),
                           (row.get("observation_c") or {}).get("pts")] if isinstance(row, dict)
                          else [None, None] for row in candidates[:12]],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scripts-dir", type=Path, required=True)
    parser.add_argument("--entry", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("acceptance", "replay"), required=True)
    parser.add_argument("--baseline-entry", type=Path)
    parser.add_argument("--baseline-python", type=Path)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--cases", nargs="+")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit("Output directory must not already exist")
    out.mkdir(parents=True)
    sys.path.insert(0, str(args.scripts_dir.resolve()))

    result = {"paid_model_calls": 0, "mode": args.mode, "cases": {}}
    if args.mode == "acceptance":
        module = importlib.import_module("run_so02_stage1_accept")
        module.SO02_ENTRY = args.entry.resolve()
        module.SO02_PYTHON = str(args.python.resolve())
        module.PROBE_SCRIPT = Path(__file__).with_name("windows_sdk_probe.mjs")
        module.OUT_ROOT = out / "runs"
        media = module.ensure_test_media()
        cases = ["C_so02_full_accept", "C_vfr_and_static_accept", "B_dynamic",
                 "C_static", "C_dynamic_fallback", "P2_pure_visual_isolation"]
        if args.fixtures:
            fixture = args.fixtures.resolve()
            media.update(ISI_VFR=str(fixture / "vfr.mp4"), ISI_STATIC=str(fixture / "static.mp4"),
                         ISI_SOURCES=str(fixture / "sources.json"))
            cases.extend(["C_isi_contract", "C_isi_fallback", "C_isi_write_failure"])
        if args.cases:
            cases = args.cases
        original_write_profile = module.write_profile

        def write_profile(mode, output, probe_config):
            paths = original_write_profile(mode, output, probe_config)
            if mode in ("C_isi_contract", "C_isi_fallback"):
                profile = paths[0]
                lines = []
                for line in profile.read_text(encoding="utf-8").splitlines():
                    if line.startswith("- {"):
                        row = json.loads(line[2:])
                        for item in row.get("insert", []):
                            if item.get("id", "").startswith("so02-visureach-"):
                                if mode == "C_isi_contract":
                                    item["config"].update(disabledDimensions=["D5"],
                                        enabledRelations=["R0", "R3", "R4", "E", "spatial"])
                                else:
                                    item["config"]["supportsDynamicRegistration"] = False
                        line = "- " + json.dumps(row)
                    lines.append(line)
                profile.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return paths

        module.write_profile = write_profile
        for case in cases:
            print("Running", case, flush=True)
            try:
                row = module.run_case(case, media)
                result["cases"][case] = {"status": "passed", "result": row}
            except Exception:
                result["cases"][case] = {"status": "failed", "error": traceback.format_exc()}
            (out / "summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            print(case, result["cases"][case]["status"], flush=True)
    else:
        if not args.baseline_entry or not args.baseline_python:
            raise SystemExit("Replay requires baseline entry and Python")
        module = importlib.import_module("run_so02_trace_replay")
        module.OUT_ROOT = out / "runs"
        module.PROBE_SCRIPT = Path(__file__).with_name("windows_replay_probe.mjs")
        for task, receipts, disclosure in module.TRACES:
            result["cases"][task] = {}
            try:
                steps = module.extract_trace_steps(receipts)
                for label, arm, entry, python in (("CP03", "CP03", args.baseline_entry, args.baseline_python),
                                                  ("candidate", "ISI2", args.entry, args.python)):
                    print("Replaying", task, label, len(steps), "calls", flush=True)
                    row = module.run_one_replay(task, arm, entry.resolve(), str(python.resolve()), steps, disclosure)
                    if row.get("provider_start_intercepted", 0) < 1:
                        raise RuntimeError("The no-paid-model provider guard did not fire")
                    ledger_dir = module.OUT_ROOT / f"{task}__{arm}" / "cache" / "sessions"
                    originals = []
                    for ledger in sorted(ledger_dir.glob("*.jsonl")):
                        for line in ledger.read_text(encoding="utf-8").splitlines():
                            if not line.strip():
                                continue
                            event = json.loads(line)
                            for frame in event.get("frames", []):
                                if "png_sha256" in frame:
                                    originals.append({key: frame.get(key) for key in
                                        ("pts", "source_frame", "png_sha256", "attachment_sha256")})
                    row["original_frame_receipts"] = originals
                    result["cases"][task][label] = {"status": "passed", "result": row}
            except Exception:
                result["cases"][task]["error"] = traceback.format_exc()
            (out / "summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        for task, case in result["cases"].items():
            for label, arm in (("CP03", "CP03"), ("candidate", "ISI2")):
                if label in case:
                    record_candidate_digests(module.OUT_ROOT / f"{task}__{arm}" / "cache",
                                             case[label]["result"]["steps"])
        (out / "summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if any(case.get("status") == "failed" or "error" in case for case in result["cases"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
