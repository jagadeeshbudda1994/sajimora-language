# Native Execution Report

Evidence: `NATIVE-ARTIFACT-EVIDENCE.json`, `NATIVE-INDEPENDENCE-EVIDENCE.json`.
Harness: `python verification/pure_backend/run_native_tests.py`.

## 1. Toolchain and build

- Stage 0 host: `target/debug/sjm.exe` built from the repository.
- Stage 0 build backend: native Cranelift object emission; no rustc fallback.
- Native compiler: `sjm-core/frontend/c7_native.sjm` (pure Sajimora, composed
  from `pure_regalloc.sjm`, `pure_x86_emitter.sjm`, `c7_native_driver.sjm`).
- PE inspection: independent Python parser plus MSVC
  `dumpbin` 14.44.35229.0 (`-headers`, `-imports`).
- Target: x86-64 Windows console (PE32+), image base `0x140000000`.

## 2. Native differential

205 valid programs generated from seed `20261106`; each was compiled to a
real `.exe` and executed as a separate OS process after the compiler exited.

| Category | Programs | Native == oracle | Native == interpreter | Native == Stage 0 |
|---|---:|---:|---:|---:|
| arithmetic | 30 | 30 | 30 | 30 |
| conditional | 30 | 30 | 30 | 30 |
| loop | 20 | 20 | 20 | 20 |
| nested loop | 10 | 10 | 10 | 10 |
| break/continue | 10 | 10 | 10 | 10 |
| functions | 30 | 30 | 30 | 30 |
| recursion | 25 | 25 | 25 | 25 |
| pressure/spills | 20 | 20 | 20 | 20 |
| pressure across calls | 10 | 10 | 10 | 10 |
| edge cases | 20 | 20 | 20 | 20 |
| **total** | **205** | **205** | **205** | **205** |

Every artifact passed the independent PE validator (`machine 0x8664`,
subsystem 3, PE32+ magic 0x20B, entry inside `.text`, valid `.text`/`.idata`,
import descriptor chain) and `dumpbin -headers/-imports`.

## 3. Sample artifacts

| Source | Size | SHA-256 | Entry RVA | Expected | Native |
|---|---:|---|---:|---:|---:|
| `funcs_000.sjm` | 1536 | `28578ff9e99035a93cbc229fbe71ad3a6846cd433c96616db2c39e1a86416909` | 4567 | 15 | 15 |
| `rec_000.sjm` | 1536 | `4ff14dfd2e3419a2b72316eedc816199d69bbc6bf518cc4d3c9827c5331cc351` | 4352 | 55 | 55 |
| `press_000.sjm` | 1536 | `fad2140992eba0e3ed39d1d4dc8329d417b1bc0a248f09bec1f4f651056e87f4` | 4471 | 349 | 349 |
| `edge_000.sjm` | 1536 | `39f869d6b0dee030beb4c88b2d6b72a091f0597c715c81d7f6cc62c9edeed1b3` | 4221 | 5 | 5 |
| `loop_000.sjm` | 1536 | `3ad7bc61dc811d6f24ace25f2fedbde3db0258e83d468a20aba481c10026e9e4` | 4311 | 92 | 92 |

The full per-program table (205 entries) with hashes, sizes, entry RVAs,
expected and actual values is in `NATIVE-ARTIFACT-EVIDENCE.json`.

## 4. Artifact properties

- Only import: `kernel32.dll!ExitProcess`.
- Entry stub: `and rsp,-16; sub rsp,32; call start; mov ecx,eax; add rsp,32;
  call [rip+IAT]; int3`.
- Code is generated per program; artifact SHA-256 values are distinct (the
  independence audit requires at least 100 distinct hashes and sizes).
- Deterministic: compiling the same IR twice produces byte-identical output.
- Diversity: 200 distinct SHA-256 values across 205 artifacts (some programs
  lower to identical code, e.g. zero-iteration loops); the independence audit
  requires at least 100 distinct artifacts.
- No forbidden host strings (`cranelift`, `rust`, `interpreter`, `sjm-core`,
  `stage0`) appear in any artifact.
- A sample artifact was copied to an external temporary directory and executed
  there with the same result, proving no relative-file or compiler dependency.

## 5. Fail-closed behaviour

- 20/20 malformed programs were rejected before native generation.
- 3/3 deliberately invalid IR cases (opcode 99, truncated IR, invalid call
  target) exited 9, wrote `STATUS 1`, and produced no `.exe`.
- Unsupported language constructs are rejected by the C7 lowerer before the
  native stage.

## 6. Regression gates

The acceptance run also executes:

- Phase 0 correctness regressions (chained subtraction, unary `not`,
  Boolean locals, break/continue rejection) — PASS.
- Phase 0 semantics through the native pipeline
  (`run_phase0_native.py`) — 12/12: chained subtraction, precedence, Bool and
  comparison `not`, Boolean locals, break/continue, and checker rejection.
  Evidence: `PHASE0-NATIVE-EVIDENCE.json`.
- `not <Int>` is rejected explicitly by the typed C7 checker (logical `not` is
  Bool-only); Stage 0's textual HIR leniently lowers it as `== 0`. This
  intentional boundary is recorded in the Phase 0 native evidence.
- Backend differential (205/205, 20 malformed, capacity, 8 mutations) — PASS.
- Foundation suite — 14/14 PASS.
- Frontend differential — PASS.

## 7. Independence statement

The compiler stage itself runs on the Stage 0 bootstrap host (the only way to
execute `.sjm` today). The generated artifact contains only bytes produced by
the pure `.sjm` encoder, relocations patched by the `.sjm` driver, PE headers
and an import table written by `.sjm`, plus the fixed entry stub. It has no
Cranelift-generated code, Rust runtime, interpreter or Stage 0 dependency, and
runs after the compiler process exits. Stage 1 self-hosting is **not** claimed.

## 8. Limits

- 32-bit `ExitProcess` exit codes (signed-normalized by the harness).
- Fixed image base, no ASLR or base relocations.
- No exceptions/unwind metadata, CRT, standard library or command-line
  arguments in the subset.
- Division by zero and stack exhaustion terminate the process (no language
  error handling in the supported subset).

Status: **PASS** for the supported integer/control-flow/call/recursion subset.
