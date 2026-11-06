#!/usr/bin/env python3
"""Sync/verify the file-stub blob literal embedded in the C7 native driver.

`sjm-core/frontend/c7_native_driver.sjm` embeds the hand-assembled file-I/O
stubs as `to rt_file_blob` byte chunks.  The authoritative producer is:

    verification/aggregate/native/file_stubs.asm   (hand-written source)
      -> ml64 via verification/aggregate/native/build_file_stubs.py
      -> verification/aggregate/native/file_stubs_blob.json

This script keeps the embedded literal byte-identical to that generated blob,
so generated source and generator can never drift apart.

Usage:
    python verification/aggregate/native/sync_driver_blob.py            # rewrite if needed
    python verification/aggregate/native/sync_driver_blob.py --verify    # fail-closed check
Exit: 0 ok (already in sync, or rewritten), 1 mismatch under --verify, 2 inputs missing.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
JSON = HERE / "file_stubs_blob.json"
DRIVER = ROOT / "sjm-core" / "frontend" / "c7_native_driver.sjm"
CHUNK = 40
HEADER = "to rt_file_blob -> returns List of Int"


def blob_bytes() -> list[int] | None:
    if not JSON.exists():
        return None
    data = json.loads(JSON.read_text(encoding="utf-8"))
    return list(data["bytes"])


def render(want: list[int]) -> str:
    lines = [HEADER + ":"]
    for i in range(0, len(want), CHUNK):
        part = want[i : i + CHUNK]
        lines.append(f"    let c{i // CHUNK} be List of Int [{', '.join(str(v) for v in part)}]")
    lines.append("    let mutable b be bappend(host_buf_new(), c0)")
    for i in range(1, (len(want) + CHUNK - 1) // CHUNK):
        lines.append(f"    set b to bappend(b, c{i})")
    lines.append("    return b")
    return "\n".join(lines) + "\n"


def current_literal(text: str) -> list[int] | None:
    m = re.search(re.escape(HEADER) + r":(.*?)\n    return b\n", text, re.S)
    if not m:
        return None
    return [int(v) for c in re.findall(r"let c\d+ be List of Int \[([0-9, ]+)\]", m.group(1)) for v in c.split(",")]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true", help="check only; never write")
    args = ap.parse_args()

    want = blob_bytes()
    if want is None:
        print(f"BLOCKED: {JSON.relative_to(ROOT)} missing; run build_file_stubs.py first")
        return 2
    if not DRIVER.exists():
        print(f"BLOCKED: {DRIVER.relative_to(ROOT)} missing")
        return 2

    text = DRIVER.read_text(encoding="utf-8")
    have = current_literal(text)
    if have is None:
        print("BLOCKED: rt_file_blob literal not found in driver")
        return 2

    if have == want:
        diffs = []
        print(f"IN SYNC: {len(want)} bytes, {(len(want) + CHUNK - 1) // CHUNK} chunks")
    else:
        diffs = [i for i in range(max(len(have), len(want))) if (have + [0] * 999)[i] != (want + [0] * 999)[i]]
        print(f"OUT OF SYNC: {len(diffs)} differing offsets, first {[hex(d) for d in diffs[:8]]}")

    if args.verify:
        return 1 if diffs else 0

    if not diffs:
        return 0
    start = text.index(HEADER + ":\n")
    end = text.index("\n    return b\n", start) + len("\n    return b\n")
    DRIVER.write_text(text[:start] + render(want) + text[end:], encoding="utf-8")
    after = current_literal(DRIVER.read_text(encoding="utf-8"))
    print("rewritten" if after == want else "WRITE FAILED")
    return 0 if after == want else 1


if __name__ == "__main__":
    sys.exit(main())
