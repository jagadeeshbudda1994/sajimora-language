# Aggregate Foundation Status

**Overall: BLOCKED — design/contracts complete, implementation not started.**
Baseline: `b5c0d17` (source-equivalent baseline run at `bcb7337`). No compiler
source was modified in this phase.

## Design wave (Phase 1/2)

Six independent investigations are complete:

1. Aggregate value model — three designs, handle model selected
   (`AGGREGATE-VALUE-MODEL.md`).
2. Record semantics — actual-source usage and 15-case corpus
   (`RECORD-IMPLEMENTATION-DESIGN.md`).
3. Heap/list runtime — arena vs HeapAlloc, handle layout, host ABI semantics
   (`NATIVE-HEAP-DESIGN.md`, `LIST-HANDLE-ABI.md`).
4. Native runtime — helper namespace, imports, PE sections, error behavior
   (`NATIVE-RUNTIME-INTERFACE.md`).
5. IR/lowering — record ops 16–18, machine ops 28/29, 11-arg plan, field tables
   (`STAGE1-IR-EXTENSION.md`).
6. Independent verification — adversarial audit and byte-exact test plan
   (`STAGE1-ADVERSARIAL-AUDIT.md`, `STAGE1-INDEPENDENT-TEST-RESULTS.json`).

Frozen contracts: `AGGREGATE-VALUE-MODEL.md`, `AGGREGATE-ABI.md`,
`NATIVE-HEAP-DESIGN.md`, `LIST-HANDLE-ABI.md`,
`NATIVE-RUNTIME-INTERFACE.md`, `STAGE1-IR-EXTENSION.md`.

## Implementation status

No shared compiler file was changed. The implementation is a coordinated
multi-file subsystem (emitter ops, Func argument extension, liveness/lowering,
IR readers, arena/PE sections, runtime stubs, type/field tables, and a
byte-exact harness). Starting it without completing and independently verifying
all layers would leave the validated native baseline half-modified, so the
milestone stops at the frozen interface rather than producing untestable code.

## Acceptance

| Requirement | Status |
|---|---|
| Record construction/access | **BLOCKED** (design only) |
| Nested records | **BLOCKED** |
| Record parameters/returns | **BLOCKED** |
| Whole-record assignment | **BLOCKED** |
| Dynamic list growth | **BLOCKED** |
| Mutable handle semantics | **BLOCKED** |
| Host buffer operations | **BLOCKED** |
| Native file I/O | **BLOCKED** |
| Eleven-argument functions | **BLOCKED** |
| Native execution of aggregates | **BLOCKED** |
| Exact output verification | **BLOCKED** (no aggregate artifacts) |
| Existing regression suites | **PASS** (205/205 native, backend, Phase 0, foundation, frontend) |
| No hidden Cranelift/Rust fallback | **PASS** for the existing native subset; no new artifact |

## Exact implementation order for the next pass

1. Emitter machine ops 28/29 with byte tests; re-run both composers.
2. Func `aexts` + liveness/intervals/lowering for 11 args; readers.
3. Native arena `.data/.bss`, record alloc/loader stubs; interpreter record ops.
4. `c7_lower` record table, construction/member/annotated lets, record
   params/returns; record corpus.
5. Host buffer/list runtime + file I/O imports; list corpus.
6. Real-module progressive compile with byte-exact artifacts.

No Stage 1/self-hosting claim is made.
