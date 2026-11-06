import time
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
WORKSPACES_DIR = ROOT / "verification" / "workspaces"
LOCK_FILE = WORKSPACES_DIR / "pipeline.lock"
ACTIVE_FILE = WORKSPACES_DIR / "pipeline.active"

WORKSPACES_DIR.mkdir(parents=True, exist_ok=True)
if LOCK_FILE.exists():
    LOCK_FILE.unlink()
ACTIVE_FILE.write_text("2\n", encoding="utf-8")

print("Created active stage 2 marker, lock file deleted. Launching competitor...")
t0 = time.perf_counter()

src_dummy = ROOT / "verification" / "driver" / "p1_2_1_qa" / "dummy.sjm"
src_dummy.write_text("to start application -> returns Int:\n    return 42\n", encoding="utf-8")
out_dummy = ROOT / "verification" / "driver" / "p1_2_1_qa" / "dummy.exe"

proc = subprocess.Popen([str(SAJIMORA_EXE), "compile", str(src_dummy), "-o", str(out_dummy)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

while True:
    time.sleep(0.1)
    dur = time.perf_counter() - t0
    # Check if active file was deleted or overwritten or lock recreated
    act_content = ACTIVE_FILE.read_text(encoding="utf-8") if ACTIVE_FILE.exists() else None
    if act_content != "2\n":
        print(f"EVICTION DETECTED after {dur:.3f}s! Active file state: {act_content}")
        break
    if proc.poll() is not None:
        print(f"Process finished in {dur:.3f}s with rc {proc.returncode}")
        break
    if dur > 30:
        print(f"Timed out after 30s. No eviction yet.")
        proc.kill()
        break

stdout, stderr = proc.communicate(timeout=10)
print(f"Competitor finished. RC: {proc.returncode}")
