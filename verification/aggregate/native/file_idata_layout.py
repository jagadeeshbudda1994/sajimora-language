#!/usr/bin/env python3
"""Independent layout model for the 6-import .idata section.

The Sajimora PE driver will mirror this layout; this script is the executable
specification and checks the exact RVAs used by the entry stub and the file
stubs. Run: python verification/aggregate/native/file_idata_layout.py
"""
from __future__ import annotations

import struct

IMPORTS = ["ExitProcess", "CreateFileA", "GetFileSizeEx", "ReadFile", "WriteFile", "CloseHandle"]
DLL = b"kernel32.dll\x00"

DIR_TABLE = 2 * 20          # kernel32 descriptor + null
ILT_OFF = DIR_TABLE          # 0x28
IAT_OFF = ILT_OFF + 7 * 8    # 0x60
HINT_OFF = IAT_OFF + 7 * 8   # 0x98


def build(base_rva: int = 0) -> dict:
    hint_offsets = []
    hint = bytearray()
    for name in IMPORTS:
        off = HINT_OFF + len(hint)
        hint_offsets.append(off)
        hint += struct.pack("<H", 0) + name.encode() + b"\x00"
        if len(hint) % 2:
            hint += b"\x00"
    name_rva = HINT_OFF + len(hint)
    hint += DLL
    if len(hint) % 2:
        hint += b"\x00"

    out = bytearray()
    # Import descriptor: OriginalFirstThunk, TimeDateStamp, ForwarderChain,
    # Name, FirstThunk. RVAs are base-relative; add base on emission.
    out += struct.pack("<IIIII", base_rva + ILT_OFF, 0, 0, base_rva + name_rva, base_rva + IAT_OFF)
    out += b"\x00" * 20
    for off in hint_offsets:
        out += struct.pack("<Q", base_rva + off)
    out += struct.pack("<Q", 0)
    for off in hint_offsets:
        out += struct.pack("<Q", base_rva + off)
    out += struct.pack("<Q", 0)
    out += hint

    return {
        "bytes": bytes(out),
        "length": len(out),
        "ilt": base_rva + ILT_OFF,
        "iat": base_rva + IAT_OFF,
        "iat_slots": {name: base_rva + IAT_OFF + i * 8 for i, name in enumerate(IMPORTS)},
        "hint_offsets": hint_offsets,
        "name": base_rva + name_rva,
    }


def main() -> int:
    m = build(0x2000)
    ok = True
    print(f"idata length={m['length']} ilt={m['ilt']:#x} iat={m['iat']:#x} dll={m['name']:#x}")
    for name, rva in m["iat_slots"].items():
        print(f"  IAT {name:14s} {rva:#x}")
    checks = [
        ("size", m["length"], 248),
        ("ilt", m["ilt"], 0x2028),
        ("iat", m["iat"], 0x2060),
        ("exit", m["iat_slots"]["ExitProcess"], 0x2060),
        ("create", m["iat_slots"]["CreateFileA"], 0x2068),
        ("close", m["iat_slots"]["CloseHandle"], 0x2088),
        ("dll", m["name"], 0x20EA),
    ]
    for name, got, want in checks:
        good = got == want
        ok = ok and good
        print(f"  {name}: {got:#x} expected {want:#x} {'OK' if good else 'MISMATCH'}")
    # First descriptor fields must point at ILT, name and IAT.
    oft, _ts, _fc, nm, ft = struct.unpack_from("<IIIII", m["bytes"], 0)
    for label, got, want in (
        ("descriptor.OFT", oft, 0x2028),
        ("descriptor.Name", nm, 0x20EA),
        ("descriptor.FirstThunk", ft, 0x2060),
    ):
        good = got == want
        ok = ok and good
        print(f"  {label}: {got:#x} expected {want:#x} {'OK' if good else 'MISMATCH'}")
    print("STATUS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
