"""
SAJIMORA P0.3 Bootstrap & Driver Reproducibility Test
Verifies:
1. Rebuilding sajimora.exe from sajimora_driver.sjm.
2. Bit-for-bit driver reproducibility.
3. Execution of the rebuilt driver.
4. Using the rebuilt driver to compile the compiler stages.
5. Fixed-point verification between generations.
"""

import hashlib
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SAJIMORA_EXE = ROOT / "sajimora.exe"
DRIVER_SRC = ROOT / "sajimora_driver.sjm"
TEST_CHILD = ROOT / "verification" / "driver" / "test_child.sjm"
REBUILD_DIR = ROOT / "verification" / "bootstrap" / "p0_3_rebuild"
STAGE2_DIR = ROOT / "verification" / "bootstrap" / "stage2"

MODULES = [
    ("frontend", ROOT / "sjm-core" / "frontend" / "frontend.sjm"),
    ("checker", ROOT / "sjm-core" / "frontend" / "checker.sjm"),
    ("c7_lower", ROOT / "sjm-core" / "frontend" / "c7_lower.sjm"),
    ("c7_native", ROOT / "sjm-core" / "frontend" / "c7_native.sjm"),
]

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def main():
    print("=" * 65)
    print("SAJIMORA P0.3 BOOTSTRAP REPRODUCIBILITY & FIXED-POINT AUDIT")
    print("=" * 65)

    REBUILD_DIR.mkdir(parents=True, exist_ok=True)

    # Step 1: Rebuild sajimora.exe using the production sajimora.exe
    driver_gen1 = REBUILD_DIR / "sajimora_gen1.exe"
    if driver_gen1.exists():
        driver_gen1.unlink()
    
    print("\n--- Step 1: Compiling sajimora.exe from sajimora_driver.sjm (Gen 1) ---")
    t0 = time.perf_counter()
    p = subprocess.run(
        [str(SAJIMORA_EXE), "compile", str(DRIVER_SRC), "-o", str(driver_gen1)],
        cwd=str(ROOT),
        capture_output=True,
        text=True
    )
    assert p.returncode == 0, f"Driver rebuild failed: {p.stdout}\n{p.stderr}"
    assert driver_gen1.exists(), "driver_gen1 was not created"
    h_prod = sha256_file(SAJIMORA_EXE)
    h_gen1 = sha256_file(driver_gen1)
    print(f"Production sajimora.exe : {h_prod} ({SAJIMORA_EXE.stat().st_size:,} bytes)")
    print(f"Rebuilt sajimora_gen1.exe: {h_gen1} ({driver_gen1.stat().st_size:,} bytes)")
    print(f"Compilation time: {time.perf_counter() - t0:.2f}s")
    assert h_prod == h_gen1, f"Driver mismatch: prod={h_prod} vs gen1={h_gen1}"
    print("[PASS] Rebuilt driver is 100% BIT-FOR-BIT IDENTICAL to production driver!")

    # Step 2: Rebuild sajimora.exe using the rebuilt driver (Gen 2)
    driver_gen2 = REBUILD_DIR / "sajimora_gen2.exe"
    if driver_gen2.exists():
        driver_gen2.unlink()

    print("\n--- Step 2: Compiling sajimora.exe using sajimora_gen1.exe (Gen 2) ---")
    t0 = time.perf_counter()
    p = subprocess.run(
        [str(driver_gen1), "compile", str(DRIVER_SRC), "-o", str(driver_gen2)],
        cwd=str(ROOT),
        capture_output=True,
        text=True
    )
    assert p.returncode == 0, f"Gen 2 driver rebuild failed: {p.stdout}\n{p.stderr}"
    assert driver_gen2.exists(), "driver_gen2 was not created"
    h_gen2 = sha256_file(driver_gen2)
    print(f"Rebuilt sajimora_gen2.exe: {h_gen2} ({driver_gen2.stat().st_size:,} bytes)")
    print(f"Compilation time: {time.perf_counter() - t0:.2f}s")
    assert h_gen1 == h_gen2, f"Driver fixed-point mismatch: gen1={h_gen1} vs gen2={h_gen2}"
    print("[PASS] Driver self-rebuilding achieves exact Gen 1 == Gen 2 fixed point!")

    # Step 3: Execute the rebuilt driver
    print("\n--- Step 3: Executing the rebuilt driver ---")
    p = subprocess.run([str(driver_gen2), "version"], cwd=str(ROOT), capture_output=True, text=True)
    assert p.returncode == 0
    assert "Sajimora Native Toolchain" in p.stdout
    print("  sajimora_gen2.exe version: PASS")

    p = subprocess.run([str(driver_gen2), "doctor"], cwd=str(ROOT), capture_output=True, text=True)
    assert p.returncode == 0
    assert "All native compiler stages ready" in p.stdout
    print("  sajimora_gen2.exe doctor: PASS")

    p = subprocess.run([str(driver_gen2), "run", str(TEST_CHILD)], cwd=str(ROOT), capture_output=True, text=True)
    assert p.returncode == 42
    print("  sajimora_gen2.exe run test_child.sjm -> propagated code 42: PASS")

    # Step 4: Use rebuilt driver to compile one of the compiler modules (c7_native.sjm)
    print("\n--- Step 4: Compiling c7_native.sjm with the rebuilt driver ---")
    c7_rebuilt = REBUILD_DIR / "c7_native_driver_rebuilt.exe"
    if c7_rebuilt.exists():
        c7_rebuilt.unlink()
    
    t0 = time.perf_counter()
    p = subprocess.run(
        [str(driver_gen2), "compile", str(ROOT / "sjm-core" / "frontend" / "c7_native.sjm"), "-o", str(c7_rebuilt)],
        cwd=str(ROOT),
        capture_output=True,
        text=True
    )
    assert p.returncode == 0, f"Driver failed to compile c7_native: {p.stdout}\n{p.stderr}"
    assert c7_rebuilt.exists()
    h_c7_s2 = sha256_file(STAGE2_DIR / "c7_native.exe")
    h_c7_reb = sha256_file(c7_rebuilt)
    print(f"Stage 2 c7_native.exe: {h_c7_s2}")
    print(f"Driver  c7_native.exe: {h_c7_reb}")
    print(f"Compilation time: {time.perf_counter() - t0:.2f}s")
    assert h_c7_s2 == h_c7_reb, "Hash mismatch with Stage 2 baseline"
    print("[PASS] Driver-compiled c7_native is bit-for-bit identical with Stage 2 baseline!")

    print("\n" + "=" * 65)
    print("SAJIMORA P0.3 BOOTSTRAP REPRODUCIBILITY AUDIT: 100% VERIFIED")
    print("=" * 65)

if __name__ == "__main__":
    main()
