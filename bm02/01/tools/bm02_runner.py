"""BM02-01 experiment runner: 3 tasks x 3 products x 3 rounds.

Design constraints taken from the frozen protocol:

* One process per run. One product per process. One Agent per process. A run
  inherits no cache, no session log and no attachment store from any other run.
* The observer Agent receives the frozen task text verbatim plus the frozen
  common answer instruction. It is never told which tools to use, which route
  to take, how many images to look at, or what the answer is.
* `frameLimit` is 0 and no image cap exists anywhere in this runner. Nothing
  terminates an observation because of how many frames it delivered.
* Only one run executes at a time (serial), so CPU/memory/disk contention
  cannot pollute the speed dimension.
* Paid model calls require `--run-approved`; without it the tool only performs
  the zero-paid preflight.
* Every run is persisted the moment it ends: receipts, result, telemetry,
  run index entry. A crash therefore leaves resumable state, and the index is
  the single source of truth for "already done, never re-run".

Usage
-----
    python bm02_runner.py --preflight
    python bm02_runner.py --run-approved --max-runs 3
    python bm02_runner.py --status
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import uuid
from collections import Counter
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_profile as profile_mod  # noqa: E402
from bm02_receipts import ReceiptJournal, read_committed  # noqa: E402

# --------------------------------------------------------------------------
# Frozen paths and route
# --------------------------------------------------------------------------
BM02_ROOT = Path("<LOCAL_WORKSPACE>")
RUNS_ROOT = BM02_ROOT / "runs"
PREFLIGHT_ROOT = BM02_ROOT / "preflight"
RUN_INDEX = BM02_ROOT / "RUN_INDEX.json"
LOG_DIR = BM02_ROOT / "logs"

RUNTIME = {
    "node": Path(
        "<LOCAL_USER_HOME>"
    ),
    "cli": Path("<LOCAL_DSH_RUNTIME>"),
    "python": Path(
        "<LOCAL_USER_HOME>"
    ),
    "ffmpeg": Path(
        "<LOCAL_USER_HOME>"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.2-full_build/bin/ffmpeg.exe"
    ),
    "ffprobe": Path(
        "<LOCAL_USER_HOME>"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.2-full_build/bin/ffprobe.exe"
    ),
}

# Identical for every product, task and round. This is the observation model.
ROUTE = {
    "provider": "deepseek-account",
    "model": "deepseek-flash",
    "reasoningEffort": "max",
    "maxTokens": 32768,
}

# Frozen pricing (USD per 1M mutually-exclusive token class) and FX.
CNY_PER_USD = Decimal("7.50")
PRICE = {
    "inputTokens": Decimal("0.30"),
    "cacheReadTokens": Decimal("0.006"),
    "cacheWriteTokens": Decimal("0.30"),
    "outputTokens": Decimal("1.20"),
}

# Experiment safety timeout (same mechanism as BM01). Recorded, never blamed
# on the product when it fires.
RUN_WATCHDOG_SECONDS = 1200.0

# Observation material
MEDIA = Path(
    "<PUBLIC_ARCHIVE_REPO>"
)
MEDIA_SHA256 = "35bfdcd557c7e1ab34f88e0b5734ec89fb6bba3784b7748267cb7919b2ad2dd1"
MEDIA_DURATION_S = 24.0
MEDIA_FRAME_COUNT = 600

TASKS = ["T01_static_readout", "T02_corner_indicator", "T12_m01_open_observation"]
PRODUCTS = ["C", "P1", "P2"]
ROUNDS = [1, 2, 3]

# Round-robin product order per round (frozen before any result existed).
ROUND_ORDER = {
    1: ["C", "P1", "P2"],
    2: ["P1", "P2", "C"],
    3: ["P2", "C", "P1"],
}
# Each task starts its round rotation at a different product.
TASK_ROUND_SHIFT = {"T01_static_readout": 0, "T02_corner_indicator": 1, "T12_m01_open_observation": 2}

TASK_MANIFEST_EXTRACT = HERE / "bm02_tasks.json"

CST = timezone(timedelta(hours=8))


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def now_iso() -> str:
    return datetime.now(CST).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_atomic(path: Path, value: object) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_suffix(path.suffix + ".tmp")
    with staging.open("w", encoding="utf-8", newline="\n") as out:
        json.dump(value, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    staging.replace(path)


def read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def force_rmtree(path: Path) -> None:
    """Remove a directory tree, clearing Windows read-only/hidden attributes first."""
    import stat as stat_module

    path = Path(path)
    if not path.exists():
        return

    def _on_error(func, target, _exc):
        try:
            os.chmod(target, stat_module.S_IWRITE | stat_module.S_IREAD)
            func(target)
        except OSError:
            pass

    shutil.rmtree(path, onexc=_on_error)


def cost_usd(tokens: dict) -> Decimal:
    return sum(Decimal(int(tokens.get(key, 0))) * price for key, price in PRICE.items()) / Decimal(1_000_000)


def run_id_for(task_id: str, condition: str, round_no: int) -> str:
    return f"{task_id}__{condition}__R{round_no}"


def ordered_plan() -> list[dict]:
    """The frozen 27-run execution order."""
    plan = []
    for task_id in TASKS:
        shift = TASK_ROUND_SHIFT[task_id]
        for round_no in ROUNDS:
            order = ROUND_ORDER[round_no]
            rotated = order[shift:] + order[:shift]
            for condition in rotated:
                plan.append(
                    {
                        "run_id": run_id_for(task_id, condition, round_no),
                        "task_id": task_id,
                        "condition": condition,
                        "round": round_no,
                    }
                )
    return plan


# --------------------------------------------------------------------------
# Task text: frozen, verbatim from TASK_MANIFEST.public.json
# --------------------------------------------------------------------------
def load_tasks() -> tuple[dict, str]:
    payload = read_json(TASK_MANIFEST_EXTRACT)
    tasks = {task["task_id"]: task for task in payload["tasks"]}
    missing = [tid for tid in TASKS if tid not in tasks]
    assert not missing, f"frozen tasks missing from extract: {missing}"
    return tasks, payload["common_answer_instruction"]


def build_prompt(task: dict, common_instruction: str) -> str:
    """Task text + frozen common instruction + the video path.

    Nothing else. No tool hints, no sampling advice, no answer key, no
    reference to a previous round or another product.
    """
    return (
        f"观察目标视频文件：{MEDIA}\n\n"
        f"观察任务：\n{task['prompt']}\n\n"
        f"回答要求：\n{common_instruction}"
    )


# --------------------------------------------------------------------------
# Transport: one SDK process per run
# --------------------------------------------------------------------------
class RunTransport:
    """Line-delimited JSON-RPC client for the DSH SDK runtime."""

    def __init__(self, folder: Path, profile: Path, temp: Path):
        self.start = time.monotonic()
        self.session = str(uuid.uuid4())
        self.inbox: queue.Queue = queue.Queue()
        self.index = 0
        self.journal = ReceiptJournal(folder / "sdk-receipts.jsonl")
        self.console = (folder / "runtime.stderr.log").open("w", encoding="utf-8")

        env = {
            key: value
            for key, value in os.environ.items()
            if key
            not in (
                "EVIDENWEFT_PATH",
                "PREDILOOM_PATH",
                "PYTHONPATH",
                "EVIDENWEFT_VISUREACH_RUNTIME",
            )
        }
        env.update(
            {
                "TEMP": str(temp),
                "TMP": str(temp),
                "DSH_HOME": str(Path.home() / ".dsh"),
                "DSH_TOOLS_PATH": str(
                    Path("<LOCAL_DSH_RUNTIME>")
                ),
                "DSH_FFMPEG_PATH": str(RUNTIME["ffmpeg"]),
                "DSH_FFPROBE_PATH": str(RUNTIME["ffprobe"]),
                "PYTHONUTF8": "1",
                "PYTHONIOENCODING": "utf-8",
            }
        )

        self.proc = subprocess.Popen(
            [
                str(RUNTIME["node"]),
                str(RUNTIME["cli"]),
                "--profile",
                "sdk",
                "--patch",
                str(profile),
            ],
            cwd=str(folder),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.console,
            text=True,
            encoding="utf-8",
            errors="strict",
            creationflags=subprocess.CREATE_NO_WINDOW,
            env=env,
        )
        self.reader = threading.Thread(target=self.pump, daemon=True)
        self.reader.start()

    def pump(self) -> None:
        try:
            assert self.proc.stdout is not None
            for line in self.proc.stdout:
                if not line.startswith("{"):
                    continue
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get("params", {}).get("sessionId") == self.session:
                    self.journal.record(
                        msg, elapsed_seconds=round(time.monotonic() - self.start, 3)
                    )
                self.inbox.put(msg)
        except (ValueError, OSError, KeyError) as error:
            self.inbox.put(RuntimeError(f"SDK_RECEIPT_FAILED: {error}"))
        finally:
            self.inbox.put(RuntimeError(f"SDK stream ended ({self.proc.poll()})"))

    def send(self, method: str, params: dict | None = None) -> int:
        self.index += 1
        rpc: dict = {"jsonrpc": "2.0", "id": self.index, "method": method}
        if params is not None:
            rpc["params"] = params
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(rpc) + "\n")
        self.proc.stdin.flush()
        return self.index

    def receive(self, deadline: float) -> dict:
        try:
            msg = self.inbox.get(timeout=max(0.0, deadline - time.monotonic()))
        except queue.Empty:
            raise TimeoutError("DSH SDK response timed out") from None
        if isinstance(msg, Exception):
            raise msg
        return msg

    def result(self, index: int, seconds: float) -> dict:
        deadline = time.monotonic() + seconds
        while True:
            msg = self.receive(deadline)
            if msg.get("id") == index:
                if "error" in msg:
                    raise RuntimeError(str(msg["error"]))
                return msg["result"]

    def close(self, orderly: bool = True) -> None:
        if self.proc.poll() is None:
            try:
                if orderly:
                    self.result(self.send("shutdown"), 15)
                    self.proc.wait(15)
                else:
                    self.proc.kill()
            except (OSError, TimeoutError, RuntimeError, subprocess.TimeoutExpired):
                if self.proc.poll() is None:
                    self.proc.kill()
        try:
            self.proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.reader.join(20)
        self.journal.close()
        if self.proc.stdout:
            self.proc.stdout.close()
        if self.proc.stdin:
            self.proc.stdin.close()
        self.console.close()


# --------------------------------------------------------------------------
# Telemetry
# --------------------------------------------------------------------------
def parse_events(events: list[dict]) -> dict:
    """Extract route identity, usage, answer text and tool/image behaviour.

    Deliberately independent of the historical workshop helpers: BM02-01 must be
    reproducible from the archived tools alone.
    """
    usage: Counter = Counter()
    contexts: list[dict] = []
    configs: list[dict] = []
    calls: list[dict] = []
    tool_results: list[dict] = []
    images: list[dict] = []
    intermediate: list[dict] = []
    answer_text = ""
    turn_end = None
    open_calls: dict[str, dict] = {}
    first_image_elapsed: float | None = None

    for idx, event in enumerate(events):
        kind = event.get("type")
        data = event.get("data") or {}
        if kind == "request/header":
            header = data.get("header") or {}
            config = header.get("config") or data.get("config") or {}
            configs.append({key: config.get(key) for key in ROUTE})
        elif kind == "request/context":
            contexts.append(
                {
                    "provider": data.get("provider"),
                    "model": data.get("model"),
                    "contextWindow": data.get("contextWindow"),
                }
            )
        elif kind == "tool/call":
            call = {
                "event_index": idx,
                "callId": data.get("callId"),
                "name": data.get("name"),
                "arguments": data.get("arguments"),
            }
            calls.append(call)
            if data.get("callId"):
                open_calls[str(data["callId"])] = call
        elif kind == "tool/result":
            message = data.get("message") or {}
            call_id = str(data.get("callId") or message.get("toolCallId") or "")
            call = open_calls.pop(call_id, None)
            blocks = message.get("content") or []
            image_blocks = [b for b in blocks if b.get("type") == "image"]
            text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
            is_error = bool(data.get("error") or message.get("isError"))
            result = {
                "event_index": idx,
                "callId": call_id,
                "tool": (call or {}).get("name"),
                "arguments": (call or {}).get("arguments"),
                "is_error": is_error,
                "text_chars": len(text),
                "text": text,
                "images": len(image_blocks),
                "image_attachments": [
                    {
                        "attachmentId": b.get("attachment", {}).get("attachmentId"),
                        "width": b.get("attachment", {}).get("width"),
                        "height": b.get("attachment", {}).get("height"),
                        "bytes": b.get("attachment", {}).get("bytes"),
                    }
                    for b in image_blocks
                ],
            }
            tool_results.append(result)
            for block in image_blocks:
                attachment = block.get("attachment", {}) or {}
                images.append(
                    {
                        "event_index": idx,
                        "tool": result["tool"],
                        "attachmentId": attachment.get("attachmentId"),
                        "width": attachment.get("width"),
                        "height": attachment.get("height"),
                        "bytes": attachment.get("bytes"),
                    }
                )
            if image_blocks and first_image_elapsed is None:
                first_image_elapsed = float(data.get("_t") or 0) or None
        elif kind == "assistant/message":
            message = data.get("message") or {}
            message_usage = data.get("usage") or message.get("usage") or {}
            for key, value in message_usage.items():
                if isinstance(value, int) and not isinstance(value, bool):
                    usage[key] += value
            text_blocks = [
                b.get("text", "")
                for b in (message.get("content") or [])
                if b.get("type") == "text"
            ]
            text = "\n".join(t for t in text_blocks if t.strip())
            if text.strip():
                intermediate.append({"event_index": idx, "text": text})
                answer_text = text
        elif kind == "turn/end":
            turn_end = data.get("reason")
    total_tokens = sum(
        usage.get(key, 0)
        for key in ("inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens")
    )
    unique_attachments = {
        image["attachmentId"] for image in images if image.get("attachmentId")
    }
    provider_ok = bool(configs) and all(cfg == ROUTE for cfg in configs)

    return {
        "usage": {
            "inputTokens": usage.get("inputTokens", 0),
            "cacheReadTokens": usage.get("cacheReadTokens", 0),
            "cacheWriteTokens": usage.get("cacheWriteTokens", 0),
            "outputTokens": usage.get("outputTokens", 0),
            "totalTokens": total_tokens,
        },
        "observed_configs": configs,
        "provider_context": contexts,
        "route_verified": provider_ok,
        "calls": calls,
        "tool_results": tool_results,
        "images": images,
        "unique_image_attachments": len(unique_attachments),
        "duplicate_image_attachments": len(images) - len(unique_attachments),
        "public_intermediate": intermediate,
        "final_answer_text": answer_text,
        "turn_end_reason": turn_end,
        "events": len(events),
    }


def compute_timing(rows: list[dict], events: list[dict], condition: str) -> dict:
    """Wall-clock decomposition from fsync'd receipt timestamps."""
    first_image_s = None
    model_wait_s = 0.0
    tool_exec_s = 0.0
    pending_llm_t = None
    open_tools: dict[str, float] = {}
    model_steps = 0

    for row in rows:
        elapsed = float(row.get("elapsed_seconds") or 0.0)
        notification = row.get("notification") or {}
        if notification.get("method") != "session.event":
            continue
        event = notification["params"]["event"]
        kind = event.get("type")
        data = event.get("data") or {}
        if kind in ("request/header", "step/start"):
            pending_llm_t = elapsed
        elif kind == "assistant/message":
            model_steps += 1
            if pending_llm_t is not None:
                model_wait_s += max(0.0, elapsed - pending_llm_t)
                pending_llm_t = None
        elif kind == "turn/end" and pending_llm_t is not None:
            model_wait_s += max(0.0, elapsed - pending_llm_t)
            pending_llm_t = None
        elif kind == "tool/call":
            open_tools[str(data.get("callId") or len(open_tools))] = elapsed
        elif kind == "tool/result":
            message = data.get("message") or {}
            call_id = str(data.get("callId") or message.get("toolCallId") or "")
            started = open_tools.pop(call_id, None)
            if started is not None:
                tool_exec_s += max(0.0, elapsed - started)
            blocks = message.get("content") or []
            if any(b.get("type") == "image" for b in blocks) and first_image_s is None:
                first_image_s = round(elapsed, 3)

    return {
        "first_image_delivery_latency_s": first_image_s,
        "first_original_frame_latency_s": first_image_s if condition == "C" else None,
        "first_original_frame_latency_unavailable_reason": (
            None if condition == "C" else "non_native_image_format (composite/JPEG contact sheet, not a native source frame)"
        ),
        "model_steps": model_steps,
        "model_wait_seconds": round(model_wait_s, 3),
        "tool_execution_seconds": round(tool_exec_s, 3),
    }


def compute_visureach_scope(run_dir: Path) -> dict:
    """Count real computed dimension coverage from VisuReach request receipts."""
    dim_pts: dict[str, set] = {}
    rel_pts: dict[str, set] = {}
    wave_pts: set = set()
    receipts = sorted((run_dir / "cache").glob("observer-index-v5/*/requests/*/complete.json"))
    for path in receipts:
        try:
            packet = read_json(path)
        except (ValueError, OSError):
            continue
        if "catalogue" in packet:
            coverage = packet["catalogue"].get("coverage") or {}
            for dimension in coverage.get("capabilities", []):
                dim_pts.setdefault(dimension, set()).update(coverage.get("output_pts", []))
        if "relations" in packet:
            coverage = packet["relations"].get("coverage") or {}
            for relation in coverage.get("capabilities", []):
                rel_pts.setdefault(relation, set()).update(coverage.get("output_pts", []))
        if "wave" in packet:
            wave_pts.update((packet["wave"].get("coverage") or {}).get("output_pts", []))
    return {
        "request_receipt_count": len(receipts),
        "dimensions_computed": {k: len(v) for k, v in sorted(dim_pts.items())},
        "relations_computed": {k: len(v) for k, v in sorted(rel_pts.items())},
        "wave_frames_computed": len(wave_pts),
    }


# --------------------------------------------------------------------------
# Process resource monitor
# --------------------------------------------------------------------------
class ProcessTreeMonitor:
    """Windows process-tree CPU and peak working-set sampler (ctypes only)."""

    TH32CS_SNAPPROCESS = 0x00000002
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    PROCESS_VM_READ = 0x0010

    def __init__(self, root_pid: int, interval_s: float = 0.25):
        import ctypes
        from ctypes import wintypes

        self._ctypes = ctypes
        self._wintypes = wintypes
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.psapi = ctypes.WinDLL("psapi", use_last_error=True)
        self.root_pid = int(root_pid)
        self.interval_s = interval_s
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._proc_cpu: dict[tuple[int, int], tuple[float, float]] = {}
        self._peak_rss_bytes = 0
        self._samples = 0
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> "ProcessTreeMonitor":
        self._thread.start()
        return self

    def _snapshot_pids(self) -> list[int]:
        ctypes = self._ctypes
        wintypes = self._wintypes

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD),
                ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", wintypes.LONG),
                ("dwFlags", wintypes.DWORD),
                ("szExeFile", wintypes.WCHAR * 260),
            ]

        snapshot = self.kernel32.CreateToolhelp32Snapshot(self.TH32CS_SNAPPROCESS, 0)
        if snapshot == wintypes.HANDLE(-1).value:
            return [self.root_pid]
        children: dict[int, list[int]] = {}
        all_pids: set[int] = set()
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            ok = self.kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
            while ok:
                pid = int(entry.th32ProcessID)
                all_pids.add(pid)
                children.setdefault(int(entry.th32ParentProcessID), []).append(pid)
                ok = self.kernel32.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            self.kernel32.CloseHandle(snapshot)
        if self.root_pid not in all_pids:
            return []
        tree: list[int] = []
        seen: set[int] = set()
        stack = [self.root_pid]
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            tree.append(current)
            stack.extend(children.get(current, ()))
        return tree

    def _ft_to_seconds(self, ft) -> float:
        return ((ft.dwHighDateTime << 32) | ft.dwLowDateTime) / 10_000_000.0

    def _ft_to_int(self, ft) -> int:
        return (ft.dwHighDateTime << 32) | ft.dwLowDateTime

    def _sample_once(self) -> None:
        ctypes = self._ctypes
        wintypes = self._wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        pids = self._snapshot_pids()
        if not pids:
            return
        total_ws = 0
        updates: dict[tuple[int, int], tuple[float, float]] = {}
        for pid in pids:
            handle = self.kernel32.OpenProcess(
                self.PROCESS_QUERY_LIMITED_INFORMATION | self.PROCESS_VM_READ, False, pid
            )
            if not handle:
                handle = self.kernel32.OpenProcess(
                    self.PROCESS_QUERY_LIMITED_INFORMATION, False, pid
                )
            if not handle:
                continue
            try:
                created, exited, kernel_time, user_time = (
                    wintypes.FILETIME(),
                    wintypes.FILETIME(),
                    wintypes.FILETIME(),
                    wintypes.FILETIME(),
                )
                if self.kernel32.GetProcessTimes(
                    handle,
                    ctypes.byref(created),
                    ctypes.byref(exited),
                    ctypes.byref(kernel_time),
                    ctypes.byref(user_time),
                ):
                    key = (pid, self._ft_to_int(created))
                    updates[key] = (
                        self._ft_to_seconds(user_time),
                        self._ft_to_seconds(kernel_time),
                    )
                counters = PROCESS_MEMORY_COUNTERS()
                counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
                if self.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                    total_ws += int(counters.WorkingSetSize)
            finally:
                self.kernel32.CloseHandle(handle)
        with self._lock:
            self._samples += 1
            self._peak_rss_bytes = max(self._peak_rss_bytes, total_ws)
            for key, (user_s, kernel_s) in updates.items():
                previous = self._proc_cpu.get(key, (0.0, 0.0))
                self._proc_cpu[key] = (
                    max(previous[0], user_s),
                    max(previous[1], kernel_s),
                )

    def _run(self) -> None:
        while not self._stop.is_set():
            self._sample_once()
            self._stop.wait(self.interval_s)

    def stop(self) -> dict:
        self._sample_once()
        self._stop.set()
        self._thread.join(timeout=3.0)
        with self._lock:
            user_total = sum(v[0] for v in self._proc_cpu.values())
            kernel_total = sum(v[1] for v in self._proc_cpu.values())
            return {
                "cpu_user_seconds": round(user_total, 3),
                "cpu_system_seconds": round(kernel_total, 3),
                "cpu_total_seconds": round(user_total + kernel_total, 3),
                "peak_rss_mb": round(self._peak_rss_bytes / (1024 * 1024), 3),
                "observed_process_count": len(self._proc_cpu),
                "sample_count": self._samples,
            }


# --------------------------------------------------------------------------
# Run index
# --------------------------------------------------------------------------
def load_index() -> dict:
    if RUN_INDEX.exists():
        return read_json(RUN_INDEX)
    entries = []
    for item in ordered_plan():
        entries.append(
            {
                **item,
                "status": "not_started",
                "product_label": profile_mod.PRODUCTS[item["condition"]]["label"],
                "product_version": profile_mod.PRODUCTS[item["condition"]]["version"],
            }
        )
    return {
        "benchmark": "VisuReach-BM02-01",
        "created_at": now_iso(),
        "runs_root": str(RUNS_ROOT),
        "observation_route": ROUTE,
        "plan": entries,
    }


def save_index(index: dict) -> None:
    counts = Counter(entry["status"] for entry in index["plan"])
    index["updated_at"] = now_iso()
    index["counts"] = dict(counts)
    index["completed_count"] = counts.get("completed", 0)
    index["failed_count"] = counts.get("failed", 0) + counts.get("interrupted", 0)
    index["total_peak_proxy_cny"] = round(
        sum(
            float(entry.get("peak_proxy_cny") or 0.0)
            for entry in index["plan"]
            if entry.get("status") == "completed"
        ),
        6,
    )
    write_atomic(RUN_INDEX, index)


def update_index_entry(run_id: str, **fields) -> None:
    index = load_index()
    for entry in index["plan"]:
        if entry["run_id"] == run_id:
            entry.update(fields)
            break
    else:
        raise KeyError(f"run_id not in plan: {run_id}")
    save_index(index)


# --------------------------------------------------------------------------
# Preflight (zero paid calls)
# --------------------------------------------------------------------------
def preflight_one(task_id: str, condition: str, task: dict) -> dict:
    run_dir = PREFLIGHT_ROOT / f"{task_id}__{condition}"
    force_rmtree(run_dir)
    out_file = run_dir / "probe_result.json"
    probe_config = {
        "taskId": task_id,
        "condition": condition,
        "product": profile_mod.PRODUCTS[condition]["label"],
        "videoPath": str(MEDIA),
        "work": str(run_dir / "work"),
        "out": str(out_file),
        "samplePts": 0,
        "route": ROUTE,
    }
    profile, temp, work = profile_mod.build_profile(
        condition, run_dir, HERE / "bm02_preflight_probe.mjs", probe_config
    )
    host = RunTransport(run_dir, profile, temp)
    monitor = ProcessTreeMonitor(host.proc.pid).start()
    usage: Counter = Counter()
    stop: dict = {"kind": "not_started"}
    try:
        host.result(host.send("initialize", ROUTE | {"cwd": str(work)}), 240)
        call = host.send(
            "session/prompt",
            {
                "sessionId": host.session,
                "contentBlocks": [
                    {"type": "text", "text": f"BM02-01 zero-paid preflight: {task_id} / {condition}"}
                ],
            },
        )
        deadline = time.monotonic() + 300
        end = None
        while True:
            msg = host.receive(deadline)
            if msg.get("id") == call and "error" in msg:
                raise RuntimeError(str(msg["error"]))
            params = msg.get("params", {})
            if params.get("sessionId") != host.session:
                continue
            if msg.get("method") == "session.event":
                event = params["event"]
                if event.get("type") == "assistant/message":
                    data = event.get("data") or {}
                    for key, value in (data.get("usage") or {}).items():
                        if isinstance(value, int) and not isinstance(value, bool):
                            usage[key] += value
                if event.get("type") == "turn/end":
                    end = (event.get("data") or {}).get("reason")
            if msg.get("method") == "session.status" and params.get("status") == "idle" and end:
                stop = end
                break
    except (RuntimeError, ValueError, OSError, TimeoutError) as error:
        stop = {"kind": "technical_failure", "detail": str(error)}
    finally:
        resources = monitor.stop()
        host.close(orderly=True)

    data = read_json(out_file) if out_file.exists() else {"finish": "missing_report"}
    assert data.get("finish") == "passed", f"preflight failed for {task_id}/{condition}: {data}"
    assert data.get("paid_model_requests") == 0, f"paid request leaked on {task_id}/{condition}"
    assert dict(usage) == {}, f"unexpected usage on {task_id}/{condition}: {dict(usage)}"
    data["session_stop"] = stop
    data["resources"] = resources
    data["profile_sha256"] = sha256_file(profile)
    write_atomic(out_file, data)
    return data


def run_preflight() -> None:
    tasks, _ = load_tasks()
    summary = {"paid_model_requests": 0, "created_at": now_iso(), "cases": {}}
    for task_id in TASKS:
        for condition in PRODUCTS:
            key = f"{task_id}__{condition}"
            print(f"  [PREFLIGHT] {key} ...", flush=True)
            data = preflight_one(task_id, condition, tasks[task_id])
            summary["cases"][key] = {
                "finish": data["finish"],
                "initial_tool_count": data["initial_surface"]["tool_count"],
                "initial_tool_names": data["initial_surface"]["tool_names"],
                "schema_bytes": data["initial_surface"]["schema_bytes"],
                "isolation": data["isolation"],
                "capability_probes": data.get("capability_probes", {}),
                "profile_sha256": data["profile_sha256"],
                "resources": data["resources"],
                "session_stop": data["session_stop"],
            }
            print(
                f"    ok: tools={data['initial_surface']['tool_count']} "
                f"paid=0 stop={data['session_stop']}",
                flush=True,
            )
    write_atomic(PREFLIGHT_ROOT / "bm02_preflight_summary.json", summary)
    print(f"preflight summary -> {PREFLIGHT_ROOT / 'bm02_preflight_summary.json'}")


# --------------------------------------------------------------------------
# A single paid observation run
# --------------------------------------------------------------------------
def run_one(
    task_id: str,
    condition: str,
    round_no: int,
    prompt: str,
    max_new_cny: Decimal,
) -> dict:
    run_id = run_id_for(task_id, condition, round_no)
    run_dir = RUNS_ROOT / run_id
    if run_dir.exists() and (run_dir / "dispatch.json").exists():
        raise RuntimeError(f"{run_id} already dispatched; refusing to overwrite")

    profile, temp, work = profile_mod.build_profile(condition, run_dir)
    host = RunTransport(run_dir, profile, temp)
    monitor = ProcessTreeMonitor(host.proc.pid).start()

    usage: Counter = Counter()
    headers: list = []
    prompt_sent = False
    in_flight_llm = False
    stop: dict = {"kind": "not_started"}
    started_at = now_iso()

    try:
        host.result(host.send("initialize", ROUTE | {"cwd": str(work)}), 240)
        write_atomic(
            run_dir / "dispatch.json",
            {
                "run_id": run_id,
                "session_id": host.session,
                "task_id": task_id,
                "condition": condition,
                "round": round_no,
                "route": ROUTE,
                "started_at": started_at,
                "state": "dispatching",
                "media": str(MEDIA),
                "media_sha256": MEDIA_SHA256,
            },
        )
        call = host.send(
            "session/prompt",
            {
                "sessionId": host.session,
                "contentBlocks": [{"type": "text", "text": prompt}],
            },
        )
        prompt_sent = True
        deadline = time.monotonic() + RUN_WATCHDOG_SECONDS

        while True:
            msg = host.receive(deadline)
            if msg.get("id") == call and "error" in msg:
                raise RuntimeError(str(msg["error"]))
            params = msg.get("params", {})
            if params.get("sessionId") != host.session:
                continue
            if msg.get("method") == "session.event":
                event = params["event"]
                kind = event.get("type")
                # Every branch below reads this event's own payload. Assigning it
                # once here prevents a later branch from silently reusing the
                # previous event's data.
                data = event.get("data") or {}
                if kind in ("llm/retry", "llm/retry-reset"):
                    raise RuntimeError("Unexpected provider retry event")
                if kind == "request/header":
                    header = data.get("header") or {}
                    config = header.get("config") or data.get("config") or {}
                    actual = {key: config.get(key) for key in ROUTE}
                    headers.append(actual)
                    if actual != ROUTE:
                        raise RuntimeError(f"Provider request config differs from lock: {actual}")
                    in_flight_llm = True
                if kind == "assistant/message":
                    in_flight_llm = False
                    message = data.get("message") or {}
                    message_usage = data.get("usage") or message.get("usage") or {}
                    for key, value in message_usage.items():
                        if isinstance(value, int) and not isinstance(value, bool):
                            usage[key] += value
                    used_cny = cost_usd(dict(usage)) * CNY_PER_USD
                    write_atomic(
                        run_dir / "progress.json",
                        {
                            "used_cny_peak_proxy": float(used_cny),
                            "usage": dict(usage),
                            "request_headers": len(headers),
                            "updated_at": now_iso(),
                        },
                    )
                    if used_cny >= max_new_cny:
                        stop = {
                            "kind": "budget_guard",
                            "used_cny_peak_proxy": float(used_cny),
                        }
                        break
                if kind == "turn/end":
                    reason = data.get("reason")
                    # The host reports `{"kind": "completed"}`; tolerate a bare
                    # string too so a format change degrades to a recorded
                    # failure instead of a silent mis-classification.
                    if isinstance(reason, dict):
                        stop = {"kind": reason.get("kind"), "detail": reason}
                    else:
                        stop = {"kind": reason}
            if (
                msg.get("method") == "session.status"
                and params.get("status") == "idle"
                and isinstance(stop, dict)
                and stop.get("kind") not in (None, "not_started")
            ):
                break
    except TimeoutError:
        stop = {"kind": "experiment_safety_watchdog", "seconds": RUN_WATCHDOG_SECONDS}
    except (RuntimeError, ValueError, OSError) as error:
        stop = {"kind": "technical_failure", "detail": str(error)}
    finally:
        stop_kind = stop.get("kind") if isinstance(stop, dict) else None
        resources = monitor.stop()
        host.close(orderly=stop_kind != "budget_guard")
        wall_seconds = round(time.monotonic() - host.start, 3)

    rows, torn = read_committed(run_dir / "sdk-receipts.jsonl")
    events = [
        row["notification"]["params"]["event"]
        for row in rows
        if row.get("notification", {}).get("method") == "session.event"
    ]
    parsed = parse_events(events)
    timing = compute_timing(rows, events, condition)

    route_ok = (
        parsed["route_verified"]
        and bool(headers)
        and all(cfg == ROUTE for cfg in headers)
        and all(
            row.get("provider") == ROUTE["provider"] and row.get("model") == ROUTE["model"]
            for row in parsed["provider_context"]
        )
    )
    peak_cny = float(cost_usd(parsed["usage"]) * CNY_PER_USD)
    answered = bool(parsed["final_answer_text"].strip())
    # Completion requires four independent conditions: the host ended the turn
    # normally, the route really was the locked one, an answer text was actually
    # produced, and the receipt journal has no torn tail.
    completed = (
        isinstance(stop, dict)
        and stop.get("kind") == "completed"
        and route_ok
        and answered
        and len(torn) == 0
    )

    result = {
        "run_id": run_id,
        "task_id": task_id,
        "condition": condition,
        "round": round_no,
        "product_label": profile_mod.PRODUCTS[condition]["label"],
        "product_version": profile_mod.PRODUCTS[condition]["version"],
        "started_at": started_at,
        "finished_at": now_iso(),
        "session_id": host.session,
        "media": str(MEDIA),
        "media_sha256": MEDIA_SHA256,
        "media_duration_s": MEDIA_DURATION_S,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "prompt_text": prompt,
        "route": ROUTE,
        "route_verified": route_ok,
        "observed_configs": parsed["observed_configs"],
        "provider_context": parsed["provider_context"],
        "stop": stop,
        "state": "completed" if completed else "incomplete",
        "wall_seconds": wall_seconds,
        "rtf": round(wall_seconds / MEDIA_DURATION_S, 3),
        "usage": parsed["usage"],
        "peak_proxy_usd": float(cost_usd(parsed["usage"])),
        "peak_proxy_cny": round(peak_cny, 6),
        "answer": parsed["final_answer_text"],
        "public_intermediate": parsed["public_intermediate"],
        "calls": [
            {
                "event_index": c["event_index"],
                "name": c["name"],
                "arguments": c["arguments"],
            }
            for c in parsed["calls"]
        ],
        "tool_results": parsed["tool_results"],
        "images": parsed["images"],
        "image_attachment_count": len(parsed["images"]),
        "unique_image_attachments": parsed["unique_image_attachments"],
        "duplicate_image_attachments": parsed["duplicate_image_attachments"],
        "tool_calls": len(parsed["calls"]),
        "tool_errors": sum(1 for r in parsed["tool_results"] if r["is_error"]),
        "events": parsed["events"],
        "journal_lines": len(rows),
        "journal_torn_bytes": len(torn),
        "prompt_sent": prompt_sent,
        "in_flight_llm_on_close": in_flight_llm,
        **timing,
        "resources": resources
        | {
            "persistent_data_bytes": dir_bytes(run_dir / "data"),
            "rebuildable_cache_bytes": dir_bytes(run_dir / "cache")
            + dir_bytes(run_dir / "watch-data"),
            "cache_bytes": dir_bytes(run_dir / "cache"),
            "watch_data_bytes": dir_bytes(run_dir / "watch-data"),
        },
        "actual_computation_coverage": compute_visureach_scope(run_dir)
        if condition == "C"
        else None,
    }
    write_atomic(run_dir / "result.json", result)

    update_index_entry(
        run_id,
        status="completed" if completed else "failed",
        state=result["state"],
        stop=result["stop"],
        finished_at=result["finished_at"],
        wall_seconds=result["wall_seconds"],
        peak_proxy_cny=result["peak_proxy_cny"],
        tool_calls=result["tool_calls"],
        image_attachment_count=result["image_attachment_count"],
        session_id=result["session_id"],
        result_path=str(run_dir / "result.json"),
        receipts_path=str(run_dir / "sdk-receipts.jsonl"),
        failure_reason=None if completed else str(result["stop"]),
    )
    return result


# --------------------------------------------------------------------------
# Batch driver
# --------------------------------------------------------------------------
def run_batch(max_runs: int | None, total_cap_cny: float) -> None:
    tasks, common = load_tasks()
    index = load_index()
    save_index(index)

    done = {entry["run_id"] for entry in index["plan"] if entry["status"] == "completed"}
    spent = sum(
        float(entry.get("peak_proxy_cny") or 0.0)
        for entry in index["plan"]
        if entry.get("status") == "completed"
    )

    executed = 0
    for item in ordered_plan():
        if max_runs is not None and executed >= max_runs:
            print("[STOP] reached --max-runs", flush=True)
            return
        run_id = item["run_id"]
        if run_id in done:
            continue
        run_dir = RUNS_ROOT / run_id
        if (run_dir / "dispatch.json").exists() and not (run_dir / "result.json").exists():
            update_index_entry(run_id, status="interrupted", failure_reason="dispatch without result")
            print(f"[SKIP] {run_id}: interrupted dispatch, needs manual reconciliation", flush=True)
            continue
        if spent >= total_cap_cny:
            print(f"[STOP] batch cap reached: CNY {spent:.4f} >= {total_cap_cny:.2f}", flush=True)
            return

        remaining = Decimal(str(total_cap_cny - spent))
        slot_cap = min(Decimal("1.20"), remaining)
        if slot_cap <= Decimal("0.05"):
            print(f"[STOP] remaining CNY {remaining:.4f} too small", flush=True)
            return

        prompt = build_prompt(tasks[item["task_id"]], common)
        update_index_entry(run_id, status="running", started_at=now_iso())
        print(
            f"[RUN] {run_id}  (slot_cap=CNY {slot_cap:.2f}, spent=CNY {spent:.4f})",
            flush=True,
        )
        try:
            result = run_one(
                item["task_id"], item["condition"], item["round"], prompt, slot_cap
            )
            spent += result["peak_proxy_cny"]
            executed += 1
            print(
                f"  -> state={result['state']} stop={result['stop']} "
                f"calls={result['tool_calls']} imgs={result['image_attachment_count']} "
                f"wall={result['wall_seconds']}s cny={result['peak_proxy_cny']:.4f} "
                f"total=CNY {spent:.4f}",
                flush=True,
            )
        except Exception as error:  # noqa: BLE001 - runner fault is recorded, not raised
            update_index_entry(
                run_id,
                status="failed",
                failure_reason=f"runner_exception: {type(error).__name__}: {error}",
                finished_at=now_iso(),
            )
            print(f"  !! runner fault on {run_id}: {error}", flush=True)
            executed += 1


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def print_status() -> None:
    index = load_index()
    counts = Counter(entry["status"] for entry in index["plan"])
    print(json.dumps({"counts": dict(counts), "completed": counts.get("completed", 0)}, indent=2))
    for entry in index["plan"]:
        print(
            f"  {entry['run_id']:52s} {entry['status']:12s} "
            f"{entry.get('wall_seconds') or ''}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true", help="zero-paid isolation check")
    parser.add_argument("--run-approved", action="store_true", help="enable paid observation runs")
    parser.add_argument("--status", action="store_true", help="print run index")
    parser.add_argument("--max-runs", type=int, default=None, help="stop after N new runs")
    parser.add_argument("--cap-cny", type=float, default=12.0, help="batch proxy budget ceiling")
    args = parser.parse_args()

    BM02_ROOT.mkdir(parents=True, exist_ok=True)
    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    if args.status:
        print_status()
        return
    if args.preflight:
        run_preflight()
        return
    if not args.run_approved:
        parser.error("pass --preflight, --status, or --run-approved")
    run_batch(args.max_runs, args.cap_cny)


if __name__ == "__main__":
    main()
