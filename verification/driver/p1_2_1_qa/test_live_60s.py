import time
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
WORK_DIR = ROOT / "verification" / "driver" / "p1_2_1_qa" / "work_60s"
STAGING_FE_INPUT = ROOT / "verification" / "frontend" / "work" / "input.sjm"
ACTIVE_FILE = ROOT / "verification" / "workspaces" / "pipeline.active"
LOCK_FILE = ROOT / "verification" / "workspaces" / "pipeline.lock"
C7_NATIVE_SJM = ROOT / "sjm-core" / "frontend" / "c7_native.sjm"

WORK_DIR.mkdir(parents=True, exist_ok=True)
LOCK_FILE.write_text("1\n", encoding="utf-8")
if ACTIVE_FILE.exists():
    ACTIVE_FILE.unlink()

print("=== Starting Real 60-Second Active Stage Protection Test ===")
out_a = WORK_DIR / "c7_out.exe"
src_b = WORK_DIR / "b.sjm"
out_b = WORK_DIR / "b.exe"
src_b.write_text("to start application -> returns Int:\n    return 222\n", encoding="utf-8")

# 1. Start Build A compiling c7_native.sjm (which takes >3 minutes in Stage 2)
print("  [+] Starting Build A compiling c7_native.sjm...")
proc_a = subprocess.Popen(
    [str(SAJIMORA_EXE), "compile", str(C7_NATIVE_SJM), "-o", str(out_a)],
    cwd=str(ROOT),
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

# Wait until Build A acquires lock and enters Stage 2
t0 = time.perf_counter()
while time.perf_counter() - t0 < 10.0:
    if ACTIVE_FILE.exists():
        content = ACTIVE_FILE.read_text(encoding="utf-8", errors="ignore").strip()
        if content.startswith("2"):
            break
    time.sleep(0.05)

print(f"  [+] Build A entered Stage 2 (active file: '{ACTIVE_FILE.read_text(encoding='utf-8').strip()}')")
initial_hash = STAGING_FE_INPUT.read_bytes()

# 2. Launch competing Build B
print("  [+] Launching competing Build B while Build A is in Stage 2...")
t_b_start = time.perf_counter()
proc_b = subprocess.Popen(
    [str(SAJIMORA_EXE), "compile", str(src_b), "-o", str(out_b)],
    cwd=str(ROOT),
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

# 3. Monitor for 60 seconds
tokens_seen = set()
false_eviction = False
for sec in range(1, 61):
    time.sleep(1.0)
    # Check if Build B finished or stole lock
    if proc_b.poll() is not None:
        false_eviction = True
        print(f"  [!] FAIL: Build B exited prematurely at +{sec}s with code {proc_b.returncode}!")
        break
    # Check if staging input was overwritten
    if STAGING_FE_INPUT.read_bytes() != initial_hash:
        false_eviction = True
        print(f"  [!] FAIL: Staging input overwritten at +{sec}s!")
        break
    # Read active heartbeat
    if ACTIVE_FILE.exists():
        raw = ACTIVE_FILE.read_text(encoding="utf-8", errors="ignore").strip()
        tokens_seen.add(raw)
    if sec % 10 == 0:
        print(f"      + {sec}s elapsed: Build A still running, {len(tokens_seen)} unique heartbeats seen, Build B waiting.")

print(f"\n60-Second Monitoring Finished:")
print(f"  False Eviction: {false_eviction}")
print(f"  Unique Heartbeats Observed: {len(tokens_seen)}")
print(f"  Build A Still Alive: {proc_a.poll() is None}")
print(f"  Build B Still Waiting: {proc_b.poll() is None}")

# Clean up processes
proc_a.kill()
proc_b.kill()
proc_a.wait()
proc_b.wait()
LOCK_FILE.write_text("1\n", encoding="utf-8")
if ACTIVE_FILE.exists():
    ACTIVE_FILE.unlink()

assert not false_eviction, "False eviction occurred during 60s active stage!"
assert len(tokens_seen) >= 20, f"Expected active heartbeat progression, but saw {len(tokens_seen)} tokens"
print("[PASS] REAL 60-SECOND ACTIVE STAGE PROTECTION VERIFIED WITH ZERO FALSE EVICTION!")
