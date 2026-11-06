#!/usr/bin/env python3
"""Assemble the native file-I/O stubs and extract bytes + relocations.

Runs ml64 on file_stubs.asm, parses the COFF object, and writes
file_stubs_blob.json with:

  bytes    : the .text blob in emission order
  patches  : [{offset, symbol}] REL32 sites the PE driver must resolve

The driver resolves each symbol to the existing runtime blob (arena_take,
rt_buf_new, rt_buf_push) or to an IAT slot (CreateFileA, GetFileSizeEx,
ReadFile, WriteFile, CloseHandle).

Usage: python verification/aggregate/native/build_file_stubs.py
"""
from __future__ import annotations

import json
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASM = HERE / "file_stubs.asm"
OBJ = HERE / "file_stubs.obj"
OUT = HERE / "file_stubs_blob.json"

ML64 = Path(
    r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools"
    r"\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\ml64.exe"
)

EXPECTED_REL32 = 0x0004


def parse_coff(path: Path) -> tuple[bytes, list[dict], dict]:
    data = path.read_bytes()
    machine, nsec, _ts, sym_ptr, nsym, opt_hdr, _chars = struct.unpack_from("<HHIIIHH", data, 0)
    if machine != 0x8664:
        raise SystemExit(f"unexpected machine 0x{machine:04x}")
    if opt_hdr != 0:
        raise SystemExit("unexpected optional header in object")

    sections = []
    off = 20
    for _ in range(nsec):
        name, vsize, vaddr, rawsize, rawptr, relptr, _linptr, nrel, _nlin, _flags = struct.unpack_from(
            "<8sIIIIIIHHI", data, off
        )
        sections.append(
            {
                "name": name.rstrip(b"\x00").decode("ascii", "replace"),
                "vaddr": vaddr,
                "rawsize": rawsize,
                "rawptr": rawptr,
                "relptr": relptr,
                "nrel": nrel,
            }
        )
        off += 40

    syms = []
    strtab_off = sym_ptr + nsym * 18
    strtab_size = struct.unpack_from("<I", data, strtab_off)[0] if nsym else 0

    def sym_name(name8: bytes) -> str:
        if name8[:4] == b"\x00\x00\x00\x00":
            so = struct.unpack_from("<I", name8, 4)[0]
            start = strtab_off + so
            end = data.index(b"\x00", start)
            return data[start:end].decode("ascii", "replace")
        return name8.rstrip(b"\x00").decode("ascii", "replace")

    for i in range(nsym):
        base = sym_ptr + i * 18
        name8, value, secnum, _type, storage, naux = struct.unpack_from("<8sIhHBB", data, base)
        syms.append({"name": sym_name(name8), "value": value, "section": secnum, "aux": naux})

    text = next((s for s in sections if s["name"].startswith(".text")), None)
    if text is None:
        raise SystemExit("no .text section in object")
    raw = data[text["rawptr"] : text["rawptr"] + text["rawsize"]]

    patches = []
    for r in range(text["nrel"]):
        base = text["relptr"] + r * 10
        va, symidx, rtype = struct.unpack_from("<IIH", data, base)
        if rtype != EXPECTED_REL32:
            raise SystemExit(f"unsupported relocation type 0x{rtype:04x} at {va:#x}")
        name = syms[symidx]["name"]
        patches.append({"offset": va, "symbol": name})

    target_syms = {
        "rt_read_file",
        "rt_write_file",
        "rt_get_argc",
        "rt_get_arg",
        "rt_spawn_process",
        "rt_wait_process",
        "rt_process_exit_code",
        "rt_close_process",
        "rt_print",
        "rt_delete_file",
        "rt_create_dir",
    }
    labels = {
        s["name"]: s["value"]
        for s in syms
        if s["section"] == sections.index(text) + 1 and s["name"] in target_syms
    }
    return raw, patches, labels


def main() -> int:
    if not ML64.exists():
        print(f"FAIL: ml64 not found at {ML64}")
        return 2
    p = subprocess.run([str(ML64), "/nologo", "/c", f"/Fo{OBJ}", str(ASM)], capture_output=True, text=True)
    if p.returncode != 0:
        print("FAIL: ml64", p.stdout, p.stderr)
        return 2
    raw, patches, labels = parse_coff(OBJ)
    out = {
        "source": str(ASM.relative_to(HERE.parents[2])),
        "bytes": list(raw),
        "length": len(raw),
        "patches": patches,
        "labels": labels,
        "symbols": sorted({p["symbol"] for p in patches}),
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"assembled {len(raw)} bytes, {len(patches)} relocations")
    for sym in out["symbols"]:
        offs = [patches[i]["offset"] for i in range(len(patches)) if patches[i]["symbol"] == sym]
        print(f"  {sym}: {', '.join(hex(o) for o in offs)}")
    print("labels:")
    for k, v in sorted(labels.items(), key=lambda x: x[1]):
        print(f"  {k}: {v} (0x{v:x})")
    print(f"evidence: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
