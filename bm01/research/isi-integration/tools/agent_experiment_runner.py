"""Validate the ISI candidate and, only after approval, run three BM01 tasks.

Verification is read-only and makes no model calls. A command-line flag is not
itself user approval. The historical coordinator has a post-step cost guard, not
a provider-enforced billing limit; an in-flight request can exceed the reserve.
"""
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import zipfile

TASKS = ["T02_corner_indicator", "T12_m01_open_observation", "T08_long_localization"]


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verify_tar(path, installed):
    count = 0
    with tarfile.open(path, "r:gz") as archive:
        for item in archive.getmembers():
            if not item.isfile():
                continue
            rel = Path(item.name.removeprefix("package/"))
            if not item.name.startswith("package/") or rel.is_absolute() or ".." in rel.parts:
                raise ValueError("Unexpected archive path")
            if (installed / rel).read_bytes() != archive.extractfile(item).read():
                raise ValueError(f"Installed VisuReach file differs: {rel}")
            count += 1
    return count


def verify_wheel(path, site):
    count = 0
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if name.endswith("/") or ".dist-info/" in name:
                continue
            rel = Path(name)
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError("Unexpected wheel path")
            if (site / rel).read_bytes() != archive.read(name):
                raise ValueError(f"Installed Python file differs: {rel}")
            count += 1
    return count


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scripts-dir", type=Path, required=True)
    p.add_argument("--entry", type=Path, required=True)
    p.add_argument("--python", type=Path, required=True)
    p.add_argument("--visureach-package", type=Path, required=True)
    p.add_argument("--evidenweft-wheel", type=Path, required=True)
    p.add_argument("--prediloom-wheel", type=Path, required=True)
    p.add_argument("--lock", type=Path, required=True)
    p.add_argument("--runs-dir", type=Path, required=True)
    p.add_argument("--summary", type=Path, required=True)
    p.add_argument("--run-approved", action="store_true")
    p.add_argument("--accept-inflight-overshoot-risk", action="store_true")
    p.add_argument("--cap-cny", type=float)
    args = p.parse_args()

    for name in ("PYTHONPATH", "EVIDENWEFT_PATH", "PREDILOOM_PATH", "EVIDENWEFT_VISUREACH_RUNTIME"):
        if os.environ.get(name):
            raise SystemExit(f"Clear {name}; the candidate must use its locked installed packages")
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    for key, path in (("visureach", args.visureach_package), ("evidenweft", args.evidenweft_wheel),
                      ("prediloom", args.prediloom_wheel)):
        if digest(path) != lock["artifacts"][key]["sha256"]:
            raise SystemExit(f"{key} package SHA-256 mismatch")

    probe = ("import json,sys,pathlib,importlib.metadata as m,numpy,cv2,PIL,evidenweft_runtime,prediloom;"
             "print(json.dumps({'python':sys.version.split()[0], 'numpy':numpy.__version__,"
             "'opencv':cv2.__version__,'pillow':PIL.__version__,"
             "'evidenweft':str(pathlib.Path(evidenweft_runtime.__file__).resolve()),"
             "'prediloom':str(pathlib.Path(prediloom.__file__).resolve()),"
             "'ew_version':m.version('evidenweft-runtime'),'pl_version':m.version('prediloom')}))")
    runtime = json.loads(subprocess.check_output([str(args.python), "-c", probe], text=True))
    expected = lock["runtime_versions"]
    for name in ("python", "numpy", "opencv", "pillow"):
        if runtime[name] != expected[name]:
            raise SystemExit(f"Runtime dependency mismatch: {name}")
    if runtime["ew_version"] != lock["artifacts"]["evidenweft"]["version"] or runtime["pl_version"] != lock["artifacts"]["prediloom"]["version"]:
        raise SystemExit("Python package version mismatch")
    node_version = subprocess.check_output(["node", "--version"], text=True).strip()
    ffmpeg_version = subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0]
    ffprobe_version = subprocess.check_output(["ffprobe", "-version"], text=True).splitlines()[0]
    if (node_version != expected["node"] or ffmpeg_version != expected["ffmpeg"]
            or ffprobe_version != expected["ffprobe"]):
        raise SystemExit("Node or media decoder version mismatch")
    site = Path(runtime["evidenweft"]).parent.parent
    if Path(runtime["prediloom"]).parent.parent != site:
        raise SystemExit("Python dependencies resolve to different installations")
    installed = args.entry.resolve().parent
    checked = {"visureach": verify_tar(args.visureach_package, installed),
               "evidenweft": verify_wheel(args.evidenweft_wheel, site),
               "prediloom": verify_wheel(args.prediloom_wheel, site)}

    manifest = json.loads((args.scripts_dir.resolve().parent / "TASK_MANIFEST.json").read_text(encoding="utf-8"))
    tasks = {task["task_id"]: task for task in manifest["tasks"]}
    source_hashes = {}
    for task_id in TASKS:
        source_id = tasks[task_id]["source"]
        source = manifest["sources"][source_id]
        actual = digest(Path(source["file"]))
        if actual != source["sha256"]:
            raise SystemExit(f"Source SHA-256 mismatch: {source_id}")
        source_hashes[source_id] = actual

    sys.path.insert(0, str(args.scripts_dir.resolve()))
    r1 = importlib.import_module("bm01_runner")
    for name in ("node", "cli", "ffmpeg", "ffprobe"):
        executable = Path(r1.RUNTIME_LOCK["runtime"][name]["path"])
        if digest(executable) != lock["host_binaries"][name]["sha256"]:
            raise SystemExit(f"SDK host binary mismatch: {name}")
    for name in ("ffmpeg", "ffprobe"):
        selected = shutil.which(name)
        if selected is None or digest(Path(selected)) != lock["host_binaries"][name]["sha256"]:
            raise SystemExit(f"PATH decoder differs from the locked binary: {name}")
    sdk_packages = Path(r1.RUNTIME_LOCK["runtime"]["cli"]["path"]).parents[2]
    for name, package in lock["host_packages"].items():
        if digest(sdk_packages / name / "package.json") != package["manifest_sha256"]:
            raise SystemExit(f"SDK package manifest mismatch: {name}")
    if r1.ROUTE != lock["agent_route"]:
        raise SystemExit("Historical model route or generation configuration drifted")

    # Historical dispatches with unknown provider billing are never treated as free.
    unresolved = []
    for dispatch in args.runs_dir.glob("*/dispatch.json"):
        result_path = dispatch.with_name("result.json")
        if not result_path.exists() or json.loads(result_path.read_text(encoding="utf-8")).get("in_flight_llm_on_close"):
            unresolved.append(dispatch.parent.name)
    if unresolved:
        raise SystemExit("Unreconciled or in-flight dispatches require billing reconciliation: " + ", ".join(unresolved))
    print(json.dumps({"verified_package_files": checked, "runtime": runtime, "source_sha256": source_hashes,
                      "tasks": TASKS, "paid_model_calls": 0,
                      "budget_guard": "post-step proxy, not a provider-enforced hard limit"}, indent=2))
    if not args.run_approved:
        return
    if lock.get("status") != "ready_for_approval":
        raise SystemExit("Candidate validation is not marked ready for approval")
    if not args.accept_inflight_overshoot_risk:
        raise SystemExit("Refusing paid runs without explicit approval of the in-flight billing risk")
    if args.cap_cny is None or not 0.5 < args.cap_cny <= 2.0:
        raise SystemExit("This plan requires an explicitly approved cap above CNY 0.50 and at most CNY 2.00")

    r2 = importlib.import_module("bm01_round2_runner")
    so01 = importlib.import_module("bm01_so01_runner")
    so01.SO01_ENTRY = args.entry.resolve()
    r2.CR08_PYTHON = str(args.python.resolve())
    r2.LOCK = lock
    r2.build_round2_profile = so01._patched_build_profile

    def save_separate_index(completed, *, runs_dir, summary_path, marker):
        r1.write_atomic(summary_path, {"runs": completed, "runs_dir": str(runs_dir), "marker": marker})

    r2.persist_round2_index = save_separate_index
    effective_cap = args.cap_cny - 0.15
    r2.run_paid(TASKS, ["C"], effective_cap, min(0.90, effective_cap),
                min_slot_start_cny=0.25, soft_step_reserve_cny=0.15,
                runs_dir=args.runs_dir, summary_path=args.summary,
                index_marker="ISI integrated candidate")


if __name__ == "__main__":
    main()
