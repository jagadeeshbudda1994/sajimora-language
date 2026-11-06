#!/usr/bin/env python3
"""Accurately measure peak arena memory consumption and peak RSS across all 4 compiler modules.

Monitors the .data arena cursor variable (IMAGE_BASE + data_vaddr) via ReadProcessMemory
and PeakWorkingSetSize via GetProcessMemoryInfo on the running native PE process.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import json
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"
STAGE2 = ROOT / "verification" / "bootstrap" / "stage2"
STAGE3 = ROOT / "verification" / "bootstrap" / "stage3"

MODULES = {
    "frontend": ROOT / "sjm-core" / "frontend" / "frontend.sjm",
    "checker": ROOT / "sjm-core" / "frontend" / "checker.sjm",
    "c7_lower": ROOT / "sjm-core" / "frontend" / "c7_lower.sjm",
    "c7_native": ROOT / "sjm-core" / "frontend" / "c7_native.sjm",
}

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)

k32.OpenProcess.restype = wintypes.HANDLE
k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.ReadProcessMemory.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)
]
k32.CloseHandle.argtypes = [wintypes.HANDLE]


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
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
        ("PrivateUsage", ctypes.c_size_t),
    ]


psapi.GetProcessMemoryInfo.argtypes = [
    wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD
]
psapi.GetProcessMemoryInfo.restype = wintypes.BOOL


def parse_pe_arena_info(exe: Path) -> tuple[int, int, int]:
    """Returns (image_base + data_vaddr, initial_cursor_rva, limit_rva)."""
    b = exe.read_bytes()
    e = struct.unpack_from("<I", b, 0x3C)[0]
    coff = e + 4
    nsec = struct.unpack_from("<H", b, coff + 2)[0]
    opt = coff + 20
    optsize = struct.unpack_from("<H", b, coff + 16)[0]
    base = struct.unpack_from("<Q", b, opt + 24)[0]
    sec = opt + optsize
    for i in range(nsec):
        off = sec + i * 40
        name = bytes(b[off:off + 8]).rstrip(b"\0").decode()
        vsize, vaddr, rawsize, rawptr = struct.unpack_from("<IIII", b, off + 8)
        if name == ".data":
            cur, lim = struct.unpack_from("<QQ", b, rawptr)
            return (base + vaddr, cur, lim)
    raise ValueError(f"No .data section found in {exe}")


def run_stage(exe: Path, timeout: int = 600) -> int:
    p = subprocess.run([str(exe)], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)
    return p.returncode


def monitor_c7_native(exe: Path, timeout: int = 1200) -> dict:
    cursor_va, initial_cur, lim = parse_pe_arena_info(exe)
    p = subprocess.Popen([str(exe)], cwd=str(ROOT))
    h = k32.OpenProcess(0x0410, False, p.pid)
    if not h:
        raise RuntimeError(f"OpenProcess failed on PID {p.pid}")

    t0 = time.time()
    max_cursor = initial_cur
    peak_rss = 0
    peak_commit = 0
    pmc = PROCESS_MEMORY_COUNTERS_EX()
    pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)
    val = ctypes.c_ulonglong(0)
    read_bytes = ctypes.c_size_t(0)

    try:
        while p.poll() is None:
            if time.time() - t0 > timeout:
                p.kill()
                raise TimeoutError(f"c7_native timed out after {timeout}s")

            # Sample arena cursor
            if k32.ReadProcessMemory(h, ctypes.c_void_p(cursor_va), ctypes.byref(val), 8, ctypes.byref(read_bytes)):
                cur_val = val.value
                if cur_val > max_cursor:
                    max_cursor = cur_val

            # Sample RSS and commit
            if psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
                if pmc.WorkingSetSize > peak_rss:
                    peak_rss = pmc.WorkingSetSize
                if pmc.PeakWorkingSetSize > peak_rss:
                    peak_rss = pmc.PeakWorkingSetSize
                if pmc.PrivateUsage > peak_commit:
                    peak_commit = pmc.PrivateUsage

            time.sleep(0.015)  # 15ms sampling interval

        # Final sample after process exit code is ready
        if k32.ReadProcessMemory(h, ctypes.c_void_p(cursor_va), ctypes.byref(val), 8, ctypes.byref(read_bytes)):
            if val.value > max_cursor:
                max_cursor = val.value

        ret = p.poll()
    finally:
        k32.CloseHandle(h)

    duration = round(time.time() - t0, 2)
    arena_bytes = max_cursor - initial_cur
    arena_mib = round(arena_bytes / (1024 * 1024), 2)
    rss_mib = round(peak_rss / (1024 * 1024), 2)
    commit_mib = round(peak_commit / (1024 * 1024), 2)

    return {
        "exit": ret,
        "duration_sec": duration,
        "initial_cursor": hex(initial_cur),
        "peak_cursor": hex(max_cursor),
        "arena_bytes": arena_bytes,
        "arena_peak_mib": arena_mib,
        "peak_rss_mib": rss_mib,
        "peak_commit_mib": commit_mib,
    }


def measure_module(name: str, src: Path, tools_dir: Path) -> dict:
    FRONTEND_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, FRONTEND_WORK / "input.sjm")

    # Clean previous outputs
    for f in ["c7ir.txt", "c7_diag.txt", "native_diag.txt", "native.exe"]:
        p = C7_WORK / f
        if p.exists():
            p.unlink()

    print(f"\n--- Measuring Module: {name} ({src.stat().st_size} bytes source) ---")
    t0 = time.time()

    # Stage: frontend
    rc_fe = run_stage(tools_dir / "frontend.exe")
    print(f"  frontend.exe : exit={rc_fe} in {round(time.time() - t0, 1)}s")
    if rc_fe != 0:
        return {"module": name, "blocked": f"frontend exit {rc_fe}"}

    # Stage: checker
    t1 = time.time()
    rc_ck = run_stage(tools_dir / "checker.exe")
    print(f"  checker.exe  : exit={rc_ck} in {round(time.time() - t1, 1)}s")
    if rc_ck != 0:
        return {"module": name, "blocked": f"checker exit {rc_ck}"}

    # Stage: c7_lower
    t2 = time.time()
    rc_low = run_stage(tools_dir / "c7_lower.exe")
    print(f"  c7_lower.exe : exit={rc_low} in {round(time.time() - t2, 1)}s")
    if rc_low != 0:
        return {"module": name, "blocked": f"c7_lower exit {rc_low}"}

    ir_size = (C7_WORK / "c7ir.txt").stat().st_size if (C7_WORK / "c7ir.txt").exists() else 0
    print(f"  c7ir.txt size: {ir_size} bytes")

    # Stage: c7_native (monitored)
    mon = monitor_c7_native(tools_dir / "c7_native.exe")
    print(f"  c7_native.exe: exit={mon['exit']} in {mon['duration_sec']}s")
    print(f"    -> Arena Peak : {mon['arena_peak_mib']} MiB ({mon['arena_bytes']} bytes)")
    print(f"    -> Process RSS: {mon['peak_rss_mib']} MiB")
    print(f"    -> Commit     : {mon['peak_commit_mib']} MiB")

    diag_text = (C7_WORK / "native_diag.txt").read_text() if (C7_WORK / "native_diag.txt").exists() else ""
    exe_size = (C7_WORK / "native.exe").stat().st_size if (C7_WORK / "native.exe").exists() else 0
    print(f"    -> native.exe : {exe_size} bytes, diag={diag_text.strip()}")

    mon["module"] = name
    mon["ir_size"] = ir_size
    mon["exe_size"] = exe_size
    mon["diag"] = diag_text.strip()
    return mon


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tools", default=str(STAGE2), help="Tools directory (default: stage2)")
    parser.add_argument("--modules", default="frontend,checker,c7_lower,c7_native", help="Modules to measure")
    parser.add_argument("--out", default="arena_measurements.json", help="Output JSON file")
    args = parser.parse_args()

    tools_dir = Path(args.tools)
    modules = [m.strip() for m in args.modules.split(",")]
    results = []

    for m in modules:
        if m in MODULES:
            r = measure_module(m, MODULES[m], tools_dir)
            results.append(r)

    out_path = Path(args.out)
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved measurements to {out_path}")


if __name__ == "__main__":
    main()
