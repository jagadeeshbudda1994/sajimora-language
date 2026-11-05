# Native Artifact Differential Report

Reproduction:

```
python verification/pure_backend/run_native_tests.py
python verification/pure_backend/check_independence.py
python verification/pure_backend/probe_encoder_bytes.py
```

Evidence: `NATIVE-ARTIFACT-EVIDENCE.json`,
`NATIVE-INDEPENDENCE-EVIDENCE.json`, `ENCODER-BYTE-EVIDENCE.json`.

## 1. Pipeline under test

```
.sjm source
  -> parser (frontend.sjm)
  -> checker (checker.sjm)
  -> c7_lower (Component 7 IR, CFG)
  -> c7_native.sjm
       -> CFG liveness -> linear-scan allocation -> ABI lowering
       -> per-function machine bytes (pure x86 encoder)
       -> branch/call rel32 relocation
       -> PE32+ headers, .text, .idata, ExitProcess import
  -> native.exe
  -> independent PE inspection
  -> separate Windows process
```

The Stage 0 reference and the C7 interpreter are executed only for
differential comparison. They are never used to generate or run the artifact.

## 2. Corpus

205 valid programs plus 20 malformed, generated deterministically from seed
`20261106` by `generate_backend_corpus.py`.

| Category | Count | Native pass |
|---|---:|---:|
| arithmetic | 30 | 30 |
| conditional (simple/nested) | 30 | 30 |
| loop (zero/one/many) | 20 | 20 |
| nested loop | 10 | 10 |
| break/continue | 10 | 10 |
| functions (2–5 helpers) | 30 | 30 |
| recursion (fib/fact/total/gcd/power) | 25 | 25 |
| pressure/spills | 20 | 20 |
| pressure across calls | 10 | 10 |
| edge (division, negatives, large constants, loop-carried) | 20 | 20 |

## 3. Three-way comparison

For every program:

1. `sjm run` (Stage 0) — reference execution.
2. `c7_exec` — Component 7 interpreter.
3. `native.exe` — generated PE32+ executed as a separate process.
4. The generator's Python oracle.

Result: **205/205** agreement for all three execution paths with the oracle.
Native exit values are normalized as signed 32-bit values (Windows
`ExitProcess` code).

## 4. PE and artifact validation

Every artifact:

- passes `inspect_pe.py` (DOS/PE/COFF, PE32+ magic, x86-64 machine, alignment,
  section bounds, entry point, import descriptor/ILT/IAT/hint-name/DLL chain);
- passes `dumpbin -headers` and `dumpbin -imports` (x64, PE32+, `.text`,
  `.idata`, `kernel32.dll!ExitProcess`);
- imports only `kernel32.dll!ExitProcess`;
- contains none of `cranelift`, `rust`, `interpreter`, `sjm-core`, `stage0`;
- runs after the compiler process has exited; a sample was copied to an
  external temporary directory and executed there with the expected result;
- is deterministic across repeated compilation (same SHA-256);
- is distinct per program (the independence audit requires at least 100
  distinct hashes and multiple distinct sizes).

## 5. Malformed and unsupported inputs

- 20/20 malformed programs rejected by parser, checker or lowerer.
- 4 unsupported constructs (record/list/string/for-each) fail closed in the
  lowerer.
- 3/3 invalid IR cases (opcode 99, truncated file, out-of-range call target)
  make the native compiler exit 9, write `STATUS 1`, and produce no `.exe`.

## 6. Phase 0 semantics through the native pipeline

`verification/regressions/run_phase0_native.py` runs the fixed semantics
end-to-end and executes the artifacts:

- left-associative chained subtraction (`10 - 1 - 1` = 8), mixed add/sub,
  precedence and parentheses;
- `not` on comparisons and Boolean locals;
- Boolean locals directly and under `not`;
- break/continue in a loop, plus checker rejection outside a loop.

Result: 12/12 (`PHASE0-NATIVE-EVIDENCE.json`). `not <Int>` is deliberately
rejected by the typed checker; Stage 0's textual HIR is more lenient
(`== 0`). This is an explicit typing boundary, not an implicit acceptance.

## 7. Encoder byte verification

`probe_encoder_bytes.py` compares 44 instruction cases from the real `.sjm`
encoder with an independently written Python encoder. All 44 match, covering:

- all supported opcodes 0–27, including RSP-relative 25/26 and disp8/disp32;
- high registers and REX bits;
- setcc zero-extension (`setcc al; movzx r64, al`);
- negative 64-bit immediates;
- positive/negative rel32 branches and calls;
- invalid opcodes/registers/offsets → invalid output.

This test found the negative-immediate bug in `split_u64_byte`; the fix is
included and re-verified.

## 8. Acceptance

| Criterion | Result |
|---|---|
| Actual machine-code bytes | **PASS** |
| All supported opcodes encoded | **PASS** (0–27; invalid fails closed) |
| Relocation and symbol resolution | **PASS** |
| Valid PE32+ structure | **PASS** |
| Independent PE inspection | **PASS** (Python + dumpbin) |
| Native process execution | **PASS** (205/205) |
| Function and recursion tests | **PASS** |
| Conditional and loop tests | **PASS** |
| 100-program differential | **PASS** (205/205) |
| Malformed input rejection | **PASS** (20/20) |
| No hidden execution fallback | **PASS** |
| Existing regression suites | **PASS** |

Stage 1 self-hosting: **BLOCKED** and not claimed. The compiler stage is
executed by the Stage 0 bootstrap host; the generated artifact is independent.

## 9. Reproducibility

The corpus, hashes, toolchain paths, per-program results, PE metadata and
regression outcomes are in `NATIVE-ARTIFACT-EVIDENCE.json`. The evidence
records the git commit at generation time and the SHA-256 of the host compiler
and every artifact.
