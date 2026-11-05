#!/usr/bin/env python3
"""Compose c7_native.sjm from the Component 7 library and native driver."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGALLOC = ROOT / "sjm-core" / "codegen" / "pure_regalloc.sjm"
EMITTER = ROOT / "sjm-core" / "codegen" / "pure_x86_emitter.sjm"
DRIVER = ROOT / "sjm-core" / "frontend" / "c7_native_driver.sjm"
OUT = ROOT / "sjm-core" / "frontend" / "c7_native.sjm"

REG_CUT = "# -------------------------------------------------------------------------\n# Executable test programs"
EMIT_CUT = "# -------------------------------------------------------------------------\n# Verification Entry Point"


def main() -> int:
    reg = REGALLOC.read_text(encoding="utf-8")
    emit = EMITTER.read_text(encoding="utf-8")
    driver = DRIVER.read_text(encoding="utf-8")
    reg_lib = reg[: reg.index(REG_CUT)]
    emit_lib = emit[: emit.index(EMIT_CUT)]
    OUT.write_text(reg_lib + emit_lib + driver, encoding="utf-8")
    print(f"composed {OUT.relative_to(ROOT)}: {len(reg_lib)} + {len(emit_lib)} + {len(driver)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
