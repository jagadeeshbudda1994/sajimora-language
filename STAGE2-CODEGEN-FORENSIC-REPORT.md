# Stage 2 Codegen Forensic Report

Mission: Stage 2 codegen corruption elimination.
Baseline: `4c6cefe2d127c42accbd442bd981bc6b0b9ab9f3`, branch `remediation/component7-bootstrap-2026-11-05`
work of the same branch line (`remediation/component7-bootstrap-2026-11-04`). All experiments in this report were
performed in `target/wave1/` sandboxes. No shared artifact was used as evidence before it was reproduced.

## 1. Headline result

The Stage 2 failure is **not** a machine-code, register-allocation or aggregate-ABI defect.

- One proven code-gen-adjacent defect existed, and it was in the **hand-written native runtime**:
  `rt_read_file` looped over a `ReadFile` byte count that the Win32 API writes as a **DWORD**,
  while the loop compared it as a **qword**. The upper 32 bits of that stack slot are never
  initialized, so any stale value turned a 2-byte file into a multi-billion-iteration push loop
  that walked the arena until `rt_buf_push` aborted with exit 134.
- The generated x86-64 code itself is correct for the failing workloads: with the stub defect
  compensated *only* by a larger arena, the C7-built Stage 2 frontend produced
  **byte-identical** tokens/AST/meta/diag to the host-built Stage 1 frontend.

Per-measured numbers first (details in §4–§7):

| Workload (C7-built Stage 2 binary) | Before fix | After stub fix | Peak arena used |
|---|---|---|---|
| `checker.exe` on `lowerer.sjm` | exit 134 | **exit 0, byte-identical to Stage 1** | 25.64 MiB |
| `frontend.exe` on `frontend.sjm` (113,317 B) | exit 134 | blocked (capacity) | **91.9 MiB** (measured) |
| `frontend.exe` on `c7_native.sjm` (152,268 B) | — | blocked (capacity) | **122.61 MiB** (measured) |
| Frozen arena capacity | — | — | 64 MiB |

So the mission's crash had two independent components: a genuine runtime defect (fixed here) and
a demonstrated capacity shortfall of the frozen 64 MiB bump arena (not fixed here; it is a contract
decision, see `STAGE3-BOOTSTRAP-EXECUTION-REPORT.md`).

## 2. Deterministic reproducer

```
mkdir -p target/repro/verification/frontend/work target/repro/verification/pure_backend/work
cp sjm-core/frontend/frontend.sjm target/repro/verification/frontend/work/input.sjm
cd target/repro
E:/sajimora/verification/bootstrap/stage1/frontend.exe   # exit 0, writes tokens/ast/ast_meta/types/diag
E:/sajimora/verification/bootstrap/stage2/frontend.exe   # exit 134, no tokens.txt
```

Checker reproducer (needs Stage 1 frontend output present for the same input):

```
cp sjm-core/frontend/lowerer.sjm <sandbox>/verification/frontend/work/input.sjm
stage1/frontend.exe            # tokens.txt 681,115 B, ast.txt 387,354 B, ast_head.txt 2 B
stage1/checker.exe             # exit 0
stage2/checker.exe             # exit 134   (before fix)
```

Hashes recorded during diagnosis (`frontend.sjm` input, 113,317 B, sha256 `3950ae…`-era Stage 1 tools):

```
Stage 1 frontend outputs : ast.txt 3807e022e74fe89e  ast_meta.txt 60558c637cab392a  tokens.txt ff9bccbf98140850
Stage 2 frontend outputs : ast.txt 3807e022e74fe89e  ast_meta.txt 60558c637cab392a  (tokens.txt absent, exit 134)
```

The AST/meta byte equality is the first decisive fact: the Stage 2 binary miscompiled nothing up to
that point.

## 3. Method

The Stage 2 binaries are self-contained PE32+ files with a fixed image base (`0x140000000`), a
16-byte `.data` holding `[cursor:u64][limit:u64]` as image RVAs, and a 64 MiB zero-raw `.bss` arena.
That made the runtime state observable from outside the process, so diagnosis used live memory
sampling plus byte-level PE patching of *copies* — never the production files, and never a capacity
change as a fix:

- `ReadProcessMemory` sampling of the arena cursor while the target ran
  (`target/wave1/lead/*` scripts) to separate "arena exhausted" from "bad handle".
- Capstone 5.0.7 disassembly of `.text`, of the 412-byte runtime blob and of the 692-byte
  file-I/O blob, to identify the exact abort sites and the failing call sites.
- In-place instruction patches on copies of the Stage 2 binaries to (a) hang the process at the
  `rt_buf_push` abort instead of exiting, and (b) spill the fault-time registers, the caller's
  frame and the handle provenance into the visible `.data`/`.bss` window.

## 4. Cursor evidence: the abort is an allocation failure, not a wild pointer

`stage2/frontend.exe` on `frontend.sjm`, cursor sampled every 50 ms (limit `0x4025000` = 64 MiB):

```
  1.01s cursor=0x263aca    (3.7 %)
 41.42s cursor=0x6845ea   (10.2 %)
 85.92s cursor=0xac508a   (16.8 %)
110.15s cursor=0x1724c1a  (36.1 %)
116.75s cursor=0x3f9ffde  (99.2 %)  -> exit 134
```

99.2 % of the arena consumed at the abort: the immediate cause is an allocation that could not be
satisfied, not a random pointer.

`stage2/checker.exe` on `lowerer.sjm` behaved differently: the cursor sat at ~7.5 MiB for tens of
seconds and then the abort happened with only ~33 % of the arena consumed — a runaway allocation,
not a legitimate demand. That divergence is what localized the defect.

## 5. Handle provenance at the abort

Patching the `rt_buf_push` abort site (blob offset `0x13e`, image RVA `0x1e04a` in
`stage2/checker.exe`) to store the stub's saved handle and loop gave, reproducibly:

```
cursor at abort        0x14f05c3  (21.9 MiB)
saved handle (RCX)     0x1418dabcb
  [handle+0] data      0x1428dabdd
  [handle+8] len       0x200000
  [handle+16] cap      0x200000
caller return address  0x14001e1db   (inside rt_read_file, the per-byte push loop)
```

A trampoline on that call site (`target/wave1/lead/probe_pv.exe`) recorded the handle entering and
leaving every push: incoming == outgoing == `0x1418dabcb` for the last call, i.e. `rt_buf_push`
returned exactly what it was given. The handle was **not** corrupted by the runtime.

Dumping `rt_read_file`' own frame at the abort (`probe_frame.exe`) is the decisive evidence:

```
retaddr      0x1418da793
idx          0x00000000001fffff     ; loop counter  (2,097,151)
bytesread    0x0000000100000002     ; slot [rsp+58h] — high dword is STALE
file_handle  0x00000000000000d0
filesize     0x0000000000000002     ; GetFileSizeEx reported a 2-byte file
listhandle   0x1418dabcb
readbuf      0x1418dac0b
```

The file being read was `ast_head.txt` — **2 bytes**. `ReadFile` wrote `2` into the low dword of
`[rsp+58h]`; the high dword held stale stack residue (`1`). The loop compares the whole qword:

```
rf_push_loop:
    mov     r10, [rsp+50h]
    cmp     r10, [rsp+58h]     ; 4c 3b 54 24 58  <-- qword compare of a DWORD output
    jae     rf_ok
```

so the bound became `0x100000002` = 4,294,967,298 iterations. The loop appended ~2 M garbage bytes
before the 32 MiB doubling allocation could no longer be satisfied, and `rt_buf_push` aborted 134.
This is also why the mission's instrumentation saw a handle "resembling `image_base + 0x4A`": the
handle is an arena address (`image_base + cursor`) and the cursor had been driven far into the arena
by the runaway loop; the handle itself was valid and self-consistent.

## 6. Hypotheses tested and their status

| # | Hypothesis | Status | Evidence |
|---|---|---|---|
| 1 | Emitter mis-encodes ops 28/29 (ModRM/SIB/REX/disp) | **eliminated** | Stage 2 frontend emits byte-identical AST/meta/tokens to Stage 1 once allocation can succeed (§7) |
| 2 | Register allocation / spill loses a live handle | **eliminated** | push incoming == outgoing handle; caller frame slot stable (§5); no clobber signature |
| 3 | Record/aggregate ABI overwrites a live list handle | **eliminated** | header at the handle is self-consistent (`data/len/cap`); growth path writes only its own header |
| 4 | Arena cursor/limit initialization wrong | **eliminated** | `.data` holds `0x21000`/`0x4021000` (checker) and `0x25000`/`0x4025000` (frontend), consistent with section layout |
| 5 | `rt_buf_push`/`arena_take` math (overflow, alignment) | **not the abort cause** | arithmetic verified against disassembly; note: `arena_take` does not 16-align its result, which is a documented-contract deviation (see §8) |
| 6 | `rt_read_file` count-width defect | **CONFIRMED, root cause** | §5 frame capture: `filesize=2`, `bytesread=0x100000002`, `idx=0x1fffff` |
| 7 | Frozen 64 MiB arena is insufficient for the real modules | **CONFIRMED, independent blocker** | §7 measured 91.9 MiB / 122.6 MiB demand with byte-identical outputs |

## 7. Capacity measurement (diagnostic only — not a fix)

To test whether the frontend's 134 was corruption or capacity, a *copy* of `stage2/frontend.exe`
was patched to enlarge `.bss` (`VirtualSize 0x4000000 → 0x10000000`, `SizeOfImage` and the `.data`
limit updated consistently). No production file was involved.

```
target/wave1/lead/frontend_bigarena.exe, input frontend.sjm : exit 0, peak cursor 0x579a51e = 91.9 MiB
   ast.txt      583,145 B  3807e022e74fe89e   == Stage 1
   ast_meta.txt 121,808 B  60558c637cab392a   == Stage 1
   tokens.txt 1,044,924 B  ff9bccbf98140850   == Stage 1
   types.txt          1 B  559aead08264d579   == Stage 1
   diag.txt          26 B  1f226e2089087dc5   == Stage 1
target/wave1/lead/frontend_bigarena.exe, input c7_native.sjm : exit 0, peak cursor = 122.61 MiB
```

Byte-identical outputs on every channel prove the generated code is semantically correct for the
frontend workload; the shortfall is purely the arena envelope. `NATIVE-HEAP-DESIGN.md` assumed
"the compiler's live set is far below the ceiling" — that assumption is now falsified by
measurement (most of the demand is unreachable garbage: per-`append_int` temporary lists and the
discarded half-size buffers left behind by doubling growth).

## 8. Secondary observations recorded for later work (no change made)

- `arena_take` returns `image_base + cursor` without rounding the cursor to 16, while
  `NATIVE-HEAP-DESIGN.md`/`AGGREGATE-ABI.md` specify 16-byte-aligned handles. The file stubs
  request unaligned sizes (`path_len + 16`), so handles can be unaligned (observed handle
  `0x1418dabcb`). No misbehavior was observed from this, but it is a contract deviation worth
  closing deliberately.
- `rt_write_file` also keeps the `WriteFile` DWORD count in an 8-byte slot; nothing reads it, so it
  is latent, not a defect today.
- The Stage 0 host build (`sjm build --target standalone`) is not byte-reproducible (PE timestamp at
  offset `0x80`), which is why Stage 1 hashes move on every rebuild; only the C7 emitter's own PE
  output can serve as a fixed-point comparison.

## 9. Reproduction scripts retained

`target/wave1/lead/` (git-ignored): `diffrun.py` (Stage 1 vs Stage 2 differential with hashes and
arena peak), `probe.py`/`probe_*.exe` builders (register/frame capture patches),
`minidbg.py` (first-chance exception capture), `frontend_bigarena.exe` (capacity diagnostic).
