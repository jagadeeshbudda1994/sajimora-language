#!/usr/bin/env python3
"""Native runtime foundation tests: bump arena, record/list helpers, PE sections.

Pipeline exercised (all from this worktree):
  compose_c7_native.py -> c7_native.exe (Stage 0 bootstrap host builds the
  .sjm stage) -> hand-built c7ir.txt -> native.exe -> separate OS process.

The probes never go through c7_lower: they hand-write Component 7 IR whose call
targets are the reserved negative runtime IDs.  Expected results are encoded in
the probe's exit status, and the PE/.data/.bss/stub bytes are validated
independently.

Probe expectations:
  list       0   (13 checks: new/push x6 across the 4->8 growth, len, get,
                  OOB get, negative get, set, OOB/negative/null set, stable
                  handle)
  record     0   (9 checks: non-null/distinct/16-aligned handles, 3-field
                  allocation is 32 bytes, empty record reserves 16 bytes,
                  cursor monotonic)
  user_mix   1   (user function called from entry calls rt_buf_len on a
                  freshly built list)
  exhaust    134 (arena limit check -> ExitProcess(134), fail closed)
  legacy_if  7   (pre-existing scalar/control-flow IR unchanged)
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SJM = Path(os.environ.get("SJM", r"E:\sajimora\target\debug\sjm.exe"))
STAGE_SRC = ROOT / "sjm-core" / "frontend" / "c7_native.sjm"
STAGE_EXE = ROOT / "target" / "frontend" / "c7_native.exe"
WORK = ROOT / "verification" / "pure_backend" / "work"  # driver-visible path
ARTIFACTS = ROOT / "target" / "native-runtime"
DUMPBIN = Path(
    r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools"
    r"\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\dumpbin.exe"
)
sys.path.insert(0, str(ROOT / "verification" / "pure_backend"))
import inspect_pe  # noqa: E402

ARENA_SIZE = 0x8000000
IMAGE_BASE = 0x140000000

# Reserved callee-ID namespace (must match c7_native_driver.sjm).
RT_REC_ALLOC = -1001
RT_BUF_NEW = -1002
RT_BUF_PUSH = -1003
RT_BUF_LEN = -1004
RT_BUF_GET = -1005
RT_BUF_SET = -1006

# Stub-blob layout (bytes appended after user functions, before the 26-byte
# entry stub).  Offsets are asserted by the driver's build_rt().
STUB_OFFSETS = {
    "arena_take": 0,
    "rt_rec_alloc": 52,
    "rt_buf_new": 105,
    "rt_buf_push": 177,
    "rt_buf_len": 334,
    "rt_buf_get": 347,
    "rt_buf_set": 377,
}
STUB_BYTES = 412
ENTRY_STUB_BYTES = 26
# The six RIP-relative fields patched after section layout, plus their targets.
# 3 cursor load, 10 limit load, 28 cursor store, 100/172/329 abort IAT calls.
STUB_DISPATCH_FIELDS = {3: "cursor", 10: "limit", 28: "cursor", 100: "iat", 172: "iat", 329: "iat"}
STUB_REFERENCE = bytes.fromhex(
    "488b15000000004c8b05000000004c8bca4c03c84d3bc877184c890d00000000488bc2"
    "49bb00000040010000004903c3c333c0c3488bc148c1e0034883f8087305b808000000"
    "4883c00f4883e0f0e8adffffff4885c07401c3b9860000004883ec28ff1500000000cc"
    "b820000000e88dffffff4885c07429488bc8b820000000e87bffffff4885c074174889"
    "0148c741080000000048c7411004000000488bc1c3b9860000004883ec28ff15000000"
    "00cc4883ec1048890c2448895424084885c9747b488b4108488b5110483bc27553488b"
    "c248d1e04883f8047305b8040000004c8bd048c1e003e813ffffff4885c0744c4c8bd8"
    "488b0c24488b51084c8b014533c94c3bca730d4b8b04c84b8904cb49ffc1ebee488b0c"
    "244c89194c895110488bc24c8b19488b542408498914c348ffc048894108488bc14883"
    "c410c3b9860000004883ec28ff1500000000cc4885c97405488b4108c333c0c34885c9"
    "74164885d27811488b4108483bd07308488b09488b04d1c333c0c333c04885c9741648"
    "85d278114c8b4908493bd17308488b094c8904d1c3b801000000c3"
)


class IrBuilder:
    """Minimal Component 7 IR writer: 15 integers per instruction.

    `op d s1 s2 imm a3 a4 a5 a6 callee a7 a8 a9 a10 a11`: the trailing five
    slots carry call arguments 7..11 and are zero for everything else.
    """

    def __init__(self) -> None:
        self.insts: list[tuple[int, ...]] = []

    @staticmethod
    def _pad(row: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(row) + (0,) * (15 - len(row))

    def const(self, d: int, value: int) -> int:
        self.insts.append(self._pad((0, d, 0, 0, value, 0, 0, 0, 0, 0)))
        return d

    def call_rt(self, d: int, callee: int, *args: int) -> int:
        slots = list(args) + [-1] * (6 - len(args))
        self.insts.append(self._pad((14, d, slots[0], slots[1], len(args), *slots[2:], callee)))
        return d

    def binop(self, op: int, d: int, s1: int, s2: int) -> int:
        self.insts.append(self._pad((op, d, s1, s2, 0, 0, 0, 0, 0, 0)))
        return d

    def ret(self, v: int) -> None:
        self.insts.append(self._pad((15, 0, v, 0, 0, 0, 0, 0, 0, 0)))

    def function(self, vregs: int, params: list[int] | None = None) -> str:
        params = params or []
        lines = [f"{len(params)} {vregs} {len(self.insts)} 1"]
        lines += [str(p) for p in params]
        lines += [" ".join(str(x) for x in t) for t in self.insts]
        lines.append(f"0 {len(self.insts)} -1 -1")
        return "\n".join(lines) + "\n"


def ir_module(*functions: str) -> str:
    return f"{len(functions)}\n" + "".join(functions)


def probe_list() -> str:
    b = IrBuilder()
    n = [0]

    def nv() -> int:
        v = n[0]
        n[0] += 1
        return v

    consts = {}
    for value in (0, 1, 2, 3, 5, 6, 99, -1):
        consts[value] = b.const(nv(), value)
    handle = b.call_rt(nv(), RT_BUF_NEW)
    current = handle
    for value in (1, 2, 3, 1, 1, 6):  # 6 pushes cross the cap-4 -> cap-8 boundary
        current = b.call_rt(nv(), RT_BUF_PUSH, current, consts[value])
    length = b.call_rt(nv(), RT_BUF_LEN, current)
    got = {}
    for index in (0, 3, 5, 6, -1):  # 6 and -1 are out of range
        got[index] = b.call_rt(nv(), RT_BUF_GET, current, consts[index])
    null_len = b.call_rt(nv(), RT_BUF_LEN, consts[0])
    set_ok = b.call_rt(nv(), RT_BUF_SET, current, consts[2], consts[99])
    got_after_set = b.call_rt(nv(), RT_BUF_GET, current, consts[2])
    set_high = b.call_rt(nv(), RT_BUF_SET, current, consts[6], consts[1])
    set_neg = b.call_rt(nv(), RT_BUF_SET, current, consts[-1], consts[1])
    set_null = b.call_rt(nv(), RT_BUF_SET, consts[0], consts[0], consts[1])
    checks = [
        (current, handle),  # push returns the same handle
        (length, consts[6]),
        (got[0], consts[1]),
        (got[3], consts[1]),
        (got[5], consts[6]),
        (got[6], consts[0]),
        (got[-1], consts[0]),
        (null_len, consts[0]),
        (set_ok, consts[0]),
        (got_after_set, consts[99]),
        (set_high, consts[1]),
        (set_neg, consts[1]),
        (set_null, consts[1]),
    ]
    total = None
    for a, c in checks:
        eq = b.binop(6, nv(), a, c)
        if total is None:
            total = eq
        else:
            total = b.binop(2, nv(), total, eq)
    base = b.const(nv(), len(checks))
    b.ret(b.binop(3, nv(), base, total))
    return ir_module(b.function(n[0]))


def probe_record() -> str:
    b = IrBuilder()
    n = [0]

    def nv() -> int:
        v = n[0]
        n[0] += 1
        return v

    consts = {value: b.const(nv(), value) for value in (0, 3, 16, 32)}
    h1 = b.call_rt(nv(), RT_REC_ALLOC, consts[3])  # 3 fields -> 24 -> 32 bytes
    h2 = b.call_rt(nv(), RT_REC_ALLOC, consts[0])  # empty -> 8 -> 16 bytes
    h3 = b.call_rt(nv(), RT_REC_ALLOC, consts[0])
    pad = b.const(nv(), 9)
    checks = [
        b.binop(7, nv(), h1, consts[0]),  # non-null
        b.binop(7, nv(), h2, consts[0]),
        b.binop(7, nv(), h1, h2),  # distinct
        b.binop(7, nv(), h2, h3),
    ]
    for hp in (h1, h2):  # pointer % 16 == 0: (p/16*16) == p
        q = b.binop(5, nv(), hp, consts[16])
        r = b.binop(4, nv(), q, consts[16])
        checks.append(b.binop(6, nv(), r, hp))
    checks.append(b.binop(6, nv(), b.binop(3, nv(), h2, h1), consts[32]))
    checks.append(b.binop(6, nv(), b.binop(3, nv(), h3, h2), consts[16]))
    checks.append(b.binop(10, nv(), h2, h1))  # cursor monotonic
    total = None
    for eq in checks:
        if total is None:
            total = eq
        else:
            total = b.binop(2, nv(), total, eq)
    b.ret(b.binop(3, nv(), pad, total))
    return ir_module(b.function(n[0]))


def probe_user_mix() -> str:
    # f0(h) = rt_buf_len(h);  f1 (entry) builds a 1-element list and calls f0.
    callee = IrBuilder()
    callee.call_rt(1, RT_BUF_LEN, 0)
    callee.ret(1)
    caller = IrBuilder()
    seven = caller.const(0, 7)
    h = caller.call_rt(1, RT_BUF_NEW)
    h2 = caller.call_rt(2, RT_BUF_PUSH, h, seven)
    caller.insts.append(caller._pad((14, 3, h2, -1, 1, -1, -1, -1, -1, 0)))
    caller.ret(3)
    return f"2\n{callee.function(2, [0])}{caller.function(4)}"


def probe_exhaust() -> str:
    b = IrBuilder()
    b.const(0, 17000000)  # 136 MB of 8-byte fields: past the 128 MiB arena
    b.call_rt(1, RT_REC_ALLOC, 0)
    b.const(2, 0)
    b.ret(2)
    return ir_module(b.function(3))


LEGACY_IF_IR = """1
0 5 9 4
0 0 0 0 1 0 0 0 0 0 0 0 0 0 0
0 1 0 0 1 0 0 0 0 0 0 0 0 0 0
6 2 0 1 0 0 0 0 0 0 0 0 0 0 0
13 0 2 0 1 2 0 0 0 0 0 0 0 0 0
0 3 0 0 7 0 0 0 0 0 0 0 0 0 0
15 0 3 0 0 0 0 0 0 0 0 0 0 0 0
12 0 0 0 3 0 0 0 0 0 0 0 0 0 0
0 4 0 0 0 0 0 0 0 0 0 0 0 0 0
15 0 4 0 0 0 0 0 0 0 0 0 0 0 0
0 4 1 2
4 2 -1 -1
6 1 3 -1
7 2 -1 -1
"""


def run(cmd: list[str], timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run([str(c) for c in cmd], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=timeout)


def build_stage() -> tuple[bool, str]:
    compose = run([sys.executable, "verification/pure_backend/compose_c7_native.py"])
    if compose.returncode != 0:
        return False, f"compose failed: {compose.stdout}{compose.stderr}"
    STAGE_EXE.parent.mkdir(parents=True, exist_ok=True)
    build = run([SJM, "build", STAGE_SRC, "--output", STAGE_EXE, "--target", "standalone"])
    text = (build.stdout or "") + (build.stderr or "")
    if build.returncode != 0 or "via native Cranelift backend" not in text:
        return False, f"stage build failed: {text[-400:]}"
    return True, text.strip().splitlines()[-1]


def status_line() -> int | None:
    try:
        parts = (WORK / "native_diag.txt").read_text(encoding="utf-8").split()
        return int(parts[1]) if parts and parts[0] == "STATUS" else None
    except OSError:
        return None


def meta_line() -> list[int]:
    lines = (WORK / "native_meta.txt").read_text(encoding="utf-8").splitlines()
    return [int(x) for x in lines[1].split()]


def compile_probe(name: str, ir: str) -> dict:
    (WORK / "c7ir.txt").write_text(ir, encoding="utf-8")
    for stale in ("native.exe", "native_diag.txt", "native_meta.txt"):
        path = WORK / stale
        if path.exists():
            path.unlink()
    compiled = run([STAGE_EXE], timeout=120)
    exe = WORK / "native.exe"
    diag = status_line()
    if compiled.returncode != 0 or diag != 0 or not exe.exists():
        return {"name": name, "ok": False, "compile_exit": compiled.returncode,
                "diag": diag, "error": ((compiled.stdout or "") + (compiled.stderr or ""))[-300:]}
    dest = ARTIFACTS / f"{name}.exe"
    shutil.copyfile(exe, dest)
    return {"name": name, "ok": True, "compile_exit": compiled.returncode, "diag": diag,
            "exe": dest, "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
            "size": dest.stat().st_size, "meta": meta_line()}


def run_probe(exe: Path) -> int:
    return subprocess.run([str(exe)], cwd=str(ROOT), capture_output=True, timeout=120).returncode


def check_pe(artifact: Path) -> dict:
    result = {"ok": False, "errors": []}
    try:
        info = inspect_pe.validate(artifact)
    except Exception as exc:  # noqa: BLE001 - report as evidence
        result["errors"].append(f"inspect_pe: {exc}")
        return result
    raw = artifact.read_bytes()
    sections = {s["name"]: s for s in info["sections"]}
    result["sections"] = info["sections"]
    result["size_image"] = info["size_image"]
    result["entry_rva"] = info["entry_rva"]
    result["imports"] = info["imports"]
    errors = result["errors"]
    if list(sections) != [".text", ".idata", ".data", ".bss"]:
        errors.append(f"sections: {list(sections)}")
    data = sections.get(".data")
    bss = sections.get(".bss")
    idata = sections.get(".idata")
    if data and idata:
        expected_data_va = (idata["virtual_address"] + idata["virtual_size"] + 0xFFF) & ~0xFFF
        if data["virtual_address"] != expected_data_va:
            errors.append("data VA not aligned after idata")
        if data["virtual_size"] != 16 or data["raw_size"] != 512:
            errors.append(".data size")
        if data["characteristics"] != 0xC0000040:
            errors.append(f".data characteristics {data['characteristics']:#x}")
        arena_rva = (data["virtual_address"] + 16 + 0xFFF) & ~0xFFF
        off = data["raw_pointer"]
        cursor, limit = struct.unpack_from("<QQ", raw, off)
        result["arena_rva"] = arena_rva
        result["cursor"] = cursor
        result["limit"] = limit
        if cursor != arena_rva:
            errors.append(f".data cursor {cursor:#x} != arena RVA {arena_rva:#x}")
        if limit != arena_rva + ARENA_SIZE:
            errors.append(f".data limit {limit:#x}")
        if any(raw[off + 16: off + 512]):
            errors.append(".data padding not zero")
        if bss:
            if bss["virtual_address"] != arena_rva:
                errors.append(".bss VA is not the arena RVA")
            if bss["virtual_size"] != ARENA_SIZE:
                errors.append(".bss virtual size")
            if bss["raw_size"] != 0:
                errors.append(".bss raw size is not zero")
            if bss["raw_pointer"] != len(raw):
                errors.append(".bss raw pointer is not EOF")
            if bss["characteristics"] != 0xC0000080:
                errors.append(f".bss characteristics {bss['characteristics']:#x}")
            if info["size_image"] != arena_rva + ARENA_SIZE:
                errors.append("SizeOfImage")
    coff = struct.unpack_from("<I", raw, 0x3C)[0] + 4
    nsec = struct.unpack_from("<H", raw, coff + 2)[0]
    opt = coff + 20
    size_uninit = struct.unpack_from("<I", raw, opt + 12)[0]
    if nsec != 4:
        errors.append(f"NumberOfSections {nsec}")
    if size_uninit != ARENA_SIZE:
        errors.append(f"SizeOfUninitializedData {size_uninit:#x}")
    dlls = [i["dll"].lower() for i in info["imports"]]
    funcs = [f["name"] for i in info["imports"] for f in i["functions"] if isinstance(f, dict)]
    if dlls != ["kernel32.dll"] or funcs != ["ExitProcess"]:
        errors.append(f"imports {dlls} {funcs}")
    result["ok"] = not errors
    return result


def check_stub_bytes(artifact: Path, meta: list[int]) -> dict:
    """Byte-exact check of the runtime stubs plus the patched displacements."""
    result = {"ok": False, "errors": [], "offsets": STUB_OFFSETS, "bytes": STUB_BYTES}
    raw = artifact.read_bytes()
    text_len, rt_base_rva, data_rva, arena_rva = meta[1], meta[7], meta[8], meta[9]
    rt_base = rt_base_rva - 0x1000
    idata_rva = meta[3]
    iat_rva = idata_rva + 56
    errors = result["errors"]
    if text_len != rt_base + STUB_BYTES + ENTRY_STUB_BYTES:
        errors.append(f"text_len {text_len} != rt_base {rt_base} + {STUB_BYTES} + {ENTRY_STUB_BYTES}")
    actual = raw[512 + rt_base: 512 + rt_base + STUB_BYTES]
    if len(actual) != STUB_BYTES:
        errors.append("truncated .text")
        return result
    for index in range(STUB_BYTES):
        if any(field <= index < field + 4 for field in STUB_DISPATCH_FIELDS):
            continue
        if actual[index] != STUB_REFERENCE[index]:
            errors.append(f"stub byte {index}: {actual[index]:02x} != {STUB_REFERENCE[index]:02x}")
            break
    targets = {"cursor": data_rva, "limit": data_rva + 8, "iat": iat_rva}
    for field, kind in STUB_DISPATCH_FIELDS.items():
        disp = struct.unpack_from("<i", actual, field)[0]
        expected = targets[kind] - (0x1000 + rt_base + field + 4)
        if disp != expected:
            errors.append(f"disp at {field} ({kind}) {disp} != {expected}")
    if 0x1000 + rt_base != meta[7]:
        errors.append("rt_base metadata mismatch")
    result["rt_base_rva"] = meta[7]
    result["arena_rva"] = arena_rva
    result["data_rva"] = data_rva
    result["iat_rva"] = iat_rva
    result["ok"] = not errors
    return result


def check_dumpbin(artifact: Path) -> dict:
    if not DUMPBIN.exists():
        return {"available": False, "ok": None}
    headers = run([DUMPBIN, "-headers", artifact], timeout=120)
    htext = (headers.stdout or "") + (headers.stderr or "")
    imports = run([DUMPBIN, "-imports", artifact], timeout=120)
    itext = (imports.stdout or "") + (imports.stderr or "")
    ok = (headers.returncode == 0 and "8664 machine (x64)" in htext
          and "20B magic # (PE32+)" in htext and f"{ARENA_SIZE:X} .bss" in htext
          and ".data" in htext and ".idata" in htext and ".text" in htext
          and imports.returncode == 0 and "kernel32.dll" in itext and "ExitProcess" in itext)
    return {"available": True, "ok": ok}


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    if not SJM.exists():
        print(f"FAIL: host compiler not found: {SJM}")
        return 2
    ok, detail = build_stage()
    print(f"build c7_native.sjm: {'PASS' if ok else 'FAIL'} ({detail})")
    if not ok:
        return 2

    probes = [
        ("list", probe_list(), 0),
        ("record", probe_record(), 0),
        ("user_mix", probe_user_mix(), 1),
        ("exhaust", probe_exhaust(), 134),
        ("legacy_if", LEGACY_IF_IR, 7),
    ]
    results = []
    failures = 0
    for name, ir, expected in probes:
        entry = compile_probe(name, ir)
        if entry["ok"]:
            entry["exit"] = run_probe(entry["exe"])
            entry["expected"] = expected
            entry["ok"] = entry["exit"] == expected
        entry["name"] = name
        results.append(entry)
        failures += 0 if entry["ok"] else 1
        print(f"probe {name}: {'PASS' if entry['ok'] else 'FAIL'} "
              f"(compile_exit={entry.get('compile_exit')}, diag={entry.get('diag')}, "
              f"exit={entry.get('exit')}, expected={expected})")

    pe = check_pe(ARTIFACTS / "list.exe")
    print(f"PE sections (.text/.idata/.data/.bss, .bss zero-raw 128 MiB): "
          f"{'PASS' if pe['ok'] else 'FAIL'}")
    for err in pe["errors"]:
        print("  PE:", err)
    failures += 0 if pe["ok"] else 1

    stub = check_stub_bytes(ARTIFACTS / "list.exe", results[0].get("meta", [0] * 10))
    print(f"runtime stubs byte-exact ({STUB_BYTES} bytes, 6 patched displacements): "
          f"{'PASS' if stub['ok'] else 'FAIL'}")
    for err in stub["errors"]:
        print("  stub:", err)
    failures += 0 if stub["ok"] else 1

    dbin = check_dumpbin(ARTIFACTS / "list.exe")
    if dbin["available"]:
        print(f"dumpbin headers/imports: {'PASS' if dbin['ok'] else 'FAIL'}")
        failures += 0 if dbin["ok"] else 1
    else:
        print("dumpbin headers/imports: SKIPPED (dumpbin not found)")

    first = compile_probe("determinism_a", probe_list())
    second = compile_probe("determinism_b", probe_list())
    deterministic = (first.get("ok") and second.get("ok")
                     and first["sha256"] == second["sha256"])
    print(f"deterministic rebuild: {'PASS' if deterministic else 'FAIL'}")
    failures += 0 if deterministic else 1

    summary = {
        "schema": "sajimora-native-runtime-v1",
        "host_compiler": str(SJM),
        "stage_exe_sha256": hashlib.sha256(STAGE_EXE.read_bytes()).hexdigest(),
        "reserved_ids": {
            "rt_rec_alloc": RT_REC_ALLOC, "rt_buf_new": RT_BUF_NEW,
            "rt_buf_push": RT_BUF_PUSH, "rt_buf_len": RT_BUF_LEN,
            "rt_buf_get": RT_BUF_GET, "rt_buf_set": RT_BUF_SET,
        },
        "stub_layout": {
            "offsets": STUB_OFFSETS, "total_bytes": STUB_BYTES,
            "entry_stub_bytes": ENTRY_STUB_BYTES,
            "patched_disp_fields": STUB_DISPATCH_FIELDS,
        },
        "results": [
            {k: (str(v) if isinstance(v, Path) else v)
             for k, v in r.items() if k not in ("meta",)}
            for r in results
        ],
        "pe": {k: pe[k] for k in ("ok", "errors", "sections", "size_image",
                                  "entry_rva", "arena_rva", "cursor", "limit") if k in pe},
        "stub": {k: stub[k] for k in ("ok", "errors", "rt_base_rva", "data_rva",
                                      "arena_rva", "iat_rva") if k in stub},
        "dumpbin": dbin,
        "deterministic": deterministic,
        "status": "PASS" if failures == 0 else "FAIL",
        "limitations": [
            "Record field load/store (IR ops 17/18, machine ops 28/29) and the "
            "record IR opcode are not part of this milestone; handles are only "
            "allocated and compared.",
            "List lowering (list literals/indexing/host_buf_* call sites) is "
            "another agent's job; this suite calls the runtime by reserved ID.",
            "The arena is never freed and zero-initialization is loader-provided; "
            "zeroing cannot be observed with the current IR opcodes.",
        ],
    }
    (ARTIFACTS / "native-runtime-evidence.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    print(f"artifacts: {ARTIFACTS.relative_to(ROOT)}")
    print("STATUS:", summary["status"])
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
