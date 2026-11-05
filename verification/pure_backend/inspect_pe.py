#!/usr/bin/env python3
"""Independent PE32+ inspector for generated native artifacts.

This parser is intentionally written from the PE/COFF specification and does
not import the Sajimora writer or any Stage 0 code. It validates the DOS/PE/COFF
headers, optional header, section table, entry point, and the complete import
descriptor/ILT/IAT/hint-name/DLL-name chain.
"""
from __future__ import annotations

import hashlib
import struct
import sys
from pathlib import Path


class PeError(RuntimeError):
    pass


def _u16(buf: bytes, off: int) -> int:
    return struct.unpack_from("<H", buf, off)[0]


def _u32(buf: bytes, off: int) -> int:
    return struct.unpack_from("<I", buf, off)[0]


def _u64(buf: bytes, off: int) -> int:
    return struct.unpack_from("<Q", buf, off)[0]


def _cstr(buf: bytes, off: int, limit: int = 256) -> str:
    end = buf.find(b"\0", off)
    if end < 0 or end - off > limit:
        raise PeError("unterminated string")
    return buf[off:end].decode("ascii", errors="strict")


def validate(path: Path) -> dict:
    buf = path.read_bytes()
    if len(buf) < 0x200:
        raise PeError("file shorter than headers")
    if buf[0:2] != b"MZ":
        raise PeError("missing MZ")
    e_lfanew = _u32(buf, 0x3C)
    if e_lfanew + 24 > len(buf) or buf[e_lfanew : e_lfanew + 4] != b"PE\0\0":
        raise PeError("missing PE signature")
    coff = e_lfanew + 4
    machine = _u16(buf, coff)
    nsec = _u16(buf, coff + 2)
    opt_size = _u16(buf, coff + 16)
    characteristics = _u16(buf, coff + 18)
    if machine != 0x8664:
        raise PeError(f"machine {machine:#x} is not x86-64")
    if nsec < 1:
        raise PeError("no sections")
    opt = coff + 20
    if opt + opt_size > len(buf) or opt_size < 240:
        raise PeError("optional header truncated")
    magic = _u16(buf, opt)
    if magic != 0x20B:
        raise PeError(f"optional magic {magic:#x} is not PE32+")
    entry = _u32(buf, opt + 16)
    base_code = _u32(buf, opt + 20)
    image_base = _u64(buf, opt + 24)
    sec_align = _u32(buf, opt + 32)
    file_align = _u32(buf, opt + 36)
    size_image = _u32(buf, opt + 56)
    size_headers = _u32(buf, opt + 60)
    subsystem = _u16(buf, opt + 68)
    dll_chars = _u16(buf, opt + 70)
    ndirs = _u32(buf, opt + 108)
    if ndirs != 16:
        raise PeError("expected 16 data directories")
    if sec_align < 0x200 or file_align < 0x200:
        raise PeError("invalid alignment")
    if sec_align % file_align != 0:
        raise PeError("section alignment is not a multiple of file alignment")
    if subsystem != 3:
        raise PeError("subsystem is not console")
    if size_headers % file_align != 0 or size_headers > len(buf):
        raise PeError("invalid SizeOfHeaders")
    sections = []
    sec_table = opt + opt_size
    for i in range(nsec):
        off = sec_table + i * 40
        if off + 40 > len(buf):
            raise PeError("section table truncated")
        name = buf[off : off + 8].rstrip(b"\0").decode("ascii", errors="strict")
        vsize, vaddr, rawsize, rawptr = struct.unpack_from("<IIII", buf, off + 8)
        chars = _u32(buf, off + 36)
        if rawsize and rawptr + rawsize > len(buf):
            raise PeError(f"section {name} raw data outside file")
        if vaddr + max(vsize, rawsize) > size_image:
            raise PeError(f"section {name} outside image")
        sections.append({
            "name": name, "virtual_size": vsize, "virtual_address": vaddr,
            "raw_size": rawsize, "raw_pointer": rawptr, "characteristics": chars,
        })
    text = next((s for s in sections if s["name"] == ".text"), None)
    idata = next((s for s in sections if s["name"] == ".idata"), None)
    if text is None or idata is None:
        raise PeError("missing .text or .idata")
    if not (text["characteristics"] & 0x20000020) == 0x20000020:
        raise PeError(".text is not executable/readable")
    if not (idata["characteristics"] & 0x40000000):
        raise PeError(".idata is not readable")
    if not (text["virtual_address"] <= entry < text["virtual_address"] + max(text["virtual_size"], text["raw_size"])):
        raise PeError("entry point is outside .text")
    if base_code != text["virtual_address"]:
        raise PeError("BaseOfCode does not match .text")

    def rva_to_off(rva: int) -> int:
        for s in sections:
            span = max(s["virtual_size"], s["raw_size"])
            if s["virtual_address"] <= rva < s["virtual_address"] + span:
                delta = rva - s["virtual_address"]
                if delta >= s["raw_size"]:
                    raise PeError("RVA points outside raw data")
                return s["raw_pointer"] + delta
        raise PeError(f"RVA {rva:#x} is not mapped")

    imp_rva = _u32(buf, opt + 112 + 8)
    imp_size = _u32(buf, opt + 112 + 12)
    if imp_rva == 0 or imp_size < 40:
        raise PeError("missing import directory")
    imp_off = rva_to_off(imp_rva)
    imports = []
    i = 0
    while True:
        d = imp_off + i * 20
        ilt, stamp, chain, name_rva, iat = struct.unpack_from("<IIIII", buf, d)
        if ilt == 0 and name_rva == 0 and iat == 0:
            break
        dll = _cstr(buf, rva_to_off(name_rva))
        names = []
        j = 0
        while True:
            entry_rva = _u64(buf, rva_to_off(ilt + j * 8))
            if entry_rva == 0:
                break
            if entry_rva & 0x8000000000000000:
                names.append(f"ordinal:{entry_rva & 0xffff}")
            else:
                hn = rva_to_off(entry_rva)
                hint = _u16(buf, hn)
                fname = _cstr(buf, hn + 2)
                names.append({"name": fname, "hint": hint})
            j += 1
        imports.append({"dll": dll, "functions": names, "ilt": ilt, "iat": iat})
        i += 1
        if i > 16:
            raise PeError("unterminated import descriptor table")
    if not imports:
        raise PeError("no imports")
    # The first IAT slot must point at the same hint/name entry as the ILT.
    for imp in imports:
        first = _u64(buf, rva_to_off(imp["ilt"]))
        first_thunk = _u64(buf, rva_to_off(imp["iat"]))
        if first != first_thunk:
            raise PeError("IAT/ILT first slot mismatch")
    return {
        "file": path.name,
        "size": len(buf),
        "sha256": hashlib.sha256(buf).hexdigest(),
        "machine": hex(machine),
        "subsystem": subsystem,
        "dll_characteristics": hex(dll_chars),
        "image_base": hex(image_base),
        "entry_rva": entry,
        "size_image": size_image,
        "sections": sections,
        "imports": imports,
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: inspect_pe.py <file.exe>")
        return 2
    try:
        info = validate(Path(argv[1]))
    except (OSError, PeError, struct.error, UnicodeDecodeError) as exc:
        print("INVALID:", exc)
        return 1
    print(json_dumps(info))
    return 0


def json_dumps(obj) -> str:
    import json
    return json.dumps(obj, indent=2)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
