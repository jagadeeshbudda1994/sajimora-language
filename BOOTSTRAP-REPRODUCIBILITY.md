# Bootstrap Reproducibility and Minimal Host Interface

**Status:** Stage 1 still BLOCKED — see `BOOTSTRAP-EVIDENCE.json`. The host I/O/dynamic-memory foundation is implemented in Stage 0.

> **Foundation update (2026-11-04):** The minimal interface proposed below is
> now implemented in the Stage 0 host for Windows JIT/AOT: `host_read_file`,
> `host_write_file`, and `host_buf_*`, with capability gating and dynamic
> growth. The external-file feasibility proof passes under both backends. Stage 1
> remains **BLOCKED**: there is still no source-driven Stage 1 compiler, no pure
> Stage 1/2/3 runtime, no Linux AOT host I/O, and no sequential transcript. See
> `BOOTSTRAP-HOST-ABI.md`, `RUNTIME-CAPABILITY-MATRIX.md`, and
> `BOOTSTRAP-FOUNDATION-TESTS.md`.


**Related:** `STAGE1-CAPABILITY-MATRIX.md`, `STAGE1-IMPLEMENTATION-REPORT.md`.

This document defines what must be reproduced, why it cannot be reproduced today, and the smallest explicit host interface required to make Stage 1 possible. The interface is deliberately separate from compiler semantics.

---

## 1. Reproduce the current blocked state

```bash
# Capability probes, Stage 0 checks, Stage 1-3 evidence validation, JSON output
python verification/bootstrap/run_bootstrap.py

# It exits:
#   0 only if Stage 1/2/3 and anti-circular evidence are genuinely present and valid
#   1 if a regression fails or evidence is invalid
#   2 if bootstrap evidence is missing (current state)

# Component 7 + mutation gate (must stay green)
python verification/component7/run_component7_tests.py

# Encoder self-tests
./target/debug/sjm.exe run sjm-core/codegen/pure_x86_emitter.sjm   # 213

# Stage 0 fail-closed checks and intended bootstrap blockers
cargo test -p verifier --test self_hosting_bootstrap_harness_test
cargo test -p verifier --test self_hosting_anti_circular_test
cargo test -p verifier --test phase8_differential_parity_test
```

The current evidence JSON records:

- Stage 0: PASS (Rust/Cranelift reference only).
- Stage 1/2/3: BLOCKED (no binaries, no transcripts, no source input/output).
- Anti-circular: BLOCKED.
- Rust independence: BLOCKED.
- Component 7/JIT/AOT/mutations: PASS.
- Capability probes: `read env` undefined at codegen; `sjm_print_int` and `sjm_list_push` rejected; `set xs[i]` syntax error; `import` is not a top-level form; native library declarations are ignored.

No hashes in the JSON are synthesized. Missing artifacts are recorded as `null`.

---

## 2. Why the current toolchain cannot bootstrap

A Stage 1 compiler must:

1. Read its own source file.
2. Build arbitrary-sized token/AST/IR/output buffers.
3. Write a Stage 2 executable.
4. Be independently executed to produce Stage 3.

Before the foundation milestone, Revision 3 provided none of these. The Stage 0 host now provides file I/O and dynamic buffers; the pure Stage 1/2/3 runtime and a real source-driven frontend are still missing:

- `read env` is parsed but not lowered (`Undefined variable 'p'` at codegen). There is no `read file`.
- There is no file write, user stdout, or FFI call. The only program output is a 32-bit exit code.
- `List` is immutable and fixed at literal construction; no push or index assignment.
- `define native library` parses but codegen never uses `native_libs`; there is no extern call syntax.
- The pure lexer/parser/typechecker entry points are fixed test suites, not source-driven compilers.
- Service builds use a hardcoded Rust HTTP template, not user code.

A toy compiler over fixed arrays cannot compile its own source; accepting it as Stage 1 would be a mock. The correct result is BLOCKED.

---

## 3. Minimal explicit host interface (proposal)

The interface below is the smallest set that supports genuine self-compilation without embedding host behavior in compiler semantics. It should be capability-gated and implemented in the runtime/host layer, not in parser/type-checker rules.

### 3.1 Byte buffer (dynamic memory)

An opaque `Buffer` type (separate from Revision 3 `List`):

```text
buffer_new(capacity: Int) -> Buffer
buffer_len(b: Buffer) -> Int
buffer_get(b: Buffer, index: Int) -> Int        # 0..255, or -1 on bounds error
buffer_append(b: Buffer, byte: Int) -> Buffer    # returns updated/grown buffer
buffer_append_range(b: Buffer, data: Buffer) -> Buffer
buffer_slice(b: Buffer, start: Int, length: Int) -> Buffer
buffer_free(b: Buffer)
```

`Buffer` must support growth to at least the compiler source/artifact size (design target: 16 MiB). This is host memory, not a new compiler semantic.

### 3.2 File input/output

Capability-gated, byte-oriented, with explicit status:

```text
host_read_file(path: Text) -> FileResult
    FileResult { status: Int, size: Int, data: Buffer }
host_write_file(path: Text, data: Buffer) -> Int   # 0 success, nonzero error
```

Required capabilities: `host.fs.read`, `host.fs.write`. Paths are UTF-8; Windows uses the wide-character API internally. No implicit directory traversal or network access.

### 3.3 Program arguments (one input, one output)

```text
host_argc() -> Int
host_arg(index: Int) -> Text
```

Minimum harness contract:

```text
stage1_compiler.exe --input <source.sjm> --output <artifact.exe> --report <report.json>
```

The program must exit nonzero on any parse/type/codegen/IO failure. It must not exit 0 unless a distinct artifact was written and its SHA-256 is reported in `--report`.

### 3.4 Optional stdout/stderr

For diagnostics only; not an artifact channel. If provided:

```text
host_write_stdout(data: Buffer) -> Int
host_write_stderr(data: Buffer) -> Int
```

### 3.5 Execution is the harness's job

The compiler does not need to spawn processes. The bootstrap harness executes each artifact independently, records its exit status and output, and verifies the stage chain. This keeps the host interface minimal.

---

## 4. Implementation layers (keep Rust out of Stage 2/3)

1. **Stage 0 runtime:** implement `Buffer` and `host_*` in the Rust runtime for bootstrapping. This is allowed because Stage 0 is the Rust reference.
2. **Pure runtime for Stage 1/2/3:** implement the same ABI by emitting direct Windows kernel32 calls (`CreateFileW`, `ReadFile`, `WriteFile`, `HeapAlloc`, `GetCommandLineW`) from the pure backend. No Rust/Cranelift in the final compiler.
3. **Compiler semantics:** the `.sjm` compiler uses `Buffer` and `host_*`; parser/type-checker rules are unchanged.
4. **Build contract:** allow the compiler source to be assembled from multiple `.sjm` files by a documented tool (concatenation) or add a real import mechanism. This is a build-tool/language decision, not part of the host ABI.

The interface must be implemented once and tested with a small read/write round-trip before any compiler work is claimed.

---

## 5. Required bootstrap transcript

When the interface and a real Stage 1 compiler exist, the harness must record:

```json
{
  "stage0": {
    "command": "... build stage1 source ...",
    "source_sha256": "...",
    "compiler_sha256": "<sjm.exe>",
    "stage1_sha256": "...",
    "exit_status": 0
  },
  "stage1": {
    "command": "stage1_compiler --input <source> --output <stage2> ...",
    "input_sha256": "...",
    "output_sha256": "...",
    "exit_status": 0,
    "report": "<path>"
  },
  "stage2": { "... produces stage3 ..." },
  "stage3": { "... rebuild verification ..." },
  "independent_execution": {
    "stage1_program": {...},
    "stage2_program": {...},
    "stage3_program": {...}
  },
  "environment": {
    "rustc_in_path": false,
    "link_exe_in_path": false,
    "rust_lld_in_path": false,
    "clean_dir": true
  }
}
```

Acceptance rules:

- Stage 1 must be built by Stage 0 from compiler `.sjm` source.
- Stage 2 must be built by Stage 1, not copied from Stage 1/Stage 0.
- Stage 3 must be built by Stage 2.
- Stage 1, Stage 2 and Stage 3 hashes must be distinct (a self-hosting compiler should change at least once across generations), and each artifact must execute the same test program with equivalent observable behavior.
- Matching hashes alone are insufficient; commands, source/output hashes, exit statuses and independent execution are required.
- Any missing evidence ⇒ BLOCKED, never PASS.
- Clean-environment rebuild: remove `rustc`, `link.exe`, `rust-lld` from PATH; fresh directories; no prebuilt stage binaries beyond Stage 0.

---

## 6. Evidence needed to flip BLOCKED to PASS

1. Implement and test `Buffer` + `host_read_file`/`host_write_file` + `host_argc`/`host_arg` in Stage 0 and in the pure runtime.
2. Implement a real source-driven lexer/parser/type-checker/IR lowering in `.sjm` using `Buffer`.
3. Integrate Component 7 lowering and Component 8 emitter/COFF/PE with file output.
4. Build Stage 1 from compiler source with Stage 0; run it to build Stage 2; run Stage 2 to build Stage 3.
5. Record the full transcript and execute each stage on an independent behavior test.
6. Repeat in a clean environment with Rust/Cranelift/linker tools unavailable.

Until all six are done, the bootstrap status remains **BLOCKED**.
