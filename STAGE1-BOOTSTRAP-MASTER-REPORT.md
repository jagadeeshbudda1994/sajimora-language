# Stage 1 Bootstrap Master Report

**Final status: aggregate foundation PASS; Stage 2 executes except the emitter, which is blocked on
arena capacity; Stage 3 BLOCKED. No self-hosting is claimed.**
Baseline: `bcb7337`; aggregate update at `f423a6d`; second-pass root cause at `4c6cefe` +
uncommitted working tree (see `STAGE3-BOOTSTRAP-EXECUTION-REPORT.md`). Evidence:
`STAGE1-BOOTSTRAP-EVIDENCE.json`, `STAGE1-BASELINE-EVIDENCE.json`,
`STAGE1-FEATURE-COVERAGE.json`, `AGGREGATE-DIFFERENTIAL-EVIDENCE.json`,
`STAGE3-BOOTSTRAP-EVIDENCE.json`.

## 2026-11-05 update — aggregate foundation implemented; bootstrap attempted

The original blocker (the lowerer rejected records/lists/host calls) is
resolved. The aggregate foundation now passes its full acceptance:

- records 13/13 lowering and 5/5 native (== Stage 0);
- lists 19/19 native (0/1/64/1000/100000 elements, growth, alias, bounds);
- 11-argument calls, host buffer helpers and native file I/O (7/7,
  byte-exact write/read, six kernel32 imports);
- scalar corpus 205/205 native == expected == interpreter == Stage 0,
  malformed 20/20, deterministic, all gates true.

All real compiler modules now compile natively through the C7 pipeline:
`lowerer.sjm` (99,328 B PE), `checker.sjm` (121,344 B),
`frontend.sjm` (140,800 B), `c7_lower.sjm` (137,728 B, self-compilation) and
the composed `c7_native.sjm` (157,696 B). Stage 2 binaries were then produced
by the Stage 1 toolchain with STATUS 0.

The chain was blocked at **Stage 2 execution**: the C7-built checker aborted
(`ExitProcess 134`) inside `rt_buf_push` growth during a file read even on a
minimal source; instrumented evidence showed a list handle of
`image_base + 0x4A`, consistent with an arena-cursor wrap from a corrupted
list capacity. The host-built Stage 1 checker handles the same input. The
C7-built frontend also aborts after processing a 73 KB source. Stage 3 and
the fixed point were not attempted. See `AGGREGATE-IMPLEMENTATION-REPORT.md`
and `AGGREGATE-DIFFERENTIAL-EVIDENCE.json`.

## 2026-11-05 (second pass) — Stage 2 blockage root-caused and cleared

The diagnosis above was wrong in its mechanism, and the correction matters: the
handle was never corrupt. `rt_read_file` compared `ReadFile`'s **DWORD**
`lpNumberOfBytesRead` with a 64-bit instruction against a stack slot whose upper
32 bits nothing ever initializes, so stale residue turned a 2-byte file into a
~4.3-billion-iteration push loop that consumed the arena until `rt_buf_push`
took its documented exhaustion path (exit 134). Captured live at the abort:
`filesize = 2`, bytes-read slot = `0x100000002`, loop index = `0x1fffff`,
handle = `0x1418dabcb` with self-consistent `len == cap == 0x200000`, and the
caller return address inside `rt_read_file`'s push loop. Machine-level detail,
method and the eliminated alternatives (emitter encodings, register allocation,
aggregate ABI, arena initialization, `rt_buf_push` arithmetic) are in
`STAGE2-CODEGEN-FORENSIC-REPORT.md`; the fix and its regression gates are in
`STAGE2-CORRUPTION-ROOT-CAUSE.md` and `STAGE2-CODEGEN-FIX-REPORT.md`.

Consequences of that one width defect, now resolved:

- the C7-built checker executes real modules with byte-identical diagnostics to
  Stage 1 (exit 0, peak 7.31 MiB);
- the C7-built frontend executes `checker.sjm`, `frontend.sjm`, `c7_lower.sjm`
  and `c7_native.sjm` (it needed 54.82–91.66 MiB, so the 64 MiB envelope was
  also insufficient — see below);
- the C7-built `c7_lower` executes; the C7-built emitter `c7_native` still
  aborts 134, now genuinely for capacity: it consumes 127.94 MiB of 128 MiB and
  needs ~217 MiB to compile `frontend.sjm`.

A second, non-codegen finding: the compiler sources allocated a fresh list per
integer formatted (`append_int`'s digit buffer), which with a no-free arena cost
~46–58 MiB per module. Removing it cut the frontend's demand ~30 % (91.9 → 63.6
MiB on `frontend.sjm`, 122.6 → 91.7 MiB on `c7_native.sjm`), verified
byte-identical on an unchanged input.

Because measurement showed the frozen 64 MiB assumption in
`NATIVE-HEAP-DESIGN.md` ("the compiler's live set is far below the ceiling") did
not hold, the envelope was raised to 128 MiB with the owner's approval, as one
constant plus the doc revision. That is still not enough for the emitter
(measured 216.95 MiB), and the owner chose to stop and report rather than
approve 256 MiB, so **Stage 3 remains BLOCKED on capacity, not on correctness**.
With a diagnostic 1 GiB envelope the emitter completes and reproduces Stage 2
byte-for-byte (`frontend.exe 1aeae2055f051caa`, `c7_native.exe 3f8a028ab5b0569f`)
— the fixed point is within reach and is evidenced, but only two of four modules
and only through a non-production binary. No self-hosting is claimed.

| Criterion | Status |
|---|---|
| Aggregate foundation | **PASS** (re-run in isolation after the changes) |
| Stage 1 construction | **PASS** |
| Stage 2 construction | **PASS** (4/4, `STATUS 0`) |
| Stage 2 execution | **PARTIAL PASS** — frontend/checker/c7_lower execute; emitter aborts on capacity |
| Stage 3 execution | **BLOCKED (envelope)** |
| Bootstrap fixed point | **demonstrated for 2/4 modules via diagnostic capacity only** |
| Clean bootstrap / self-hosting | **NOT CLAIMED** |

## 1. Headline

- Baseline is green: **205/205** native differential, 20/20 malformed, 44/44
  encoder bytes, 8/8 mutations, foundation 14/14, frontend PASS.
- The actual compiler sources are parseable and typecheckable by the current
  frontend: **parser=0, checker=0** for `frontend.sjm`, `c7_lower.sjm`,
  `pure_regalloc.sjm`, `dynamic_list.sjm`.
- They fail at the C7 lowerer: **exit 9, `STATUS 1`**. No Stage 1 compiler,
  Stage 2, Stage 3, bootstrap transcript, or clean bootstrap exists.
- **Agents completed: 2/8** (Wave 1 requirements + independent audit).
  **Features implemented: 0.** **Compiler source files changed: 0.**
  **Merge conflicts: 0.**

## 2. What was actually done

1. Verified HEAD and working tree; created a recovery bundle outside the repo
   (SHA-256 `2bb6b538…`, 24.8 MB).
2. Re-ran the complete baseline acceptance suite (all green) with hardened
   skip/comparison gates.
3. Agent 1 audit: per-module language requirements, dependency graph, minimum
   feature set, exact unsupported constructs.
4. Agent 8 audit: independent baseline inspection, adversarial findings,
   stale-artifact rejection, Stage 1 test plan.
5. Reproduced the blocker against real sources and recorded exact exits.
6. Defined the required aggregate ABI/runtime contract
   (`STAGE1-ABI-DESIGN.md`) and per-feature designs.
7. Rejected the pre-existing `target/stage*.exe` files as rustc/PDB mocks.

## 3. Why Stage 1 is blocked

The native-path compiler source is **13,060 lines, 652 functions, 74 record
definitions, 635 `host_buf_*` calls, 26 file I/O calls, 319 `List of Int`
uses**, with records up to 25 fields nested two levels and returned by value
from most functions, and up to 11 parameters.

The current C7 value model is scalar:

- `c7_lower` rejects top-level `define record`/`define choices`
  (`c7_lower.sjm:1826-1839`), record construction/field access/member chains,
  list literals/indexing, host calls, non-Int returns and >6 parameters
  (`1738`, `1456`, `1743`, `1843`, `1858`).
- IR ops 16–19 (RecordAlloc/FieldStore/FieldLoad/Trap) are invalidated
  (`pure_regalloc.sjm:1286-1293`); the frame is 8-byte scalar slots.
- The generated PE imports only `kernel32!ExitProcess`; there is no heap,
  list/buffer or file runtime.

This is not a missing test or a small opcode gap. It is a missing **aggregate
handle value/ABI layer and native runtime**. Implementing it touches the
checker field table, lowerer, call encoding, native runtime, import table and
PE/entry initialization simultaneously; the mission's Wave 1 rule forbids
starting feature agents against an undefined execution interface.

## 4. Acceptance status

| Criterion | Status |
|---|---|
| Actual compiler source analysis | **PASS** (`STAGE1-LANGUAGE-REQUIREMENTS.md`) |
| Records | **BLOCKED** |
| Dynamic lists | **BLOCKED** |
| Strings | **DEFERRED** — zero string literals in the native-path sources |
| File I/O | **BLOCKED** |
| Frontend feature coverage | **PARTIAL** — parse/check pass, lowering fails |
| Native runtime integration | **BLOCKED** |
| Real compiler source compiled by Stage 0 | **PARTIAL** — Stage 0 builds the four subset stages, but the result cannot compile those sources |
| Stage 1 compiles Stage 2 | **BLOCKED** |
| Stage 2 compiles Stage 3 | **BLOCKED** |
| Clean environment bootstrap | **BLOCKED** |
| Deterministic compiler behavior | **PARTIAL** — native subset PASS; no Stage 1 |
| No hidden Rust/Cranelift codegen fallback | **PASS** for native subset; N/A/BLOCKED for Stage 1 |
| No synthetic bootstrap artifacts | **PASS** — none produced; stale Rust mocks rejected |
| Existing regression suites | **PASS** |

**Overall: BLOCKED.**

## 5. Deliverables

Analysis/evidence: `STAGE1-LANGUAGE-REQUIREMENTS.md`,
`STAGE1-FEATURE-DEPENDENCY-GRAPH.json`, `STAGE1-UNSUPPORTED-FEATURES.md`,
`STAGE1-ADVERSARIAL-AUDIT.md`, `STAGE1-INDEPENDENT-TEST-RESULTS.json`,
`STAGE1-FEATURE-COVERAGE.json`, `STAGE1-BASELINE-EVIDENCE.json`,
`STAGE1-BOOTSTRAP-EVIDENCE.json`.

Design contracts: `STAGE1-ABI-DESIGN.md`, `STAGE1-NATIVE-INTEGRATION.md`,
`RECORD-IMPLEMENTATION-DESIGN.md`, `LIST-IMPLEMENTATION-DESIGN.md`,
`STRING-RUNTIME-DESIGN.md`, `STAGE1-HOST-RUNTIME.md`,
`FRONTEND-STAGE1-GAP-REPORT.md`.

Process: `STAGE1-AGENT-INTEGRATION-REPORT.md`, `STAGE1-INDEPENDENCE-AUDIT.md`,
`STAGE1-CLEAN-BOOTSTRAP-REPORT.md`.

## 6. Required next implementation (ordered)

1. Aggregate handle ABI + native runtime (arena, list buffers, file I/O,
   kernel32 import table) per `STAGE1-ABI-DESIGN.md`.
2. `c7_lower`: top-level record/choices, field tables, constructors/member
   chains, list literals/indexing, host calls, annotated lets, >6 args.
3. Native integration and PE/runtime init; preserve the validated scalar
   allocator, relocations and PE writer.
4. Four-stage Stage 1 build harness compiling the real sources; byte-exact
   output verification, not exit codes.
5. Stage 1→2→3, clean environment, anti-circular and no-fallback audit.

## 7. Explicit non-claims

- Stage 1 is **not implemented**.
- Stage 1/2/3 do not exist.
- No self-hosting, complete independence, or bootstrap chain is claimed.
- The `target/stage*.exe` rustc mocks are not evidence.
