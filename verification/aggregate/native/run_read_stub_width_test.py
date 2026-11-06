#!/usr/bin/env python3
"""Regression gate for the 2026-11-05 rt_read_file count-width defect.

The native file-I/O stub reads the `ReadFile` byte count (a DWORD) out of an
8-byte stack slot with a 64-bit compare. Bits 32-63 of that slot are never
written, so a stale high dword turned a 2-byte file into a ~4.3-billion-iteration
push loop that walked the 64 MiB arena and aborted `rt_buf_push` with exit 134.
That single defect blocked every C7-built Stage 2 tool that reads a file.

Checks (all deterministic, no compiler run required):

1. the assembled blob compares the count with its true width
   (`44 3b 54 24 58` = `cmp r10d, dword ptr [rsp+58h]`, REX.R without REX.W);
2. the blob length is still 692 and the 18 relocation offsets are unchanged, so
   `patch_file_stubs` in the driver still addresses the right sites;
3. the byte literal embedded in `sjm-core/frontend/c7_native_driver.sjm`
   (`to rt_file_blob`) is byte-identical to the assembled blob, i.e. generated
   source and generator cannot drift;
4. the composed `sjm-core/frontend/c7_native.sjm` contains that same literal,
   so the file the bootstrap chain actually compiles carries the fix.

Exit: 0 PASS, 1 FAIL, 2 BLOCKED (inputs missing).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLOB_JSON = HERE / "file_stubs_blob.json"
DRIVER = ROOT / "sjm-core" / "frontend" / "c7_native_driver.sjm"
COMPOSED = ROOT / "sjm-core" / "frontend" / "c7_native.sjm"

LOOP_PREFIX = bytes([0x4C, 0x8B, 0x54, 0x24, 0x50])          # mov r10, [rsp+50h]
FIXED_CMP = bytes([0x44, 0x3B, 0x54, 0x24, 0x58])            # cmp r10d, dword [rsp+58h]
BROKEN_CMP = bytes([0x4C, 0x3B, 0x54, 0x24, 0x58])           # cmp r10,  qword [rsp+58h]
EXPECTED_LEN = 692
EXPECTED_PATCHES = [24, 131, 160, 173, 188, 205, 255, 303, 334,
                    358, 363, 376, 417, 521, 557, 639, 654, 675]


def driver_literal(text: str) -> bytes | None:
    m = re.search(r"to rt_file_blob -> returns List of Int:(.*?)\n    return b\n", text, re.S)
    if not m:
        return None
    return bytes(int(v) for c in re.findall(r"let c\d+ be List of Int \[([0-9, ]+)\]", m.group(1))
                 for v in c.split(","))


def main() -> int:
    fails: list[str] = []
    notes: list[str] = []

    if not BLOB_JSON.exists():
        print(f"BLOCKED: {BLOB_JSON.relative_to(ROOT)} missing (run build_file_stubs.py)")
        return 2
    blob = json.loads(BLOB_JSON.read_text(encoding="utf-8"))
    raw = bytes(blob["bytes"])

    # 1 width of the loop compare
    i = raw.find(LOOP_PREFIX)
    if i < 0:
        fails.append("rt_read_file push loop not found in assembled blob")
    else:
        got = raw[i + 5:i + 10]
        if got == FIXED_CMP:
            notes.append(f"loop compare at blob offset {i+5} is 32-bit (cmp r10d, dword [rsp+58h])")
        elif got == BROKEN_CMP:
            fails.append(f"REGRESSION: loop compare at {i+5} is the 64-bit form "
                         "(qword read of a DWORD API output)")
        else:
            fails.append(f"unexpected loop compare encoding {got.hex(' ')} at {i+5}")

    # 2 length + relocation layout
    if len(raw) != EXPECTED_LEN or blob.get("length") != EXPECTED_LEN:
        fails.append(f"blob length {len(raw)} != {EXPECTED_LEN}")
    patches = sorted(p["offset"] for p in blob["patches"])
    if patches != sorted(EXPECTED_PATCHES):
        fails.append(f"relocation offsets changed: {patches}")
    else:
        notes.append("18 relocation offsets unchanged (driver patch_file_stubs still valid)")

    # 3 driver literal == assembled blob
    if not DRIVER.exists():
        print(f"BLOCKED: {DRIVER} missing")
        return 2
    lit = driver_literal(DRIVER.read_text(encoding="utf-8"))
    if lit is None:
        fails.append("rt_file_blob literal not found in c7_native_driver.sjm")
    elif lit != raw:
        diff = [hex(k) for k in range(min(len(lit), len(raw))) if lit[k] != raw[k]]
        fails.append(f"driver literal differs from assembled blob at {diff[:8]} "
                     "(run sync_driver_blob.py)")
    else:
        notes.append(f"driver literal matches assembled blob ({len(raw)} bytes)")

    # 4 composed compiler carries it
    if COMPOSED.exists():
        clit = driver_literal(COMPOSED.read_text(encoding="utf-8"))
        if clit is None:
            fails.append("rt_file_blob literal missing from composed c7_native.sjm (stale compose)")
        elif lit is not None and clit != lit:
            fails.append("composed c7_native.sjm literal != driver literal (recompose required)")
        else:
            notes.append("composed c7_native.sjm carries the same literal")
    else:
        fails.append("sjm-core/frontend/c7_native.sjm missing")

    for n in notes:
        print("ok:", n)
    if fails:
        for f in fails:
            print("FAIL:", f)
        print("STATUS: FAIL")
        return 1
    print("STATUS: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
