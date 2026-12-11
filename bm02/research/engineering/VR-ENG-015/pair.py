"""Run two genuine MCP sessions in one cgroup and record contemporaneous process-tree RSS."""
from argparse import ArgumentParser
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns, sleep

HERE = Path(__file__).resolve().parent
BUDGET = 1_334_217_984
CGROUP = Path("/sys/fs/cgroup")


def live_tree_rss(roots):
    """One procfs traversal for both trees with a common sample timestamp."""
    by_parent = {}
    rss = {}
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            try:
                fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
                pid = int(entry.name)
                by_parent.setdefault(int(fields[1]), []).append(pid)
                rss[pid] = max(0, int(fields[21])) * os.sysconf("SC_PAGE_SIZE")
            except (OSError, IndexError, ValueError):
                continue

    def tree(pid):
        return rss.get(pid, 0) + sum(tree(child) for child in by_parent.get(pid, ()))

    return {session: tree(pid) for session, pid in roots.items()}


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("work", "evidenweft", "media", "out"):
        parser.add_argument("--" + name, required=True, type=lambda value: Path(value).resolve())
    parser.add_argument("--launch-first", choices=("A", "B"), default="A")
    parser.add_argument("--first", choices=("A", "B"))
    parser.add_argument("--inject", choices=("one",))
    parser.add_argument("--coordinate", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(args.evidenweft))
    from evidenweft_runtime.window_budget import cgroup_memory_headroom
    headroom = cgroup_memory_headroom()
    if headroom is None or headroom < 2 * BUDGET + (1 << 30):
        raise RuntimeError("Actual headroom is below this experiment's safe entry floor")

    args.out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix="vr015-pair-") as temp:
        control = Path(temp)
        env = os.environ | {"VR015_CONTROL": str(control)}
        if args.first:
            env["VR015_FIRST"] = args.first
        if args.inject == "one":
            env["VR015_INJECT"] = str(BUDGET + (96 << 20))
        shared = control / "coordination"
        if args.coordinate:
            shared.mkdir(mode=0o700)
            env["EVIDENWEFT_D5_ADMISSION_DIR"] = str(shared)
        order = [args.launch_first, {"A": "B", "B": "A"}[args.launch_first]]
        processes = {session: subprocess.Popen([
            sys.executable, "-B", str(HERE / "session.py"), "--work", str(args.work),
            "--evidenweft", str(args.evidenweft), "--media", str(args.media), "--workers", "2",
            "--out", str(args.out / f"{session}.json"),
        ], env=env | {"VR015_SESSION": session}) for session in order}
        roots = {}
        peaks = []
        try:
            while any(proc.poll() is None for proc in processes.values()):
                for session in processes.keys() - roots.keys():
                    pid_file = control / f"{session}.pid"
                    if pid_file.exists() and (pid := pid_file.read_text().strip()):
                        roots[session] = int(pid)
                if roots:
                    at = monotonic_ns()
                    measured = live_tree_rss(roots)
                    counters = int((CGROUP / "memory.current").read_text())
                    peaks.append({"at_ns": at, "tree_rss_bytes": measured,
                                  "combined_rss_bytes": sum(measured.values()), "cgroup_current_bytes": counters})
                sleep(0.05)
        finally:
            for proc in processes.values():
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=8)
        if any(proc.returncode for proc in processes.values()):
            raise RuntimeError(f"One of the MCP sessions failed in {args.out.name}")
        for log in control.glob("*.jsonl"):
            (args.out / log.name).write_bytes(log.read_bytes())
        (args.out / "rss.json.gz").write_bytes(gzip.compress(json.dumps(peaks, separators=(",", ":")).encode(), mtime=0))
        meta = {"low_injected": args.inject == "one", "first": args.first, "launch_first": args.launch_first,
                "coordinated": args.coordinate,
                "actual_entry_headroom_bytes": headroom, "roots": roots,
                "coordination_metadata": [{"type": "lease" if f.name.startswith("lease-") else "arbitration",
                                           "bytes": f.stat().st_size}
                                          for f in shared.rglob("*") if f.is_file()],
                "cgroup_limits": {name: (CGROUP / name).read_text().strip()
                                  for name in ("memory.max", "memory.high", "cpu.max")}}
        (args.out / "pair.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
