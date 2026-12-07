"""Zero-dependency Windows process-tree CPU & Peak RSS monitor via Win32 ctypes."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import threading
import time

TH32CS_SNAPPROCESS = 0x00000002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_VM_READ = 0x0010

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)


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


def _ft_to_seconds(ft: wintypes.FILETIME) -> float:
    val = (ft.dwHighDateTime << 32) | ft.dwLowDateTime
    return val / 10_000_000.0


def _ft_to_int(ft: wintypes.FILETIME) -> int:
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def _snapshot_tree_pids(root_pid: int) -> list[int]:
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == wintypes.HANDLE(-1).value:
        return [root_pid]
    children: dict[int, list[int]] = {}
    all_pids: set[int] = set()
    try:
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            pid = int(pe.th32ProcessID)
            ppid = int(pe.th32ParentProcessID)
            all_pids.add(pid)
            children.setdefault(ppid, []).append(pid)
            ok = kernel32.Process32NextW(snap, ctypes.byref(pe))
    finally:
        kernel32.CloseHandle(snap)

    if root_pid not in all_pids:
        return []
    tree: list[int] = []
    seen: set[int] = set()
    stack = [root_pid]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        tree.append(cur)
        stack.extend(children.get(cur, ()))
    return tree


class ProcessTreeMonitor:
    """Polls descendant CPU user/kernel time and concurrent Peak RSS in a background thread."""

    def __init__(self, root_pid: int, interval_s: float = 0.25):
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

    def stop(self) -> dict:
        self._sample_once()
        self._stop.set()
        self._thread.join(timeout=2.0)
        return self.summary()

    def _sample_once(self) -> None:
        pids = _snapshot_tree_pids(self.root_pid)
        if not pids:
            return
        total_ws = 0
        updates: dict[tuple[int, int], tuple[float, float]] = {}
        for pid in pids:
            h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, pid)
            if not h:
                h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not h:
                continue
            try:
                ct, et, kt, ut = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
                if kernel32.GetProcessTimes(h, ctypes.byref(ct), ctypes.byref(et), ctypes.byref(kt), ctypes.byref(ut)):
                    key = (pid, _ft_to_int(ct))
                    updates[key] = (_ft_to_seconds(ut), _ft_to_seconds(kt))
                pmc = PROCESS_MEMORY_COUNTERS()
                pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
                if psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
                    total_ws += int(pmc.WorkingSetSize)
            finally:
                kernel32.CloseHandle(h)
        with self._lock:
            self._samples += 1
            if total_ws > self._peak_rss_bytes:
                self._peak_rss_bytes = total_ws
            for key, (u_s, k_s) in updates.items():
                prev_u, prev_k = self._proc_cpu.get(key, (0.0, 0.0))
                self._proc_cpu[key] = (max(prev_u, u_s), max(prev_k, k_s))

    def _run(self) -> None:
        while not self._stop.is_set():
            self._sample_once()
            self._stop.wait(self.interval_s)

    def summary(self) -> dict:
        with self._lock:
            u_tot = sum(v[0] for v in self._proc_cpu.values())
            k_tot = sum(v[1] for v in self._proc_cpu.values())
            return {
                "cpu_user_seconds": round(u_tot, 3),
                "cpu_system_seconds": round(k_tot, 3),
                "cpu_total_seconds": round(u_tot + k_tot, 3),
                "peak_rss_mb": round(self._peak_rss_bytes / (1024 * 1024), 3),
                "observed_process_count": len(self._proc_cpu),
                "sample_count": self._samples,
            }
