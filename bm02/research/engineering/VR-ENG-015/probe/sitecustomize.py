"""Instrument the actual bridge without replacing product computation."""
import json
import os
from pathlib import Path
import sys
from time import monotonic_ns, sleep


def configure(request):
    if json.loads(Path(request).read_bytes()).get("dimensions") != ["D5"]:
        return
    control = Path(os.environ["VR015_CONTROL"])
    session = os.environ["VR015_SESSION"]
    first = os.environ.get("VR015_FIRST")
    available = os.environ.get("VR015_INJECT")
    cgroup = Path("/sys/fs/cgroup")

    def record(kind, **values):
        row = {"kind": kind, "at_ns": monotonic_ns(), "pid": os.getpid(), **values}
        data = (json.dumps(row, separators=(",", ":")) + "\n").encode()
        fd = os.open(control / f"{session}-bridge.jsonl", os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
        try:
            os.write(fd, data)
        finally:
            os.close(fd)

    def bootstrap(frame, event, _value):
        code = frame.f_code
        if (event != "call" or code.co_name != "index_demand_source"
                or not code.co_filename.endswith("/evidenweft_runtime/indexing.py")):
            return None
        sys.settrace(None)
        env = frame.f_globals
        observation = env["cgroup_memory_headroom"]
        budget = env["d5_parallel_budget"]
        ordered = env["_ordered_window_results"]
        pool = env["ThreadPoolExecutor"]
        admission = env.get("d5_parallel_admission")
        demand = sys.modules["evidenweft_runtime.demand"]
        writes = demand.write_bytes_atomic
        record("bridge_enter", request_key=Path(request).parent.name)

        def headroom():
            actual = observation()
            value = int(available) if available is not None else actual
            identity = cgroup.stat()
            record("headroom", actual_bytes=actual, input_bytes=value, injected=available is not None,
                   cgroup_device=identity.st_dev, cgroup_inode=identity.st_ino,
                   cgroup_namespace=os.readlink("/proc/self/ns/cgroup"),
                   membership=Path("/proc/self/cgroup").read_text().strip())
            return value

        def estimated(*args):
            if first and session != first:
                deadline = monotonic_ns() + 20_000_000_000
                while not (control / f"{first}.decided").exists():
                    if monotonic_ns() >= deadline:
                        raise RuntimeError("Preferred test session did not enter admission")
                    sleep(0.002)
            required = budget(*args)
            record("budget", required_bytes=required)
            return required

        def create_pool(*args, **kwargs):
            record("pool_create", workers=kwargs.get("max_workers"))
            return pool(*args, **kwargs)

        def measured_ordered(plans, analyze, parallel):
            record("decision", parallel=parallel)
            (control / f"{session}.decided").touch()

            def prepared_plans():
                record("prepare_begin")
                yield from plans

            def measured_analyze(plan):
                record("work_start", window=plan.window)
                value = analyze(plan)
                record("work_ready", window=plan.window)
                return value

            yield from ordered(prepared_plans(), measured_analyze, parallel)

        def published(path, payload):
            writes(path, payload)
            name = Path(path).name
            if name.endswith(("-foreground.zlib", "-motion.zlib", "-D5.json")) or name == "complete.json":
                record("published", name=name)

        if admission is not None:
            from contextlib import contextmanager

            @contextmanager
            def measured_admission(*args):
                begin = monotonic_ns()
                with admission(*args) as granted:
                    record("coordination", granted=granted, elapsed_ns=monotonic_ns() - begin)
                    yield granted
                record("coordination_exit")

            env["d5_parallel_admission"] = measured_admission

        env.update(cgroup_memory_headroom=headroom, d5_parallel_budget=estimated,
                   _ordered_window_results=measured_ordered, ThreadPoolExecutor=create_pool)
        demand.write_bytes_atomic = published
        features = sys.modules.get("evidenweft_runtime.window_features")
        if features is not None:
            features.write_bytes_atomic = published
        return None

    sys.settrace(bootstrap)


if (os.environ.get("VR015_CONTROL") and sys.argv[0].endswith("ic01_bridge.py")
        and sys.argv[1:2] == ["demand_compute"]):
    configure(sys.argv[2])
