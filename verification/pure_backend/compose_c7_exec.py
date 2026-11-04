#!/usr/bin/env python3
"""Compose c7_exec.sjm from the Component 7 library and its executor driver.

Revision 3 has no imports, so the executor stage is a single source file. This
script keeps that file in lock-step with the two authoritative modules:
  - sjm-core/codegen/pure_regalloc.sjm    (library part, before the self-tests)
  - sjm-core/codegen/pure_x86_emitter.sjm (library part, before its self-tests)
  - sjm-core/frontend/c7_exec_driver.sjm  (IR reader, runner, encoder driver)
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGALLOC = ROOT / "sjm-core" / "codegen" / "pure_regalloc.sjm"
EMITTER = ROOT / "sjm-core" / "codegen" / "pure_x86_emitter.sjm"
DRIVER = ROOT / "sjm-core" / "frontend" / "c7_exec_driver.sjm"
OUT = ROOT / "sjm-core" / "frontend" / "c7_exec.sjm"

REG_CUT = "# -------------------------------------------------------------------------\n# Executable test programs"
EMIT_CUT = "# -------------------------------------------------------------------------\n# Verification Entry Point"
DRIVER_MARK = "# =========================================================================\n# Component 7 executor:"


def main() -> int:
    reg = REGALLOC.read_text(encoding="utf-8")
    emit = EMITTER.read_text(encoding="utf-8")
    if DRIVER.exists():
        driver = DRIVER.read_text(encoding="utf-8")
    else:
        current = OUT.read_text(encoding="utf-8")
        driver = current[current.index(DRIVER_MARK):]
        DRIVER.write_text(driver, encoding="utf-8")
    reg_lib = reg[: reg.index(REG_CUT)]
    emit_lib = emit[: emit.index(EMIT_CUT)]
    OUT.write_text(reg_lib + emit_lib + driver, encoding="utf-8")
    print(f"composed {OUT.relative_to(ROOT)}: {len(reg_lib)} + {len(emit_lib)} + {len(driver)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
