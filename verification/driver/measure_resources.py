"""
Measure peak RSS, process handles, and execution time per stage.
"""
import subprocess
import time
import psutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
STAGE2 = ROOT / "verification" / "bootstrap" / "stage2"
FE_WORK = ROOT / "verification" / "frontend" / "work"
C7_WORK = ROOT / "verification" / "pure_backend" / "work"
SRC = ROOT / "verification" / "aggregate" / "list" / "fixtures" / "build64.sjm"

def measure_stage(name: str):
    exe = STAGE2 / f"{name}.exe"
    p = subprocess.Popen([str(exe)], cwd=str(ROOT))
    proc = psutil.Process(p.pid)
    peak_rss = 0
    t0 = time.perf_counter()
    while p.poll() is None:
        try:
            mem = proc.memory_info().rss
            if mem > peak_rss:
                peak_rss = mem
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            break
        time.sleep(0.005)
    p.wait()
    dur = time.perf_counter() - t0
    return peak_rss, dur, p.returncode

def main():
    print("=" * 60)
    print("SAJIMORA COMPILER STAGE RESOURCE BENCHMARK")
    print("=" * 60)

    # Stage input
    FE_WORK.mkdir(parents=True, exist_ok=True)
    C7_WORK.mkdir(parents=True, exist_ok=True)
    import shutil
    shutil.copyfile(SRC, FE_WORK / "input.sjm")

    stages = ["frontend", "checker", "c7_lower", "c7_native"]
    for s in stages:
        rss, dur, rc = measure_stage(s)
        print(f"  Stage {s:12}: Peak RSS = {rss / (1024 * 1024):6.2f} MB | Wall Clock = {dur:5.2f}s | Exit = {rc}")

    # Now measure sajimora.exe build
    sajimora_exe = ROOT / "sajimora.exe"
    p = subprocess.Popen([str(sajimora_exe), "build", str(SRC)], cwd=str(ROOT))
    proc = psutil.Process(p.pid)
    driver_peak_rss = 0
    t0 = time.perf_counter()
    while p.poll() is None:
        try:
            mem = proc.memory_info().rss
            if mem > driver_peak_rss:
                driver_peak_rss = mem
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            break
        time.sleep(0.01)
    p.wait()
    driver_dur = time.perf_counter() - t0
    print(f"  Driver sajimora.exe: Peak RSS = {driver_peak_rss / (1024 * 1024):6.2f} MB | Wall Clock = {driver_dur:5.2f}s | Exit = {p.returncode}")

    out_exe = ROOT / "build64.exe"
    if out_exe.exists():
        out_exe.unlink()

if __name__ == "__main__":
    main()
