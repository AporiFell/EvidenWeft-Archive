#!/usr/bin/env python3
"""Check pinned Git identities, archive payloads, and the research runtime."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from importlib.util import find_spec
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

from replay import dump, load, sha

HANDOFF = "7d84674f9ed20eff45256ef027ad185e8dfa897d"
BASELINE = {
    "dsh-visureach": "cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a",
    "EvidenWeft": "dc61f595626f8285dc757536d4e5f46039d4b161",
    "PrediLoom": "9e212088c930bce2e02d24ef74dbc337ab0a0726",
    "EvidenWeft-Archive": "0041538661696e47d71f656ac6b0028eb3f8d61c",
}
TAG = "checkpoint-03-spatial-demand-candidate"


def output(*argv, cwd=None):
    return subprocess.check_output(argv, cwd=cwd, text=True, encoding="utf-8").strip()


def tree_signature(root):
    signature = sha256()
    for path in sorted(root.rglob("*.py")):
        signature.update(path.relative_to(root).as_posix().encode())
        signature.update(b"\0")
        signature.update(sha256(path.read_bytes()).digest())
    return signature.hexdigest()


def verify(workspace, entry):
    handoff = workspace / "handoff"
    assert output("git", "rev-parse", "HEAD", cwd=handoff) == HANDOFF
    path = handoff / "docs/research-handoff/RESEARCH_MANIFEST.json"
    manifest = load(path)
    for repo, commit in BASELINE.items():
        info = manifest["repositories"][repo]
        raw = workspace / repo
        if repo != "EvidenWeft-Archive":
            assert info["frozen_code_commit"] == commit
            assert output("git", "rev-parse", f"refs/tags/{TAG}^{{commit}}", cwd=raw) == commit
            assert output("git", "rev-parse", "HEAD", cwd=raw) == commit
        else:
            assert info["archive_commit"] == commit
            assert output("git", "merge-base", commit, "HEAD", cwd=raw) == commit
    bm01 = workspace / "EvidenWeft-Archive" / "bm01"
    archive = load(bm01 / "MANIFEST.json")
    files = archive["files"]
    for item in files:
        payload = (bm01 / item["path"]).read_bytes()
        assert len(payload) == item["bytes"] and sha(payload) == item["sha256"], item["path"]
    assert len(files) == archive["file_count"]
    assert sum(item["bytes"] for item in files) == archive["total_bytes"]
    for media in manifest["synthetic_media_sha256"].values():
        assert sha((bm01.parent / media["path"]).read_bytes()) == media["sha256"]
    lock_path = bm01 / "locks/SO02_RELEASE_CANDIDATE_LOCK.json"
    lock = load(lock_path)["so02_release_candidate"]
    for repo, lock_key in {"dsh-visureach": "visureach", "EvidenWeft": "evidenweft", "PrediLoom": "prediloom"}.items():
        assert lock[lock_key]["commit"] == BASELINE[repo]
    counts = {}
    for receipts in sorted((bm01 / "observations").glob("*_receipts_sanitized.json")):
        runs = load(receipts)["runs"]
        counts[receipts.name] = dict(Counter(run["condition"] for run in runs))
    index = load(bm01 / "observations/all_56_runs_index.json")
    assert sum(map(sum, (batch.values() for batch in counts.values()))) == len(index["runs"]) == index["total_runs"] == 56
    pins = output("git", "ls-tree", "-r", "--name-only", BASELINE["EvidenWeft-Archive"], "bm01", cwd=bm01.parent)
    unlisted = set(pins.splitlines()) - {f"bm01/{row['path']}" for row in files}
    with TemporaryDirectory(prefix="isi01-runtime-") as directory:
        request = Path(directory) / "request.json"
        dump(request, {"decoder": "PATH"})
        runtime = json.loads(output(sys.executable, str(entry.parent / "python/ic01_bridge.py"),
                                    "runtime_identity", str(request)))
    runtime.pop("runtime_file")
    runtime.pop("python")
    verified_imports = {}
    for repo, name in [("EvidenWeft", "evidenweft_runtime"), ("EvidenWeft", "p1"), ("PrediLoom", "prediloom")]:
        src = tree_signature(workspace / repo / name)
        assert src == tree_signature(Path(find_spec(name).origin).parent), name
        verified_imports[name] = src
    assert runtime["package_hash"] == verified_imports["evidenweft_runtime"]
    plugin = workspace / "dsh-visureach/video_observer_offline060"
    for folder in ("python", "vendor/P2_24"):
        assert tree_signature(plugin / folder) == tree_signature(entry.parent / folder), folder
    return {"handoff_commit": HANDOFF, "frozen_commits": BASELINE,
            "handoff_manifest_sha256": sha(path.read_bytes()), "archive_manifest_sha256": sha((bm01 / "MANIFEST.json").read_bytes()),
            "release_candidate_lock_sha256": sha(lock_path.read_bytes()),
            "listed_archive_files_verified": len(files), "pinned_git_files_outside_manifest": sorted(unlisted),
            "archive_payload_bytes": archive["total_bytes"],
            "synthetic_media": manifest["synthetic_media_sha256"], "archived_run_counts": counts,
            "runtime": runtime, "installed_python_package_tree_sha256": verified_imports,
            "environment": {"system": platform.system(), "architecture": platform.machine(), "python": platform.python_version(),
                            "node": output("node", "--version"), "ffmpeg": output("ffmpeg", "-version").splitlines()[0],
                            "ffprobe": output("ffprobe", "-version").splitlines()[0],
                            "packages": {n: version(n) for n in ["numpy", "pillow", "opencv-python-headless",
                                                                 "evidenweft-runtime", "prediloom"]}}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--entry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    dump(args.out, verify(args.workspace.resolve(), args.entry.resolve()))


if __name__ == "__main__":
    main()
