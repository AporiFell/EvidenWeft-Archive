"""Failure, cancellation and invalid-metadata checks for the Linux lease protocol."""
from contextlib import contextmanager
from fcntl import flock, LOCK_EX, LOCK_NB
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

VARIABLE = "EVIDENWEFT_D5_ADMISSION_DIR"
EVIDENWEFT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(EVIDENWEFT))
from evidenweft_runtime.window_admission import d5_parallel_admission


def allow(required=400, available=500):
    with d5_parallel_admission(required, lambda: available) as value:
        return value


def child():
    with d5_parallel_admission(400, lambda: 500) as held:
        print(json.dumps(held), flush=True)
        sys.stdin.read()


@contextmanager
def external_lease():
    with subprocess.Popen([sys.executable, "-B", __file__, str(EVIDENWEFT), "child"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        try:
            assert json.loads(proc.stdout.readline()) is True
            yield proc
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)


def checks():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        os.environ.pop(VARIABLE, None)
        assert not allow()
        os.environ[VARIABLE] = str(root / "missing")
        assert not allow()
        os.environ[VARIABLE] = str(root)
        root.chmod(0o755)
        assert not allow()
        root.chmod(0o700)
        assert not allow(available=None) and not allow(available=399)
        with external_lease() as other:
            assert not allow()
            assert allow(available=800)
            with TemporaryDirectory() as different_root:
                os.environ[VARIABLE] = different_root
                assert allow()
            os.environ[VARIABLE] = str(root)
            other.kill()
            assert other.wait(timeout=5) < 0
        assert allow()
        try:
            with d5_parallel_admission(400, lambda: 500) as held:
                assert held
                raise RuntimeError("Expected lease owner error")
        except RuntimeError as error:
            assert str(error) == "Expected lease owner error"
        assert allow()
        domain, = root.iterdir()
        bad = domain / "lease-invalid"
        bad.touch(mode=0o600)
        with bad.open("w") as handle:
            handle.write("untrusted record")
            handle.flush()
            flock(handle, LOCK_EX | LOCK_NB)
            assert not allow(available=10000)
        assert allow()
        with (domain / "admission.lock").open() as competing_admission:
            flock(competing_admission, LOCK_EX | LOCK_NB)
            assert not allow(available=10000)
        assert allow()
    print(json.dumps({
        "missing_or_insecure_directory_serial": True,
        "unknown_or_insufficient_headroom_serial": True,
        "cross_process_active_lease_counted": True,
        "two_budgets_at_boundary_admitted": True,
        "different_coordination_directories_are_independent": True,
        "SIGKILL_owner_released": True,
        "exception_propagated_and_released": True,
        "invalid_active_payload_serial_and_stale_reaped": True,
        "busy_metadata_lock_serial_without_wait": True,
        "scope": "Offline helper process, actual Linux private filesystem and flock, injected headroom",
    }, indent=2))


if __name__ == "__main__":
    child() if len(sys.argv) > 2 else checks()
