#!/usr/bin/env python3
"""Independent byte-level verification of the pure x86 encoder.

A generated .sjm probe encodes a matrix of MachineInst values with the real
emitter and writes decimal bytes. This script re-encodes the same cases with an
independent Python model and compares every byte.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SJM = ROOT / "target" / "debug" / "sjm.exe"
EMITTER = ROOT / "sjm-core" / "codegen" / "pure_x86_emitter.sjm"
WORK = ROOT / "verification" / "pure_backend" / "work"
PROBE = WORK / "encoder_probe.sjm"
OUT = WORK / "encoder_bytes.txt"
EVIDENCE = ROOT / "ENCODER-BYTE-EVIDENCE.json"

HW = {0: 0, 1: 1, 2: 2, 3: 8, 4: 9, 5: 10, 6: 11, 7: 3, 8: 6, 9: 7,
      10: 12, 11: 13, 12: 14, 13: 15, 14: 4, 15: 5}

# id, opcode, dest, src, imm, stack_offset, target_label
CASES = [
    (1, 0, 0, 7, 0, 0, 0),
    (2, 0, 10, 13, 0, 0, 0),
    (3, 1, 0, 0, 42, 0, 0),
    (4, 1, 10, 0, -1, 0, 0),
    (5, 2, 0, 0, 0, 8, 0),
    (6, 2, 10, 0, 0, 128, 0),
    (7, 2, 1, 0, 0, 129, 0),
    (8, 3, 0, 7, 0, 8, 0),
    (9, 3, 0, 13, 0, 256, 0),
    (10, 4, 1, 2, 0, 0, 0),
    (11, 5, 10, 3, 0, 0, 0),
    (12, 6, 1, 2, 0, 0, 0),
    (13, 7, 10, 13, 0, 0, 0),
    (14, 8, 0, 0, 0, 0, 0),
    (15, 9, 7, 0, 0, 0, 0),
    (16, 10, 10, 0, 0, 0, 0),
    (17, 11, 13, 0, 0, 0, 0),
    (18, 12, 1, 0, 0, 0, 0),
    (19, 13, 15, 0, 0, 0, 0),
    (20, 14, 0, 0, 0, 0, 16),
    (21, 14, 0, 0, 0, 0, -16),
    (22, 15, 0, 0, 0, 0, 32),
    (23, 16, 0, 0, 0, 0, -32),
    (24, 17, 0, 0, 0, 0, 100),
    (25, 18, 0, 0, 0, 0, 0),
    (26, 18, 0, 7, 0, 0, 0),
    (27, 19, 0, 7, 0, 0, 0),
    (28, 19, 0, 13, 0, 0, 0),
    (29, 20, 8, 0, 0, 0, 0),
    (30, 21, 0, 0, 48, 0, 0),
    (31, 22, 0, 0, 48, 0, 0),
    (32, 23, 0, 0, 0, 0, 0),
    (33, 24, 0, 1, 0, 0, 0),
    (34, 24, 0, 13, 0, 0, 0),
    (35, 25, 0, 7, 0, 24, 0),
    (36, 25, 0, 13, 0, 256, 0),
    (37, 26, 7, 0, 0, 24, 0),
    (38, 26, 13, 0, 0, 256, 0),
    (39, 27, 0, 0, 0, 0, 0),
    (40, 28, 0, 7, 0, 16, 0),
    (45, 28, 13, 10, 0, 128, 0),
    (46, 29, 7, 13, 0, 127, 0),
    (47, 29, 10, 13, 0, 256, 0),
    (48, 28, 0, 16, 0, 0, 0),
    (49, 29, 7, 0, 0, -1, 0),
    (50, 30, 0, 0, 0, 0, 0),
    (41, 99, 0, 0, 0, 0, 0),
    (42, 0, 16, 0, 0, 0, 0),
    (43, 25, 0, 7, 0, -1, 0),
    (44, 21, 0, 0, -1, 0, 0),
]


def rex(w: int, r: int, b: int) -> int:
    return 0x40 | (8 if w else 0) | (4 if r >= 8 else 0) | (1 if b >= 8 else 0)


def modrm(mod: int, reg: int, rm: int) -> int:
    return (mod << 6) | ((reg & 7) << 3) | (rm & 7)


def u32(v: int) -> bytes:
    return (v & 0xFFFFFFFF).to_bytes(4, "little")


def u64(v: int) -> bytes:
    return (v & 0xFFFFFFFFFFFFFFFF).to_bytes(8, "little")


def ref_bytes(case) -> tuple[int, bytes]:
    _, op, d, s, imm, off, lbl = case
    def ph(v):
        return HW.get(v, None)
    if op == 0:
        hd, hs = ph(d), ph(s)
        if hd is None or hs is None:
            return 0, b""
        return 1, bytes([rex(1, hs, hd), 0x89, modrm(3, hs, hd)])
    if op == 1:
        hd = ph(d)
        if hd is None:
            return 0, b""
        return 1, bytes([rex(1, 0, hd), 0xB8 + (hd & 7)]) + u64(imm)
    if op in (2, 3):
        h = ph(d if op == 2 else s)
        if h is None:
            return 0, b""
        if -127 <= off <= 128:
            return 1, bytes([rex(1, h if op == 2 else h, 5),
                             0x8B if op == 2 else 0x89,
                             modrm(1, h, 5), (-off) & 0xFF])
        return 1, bytes([rex(1, h, 5), 0x8B if op == 2 else 0x89,
                         modrm(2, h, 5)]) + u32(-off)
    if op in (4, 5, 6, 7):
        hd, hs = ph(d), ph(s)
        if hd is None or hs is None:
            return 0, b""
        if op == 6:
            # imul r64, r/m64: reg=dest, rm=src (unlike add/sub)
            return 1, bytes([rex(1, hd, hs), 0x0F, 0xAF, modrm(3, hd, hs)])
        opcode = {4: (0x01,), 5: (0x29,), 7: (0x39,)}[op]
        return 1, bytes([rex(1, hs, hd), *opcode, modrm(3, hs, hd)])
    if 8 <= op <= 13:
        hd = ph(d)
        if hd is None:
            return 0, b""
        cc = {8: 0x94, 9: 0x95, 10: 0x9C, 11: 0x9E, 12: 0x9F, 13: 0x9D}[op]
        return 1, bytes([0x0F, cc, 0xC0, rex(1, hd, 0), 0x0F, 0xB6, modrm(3, hd, 0)])
    if op == 14:
        return 1, bytes([0xE9]) + u32(lbl)
    if op == 15:
        return 1, bytes([0x0F, 0x84]) + u32(lbl)
    if op == 16:
        return 1, bytes([0x0F, 0x85]) + u32(lbl)
    if op == 17:
        return 1, bytes([0xE8]) + u32(lbl)
    if op == 18:
        hs = ph(s)
        if hs is None:
            return 0, b""
        if s == 0:
            return 1, b"\xC3"
        return 1, bytes([rex(1, hs, 0), 0x89, modrm(3, hs, 0), 0xC3])
    if op == 19:
        hs = ph(s)
        if hs is None:
            return 0, b""
        return (1, bytes([0x41, 0x50 + (hs & 7)])) if hs >= 8 else (1, bytes([0x50 + hs]))
    if op == 20:
        hd = ph(d)
        if hd is None:
            return 0, b""
        return (1, bytes([0x41, 0x58 + (hd & 7)])) if hd >= 8 else (1, bytes([0x58 + hd]))
    if op == 21:
        if imm < 0:
            return 0, b""
        return 1, bytes([0x48, 0x81, 0xEC]) + u32(imm)
    if op == 22:
        if imm < 0:
            return 0, b""
        return 1, bytes([0x48, 0x81, 0xC4]) + u32(imm)
    if op == 23:
        return 1, bytes([0x48, 0x99])
    if op == 24:
        hs = ph(s)
        if hs is None:
            return 0, b""
        return 1, bytes([rex(1, 7, hs), 0xF7, modrm(3, 7, hs)])
    if op in (25, 26):
        h = ph(s if op == 25 else d)
        if h is None or off < 0:
            return 0, b""
        if off <= 127:
            return 1, bytes([rex(1, h, 4), 0x89 if op == 25 else 0x8B,
                             modrm(1, h, 4), 0x24, off & 0xFF])
        return 1, bytes([rex(1, h, 4), 0x89 if op == 25 else 0x8B,
                         modrm(2, h, 4), 0x24]) + u32(off)
    if op == 27:
        return 1, bytes([0x48, 0x89, 0xE5])
    if op in (28, 29):
        reg_field = ph(d if op == 28 else s)
        base_hw = ph(s if op == 28 else d)
        if reg_field is None or base_hw is None or off < 0:
            return 0, b""
        rex_b = rex(1, reg_field, base_hw)
        sib = b"$" if (base_hw & 7) == 4 else b""
        if off <= 127:
            return 1, bytes([rex_b, 0x8B if op == 28 else 0x89,
                             modrm(1, reg_field, base_hw)]) + sib + bytes([off])
        return 1, bytes([rex_b, 0x8B if op == 28 else 0x89,
                         modrm(2, reg_field, base_hw)]) + sib + u32(off)
    return 0, b""


def build_probe() -> str:
    src = EMITTER.read_text(encoding="utf-8")
    lib = src[: src.index("# -------------------------------------------------------------------------\n# Verification Entry Point")]
    calls = "\n".join(
        f"    set out to case(out, {c[0]}, {c[1]}, {c[2]}, {c[3]}, {c[4]}, {c[5]}, {c[6]})"
        for c in CASES
    )
    driver = f'''
to path_out -> returns List of Int:
    return List of Int [118, 101, 114, 105, 102, 105, 99, 97, 116, 105, 111, 110, 47, 112, 117, 114, 101, 95, 98, 97, 99, 107, 101, 110, 100, 47, 119, 111, 114, 107, 47, 101, 110, 99, 111, 100, 101, 114, 95, 98, 121, 116, 101, 115, 46, 116, 120, 116, 0]

to appn with out as List of Int, n as Int -> returns List of Int:
    if n == 0:
        return host_buf_push(out, 48)
    let mutable b be out
    let mutable x be n
    if x < 0:
        set b to host_buf_push(b, 45)
        set x to 0 - x
    let t0 be host_buf_new()
    let mutable t be t0
    for k from 0 to 30:
        if x > 0:
            let d be x - (x / 10) * 10
            set t to host_buf_push(t, d + 48)
            set x to x / 10
    let ln be host_buf_len(t)
    let last be ln - 1
    for k from 0 to ln:
        set b to host_buf_push(b, host_buf_get(t, last - k))
    return b

to ibyte with e as EncodedInst, k as Int -> returns Int:
    if k == 0:
        return e.b0
    if k == 1:
        return e.b1
    if k == 2:
        return e.b2
    if k == 3:
        return e.b3
    if k == 4:
        return e.b4
    if k == 5:
        return e.b5
    if k == 6:
        return e.b6
    if k == 7:
        return e.b7
    if k == 8:
        return e.b8
    if k == 9:
        return e.b9
    return 0

to case with out as List of Int, id as Int, op as Int, d as Int, s as Int, imm as Int, off as Int, lbl as Int -> returns List of Int:
    let mutable o be appn(out, id)
    set o to host_buf_push(o, 32)
    let mi be make_machine_inst(id, op, d, s, imm, off, lbl, 0, 0)
    let ei as EncodedInst be encode_machine_inst(mi)
    set o to appn(o, ei.is_valid)
    set o to host_buf_push(o, 32)
    set o to appn(o, ei.len)
    set o to host_buf_push(o, 32)
    for k from 0 to ei.len:
        let v be ibyte(ei, k)
        set o to appn(o, v)
        set o to host_buf_push(o, 32)
    set o to host_buf_push(o, 10)
    return o

to start application with permission to write files -> returns Int:
    let mutable out be host_buf_new()
{calls}
    return host_write_file(path_out(), out)
'''
    return lib + driver


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    PROBE.write_text(build_probe(), encoding="utf-8")
    p = subprocess.run([str(SJM), "run", str(PROBE)], cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    if p.returncode != 0:
        print("FAIL: probe run", p.stdout[-500:], p.stderr[-500:])
        return 2
    lines = [ln.split() for ln in OUT.read_text(encoding="utf-8").splitlines() if ln.strip()]
    actual = {}
    for parts in lines:
        aid, valid, length = int(parts[0]), int(parts[1]), int(parts[2])
        actual[aid] = (valid, bytes(int(x) for x in parts[3:]))
    results = []
    ok = True
    for case in CASES:
        aid = case[0]
        ev, eb = ref_bytes(case)
        av, ab = actual.get(aid, (None, b""))
        passed = av == ev and ab == eb
        ok = ok and passed
        results.append({"id": aid, "opcode": case[1], "expected_valid": ev,
                        "actual_valid": av, "expected_hex": eb.hex(), "actual_hex": ab.hex(),
                        "ok": passed})
        if not passed:
            print("FAIL case", aid, "expected", eb.hex(), "actual", ab.hex())
    EVIDENCE.write_text(json.dumps({
        "schema": "sajimora-encoder-bytes-v1",
        "cases": len(CASES),
        "results": results,
        "all_pass": ok,
    }, indent=2), encoding="utf-8")
    print(f"encoder byte cases: {sum(1 for r in results if r['ok'])}/{len(results)}")
    print("STATUS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
