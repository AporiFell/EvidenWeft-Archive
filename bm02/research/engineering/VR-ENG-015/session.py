"""Drive the unchanged 014 evidence route with a common monotonic timeline."""
import json
import os
from contextlib import contextmanager
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from time import monotonic_ns, sleep

HERE = Path(__file__).resolve().parent
ROUTE = HERE.parent / "VR-ENG-014" / "mcp.py"
spec = spec_from_file_location("vr014_mcp", ROUTE)
route = module_from_spec(spec)
spec.loader.exec_module(route)

work = Path(sys.argv[sys.argv.index("--work") + 1]).resolve()
sys.path.insert(0, str(work / "inputs/bm01/research/isi-02/tools"))
import telemetry

control = Path(os.environ["VR015_CONTROL"])
session = os.environ["VR015_SESSION"]
other = {"A": "B", "B": "A"}.get(session)
product = telemetry.prior.product
run_call = telemetry.run_call


def event(kind, **data):
    with (control / f"{session}-host.jsonl").open("a") as stream:
        stream.write(json.dumps({"kind": kind, "at_ns": monotonic_ns(), **data}) + "\n")


@contextmanager
def traced_product(entry, python, root, media, config):
    os.environ["PYTHONPATH"] = str(HERE / "probe")
    os.environ["VR015_CACHE"] = str(root / "cache")
    with product(entry, python, root, media, config) as (mcp, names):
        (control / f"{session}.pid").write_text(str(mcp.proc.pid))
        event("product_init", pid=mcp.proc.pid,
              cache_id=sha256(os.fsencode(root / "cache")).hexdigest())
        yield mcp, names


def timed_call(mcp, name, args):
    query = name == "observation_query" and not args.get("lookup_only") and not args.get("order")
    ready = control / f"{session}.ready"
    if query and other and not ready.exists():
        ready.touch()
        deadline = monotonic_ns() + 20_000_000_000
        while not (control / f"{other}.ready").exists():
            if monotonic_ns() >= deadline:
                raise RuntimeError("The other MCP session did not reach its request barrier")
            sleep(0.002)
    event("call_start", tool=name, lookup=bool(args.get("lookup_only")), order=args.get("order"))
    result = run_call(mcp, name, args)
    event("call_end", tool=name, error=result[0])
    return result


telemetry.prior.product = traced_product
telemetry.run_call = timed_call
route.main()
