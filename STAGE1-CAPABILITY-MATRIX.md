# Stage 1 Capability Matrix

**Date:** 2026-11-04
**Repository:** `E:\sajimora`
**Branch:** `remediation/component7-bootstrap-2026-11-04`
**Scope:** Determine whether Revision 3 can express a genuine Stage 1 compiler that reads its own `.sjm` source, emits a distinct compiler artifact, and supports Stage 1 → Stage 2 → Stage 3.

**Result:** Stage 1 is **BLOCKED** at the host-interface and frontend boundary. No Stage 1 compiler was fabricated. The exact limitations and evidence are below.

> **Foundation update (2026-11-04):** Rows 1-3 (source input, artifact output,
> dynamic buffer) are now **PASS** through the Stage 0 host extension
> (`host_read_file`, `host_write_file`, `host_buf_*`), tested under JIT and
> Windows AOT. See `RUNTIME-CAPABILITY-MATRIX.md`, `BOOTSTRAP-HOST-ABI.md`, and
> `BOOTSTRAP-FOUNDATION-TESTS.md`. The Stage 1 verdict remains **BLOCKED**:
> the real source-driven frontend, Stage 1 compiler, pure Stage 1/2/3 runtime,
> Linux AOT host I/O, and sequential transcript are still missing.



---

## 1. Definitions

- **Stage 0:** the Rust/Cranelift toolchain (`target/debug/sjm.exe`). It may build a native executable from one `.sjm` file.
- **Stage 1:** a compiler written in `.sjm`, produced by Stage 0 from `.sjm` source, which can read the same compiler source and emit a distinct Stage 2 executable.
- **Stage 2/3:** repeated self-compilation generations.
- **Artifact:** a persisted executable/file, not an in-memory value or an exit code.

A capability is listed as **PRESENT** only when executable evidence exists. Parsed-but-ignored syntax is **NOT PRESENT**.

---

## 2. Stage 1 capability requirements

| # | Capability | Required for Stage 1 | Revision 3 status | Consequence |
|---|---|---|---|---|
| 1 | Read source bytes from a file | Compiler input | **MISSING** | Stage 1 cannot read its own source. |
| 2 | Read source bytes from stdin/argv/env | Alternative input | **MISSING** (`read env` parsed, not lowered) | No alternative input channel. |
| 3 | Dynamic byte buffer (append/get/len) | Lexer/parser/artifact construction over arbitrary source | **MISSING** | Lists are immutable and fixed at literal construction; no push/index assignment. |
| 4 | File output (write bytes) | Persist Stage 2/3 artifacts | **MISSING** | Compilation cannot produce a persisted artifact. |
| 5 | Stdout/stderr byte output | Alternative artifact channel | **MISSING** | User code cannot print/emit bytes; only the CLI prints its own status. |
| 6 | Reload a persisted artifact | Execute/validate Stage 2/3 | **MISSING** | No artifact to reload. |
| 7 | Execute an artifact independently | Independent stage execution | **HOST-ONLY** | The harness/OS can execute a file if one is produced; Stage 1 cannot produce one. |
| 8 | Modules/imports | Build the compiler from multiple source files | **MISSING** | One `.sjm` file per compilation; no import/use syntax. A concatenation build tool could work around this. |
| 9 | Real source-driven lexer in `.sjm` | Compile source text | **MISSING** | `pure_lexer.sjm` is a fixed token test suite. |
| 10 | Real source-driven parser in `.sjm` | Build AST | **MISSING** | `pure_parser.sjm` constructs fixed sample nodes. |
| 11 | Real source-driven type checker in `.sjm` | Validate AST | **MISSING** | `pure_typechecker.sjm` checks fixed type tuples. |
| 12 | AST/HIR → IR lowering in `.sjm` | Lower parsed source | **PARTIAL** | `pure_ir.sjm` builds fixed instruction arrays; no parser-to-IR pipeline. |
| 13 | Register allocation / spill / ABI | Backend | **PRESENT** | `pure_regalloc.sjm` is a real, tested allocator and lowering. |
| 14 | Machine encoding | Emit code | **PRESENT (partial)** | `pure_x86_emitter.sjm` encodes and self-tests; not wired to a persisted artifact. |
| 15 | COFF/PE image construction | Emit executable bytes | **PARTIAL** | `pure_coff_writer.sjm` / `pure_pe_linker.sjm` build in-memory byte lists only. |
| 16 | Persist/reload/verify artifact | Bootstrap evidence | **MISSING** | Same as rows 4-6. |
| 17 | Process/exec API | Stage invocation | **MISSING** | No spawn/exec/argv; only an integer exit code. |
| 18 | Native FFI / OS calls | File and process I/O | **DECLARATION ONLY** | `define native library` parses; codegen never uses `native_libs`; no extern call syntax. |
| 19 | Deterministic clean-environment build | Anti-circular evidence | **BLOCKED** | Stage 0 requires Rust/Cranelift and (fallback) rustc/rust-lld/MSVC; no Stage 1 exists. |

---

## 3. Evidence by capability

### 3.1 Source input is unavailable

**No `read file` syntax exists.** The parser recognizes `read secret` / `read env` (`crates/compiler/sajimora-parser/src/parser.rs:1125-1142`), but `StmtDef` has no read variant (`crates/compiler/sajimora-hir/src/hir.rs:234-271`) and the HIR statement dispatcher handles let/assign/return/if/for/expression/block only (`crates/compiler/sajimora-hir/src/lower.rs:982-1066`). There is no file-read statement.

**`read env` is parsed but not lowered.** Probe:

```sjm
to start application -> returns Int:
    read env "PATH" into p
    let q be p
    return q
```

Observed:

```
sjm check: [OK] ... 0 errors
sjm run:   Cranelift Standalone compile error: Undefined variable 'p'
```

This proves the statement is accepted syntactically but does not define a usable input value.

**The Stage 0 CLI reads the file in Rust, not in `.sjm`:** `crates/cli/sjm-cli/src/commands/run.rs:7-13` uses `std::fs::read_to_string` before compilation. That is host behavior, not Stage 1 compiler capability.

### 3.2 Artifact output is unavailable

**The only user-visible output of a compiled `.sjm` program is its integer exit code.**
- JIT: `run.rs` calls `execute_startup()` and prints the returned i64.
- AOT: `native_object.rs:602-622` reduces the startup result to I32 and calls `ExitProcess`; the generated `main` returns no data.
- There is no user print: `sjm_print_int`/`sjm_print_bool` exist only as JIT runtime symbols (`standalone.rs:119-126, 150-151`), are not registered for user calls, and are not implemented in AOT. Calling `sjm_print_int(5)` is rejected:
  `E201 unresolved external function requires explicit import and declared capabilities`.
- There is no file write, stdout byte stream, or binary/`Buffer` return type.

**Service mode is a static Rust template.** `build.rs:115-170` writes `RUNNER_TEMPLATE` (hardcoded `/health`, `/api/users` routes) and compiles it with `rustc`; the user's service body is not compiled into the generated server. It cannot serve a compiler artifact.

**Pure COFF/PE modules are in-memory only.** `pure_coff_writer.sjm` and `pure_pe_linker.sjm` build byte lists in records; there is no file write primitive to persist them. Their exit codes are self-check results, not artifacts.

### 3.3 Dynamic memory is unavailable

- `List of Int` literals are supported and indexing is readable, but lists are immutable.
- `set xs[1] to 3` is a syntax error (`expected KwTo, found LBracket`); `parse_assign_stmt` accepts only identifiers/dotted paths (`parser.rs:1113-1122`).
- `sjm_list_push(xs, 3)` is rejected as an unresolved external function (E201); `sjm_list_push` is only used internally by `ListLit` codegen (`standalone.rs:786-805`).
- Component 7 works around this with fixed 64-slot functional vectors (rebuilding lists on update), which is adequate for its bounded test programs but not for a compiler processing its own ~100 KB source.

### 3.4 The pure frontend is not a compiler

All "component" entry points are fixed test suites, not source-driven programs:

| Module | Entry point | Observed nature |
|---|---|---|
| `sjm-core/syntax/pure_lexer.sjm` | `start application` at `:325` | Constructs hardcoded tokens (`make_token(63,...)`, `parse_int_2(52,50)`, operator checks) and returns 206. No source buffer or lexer loop over input. |
| `sjm-core/parser/pure_parser.sjm` | `start application` at `:207` | Constructs fixed AST nodes from literal token kinds; no token stream input. |
| `sjm-core/hir/pure_symbol_table.sjm` | `start application` at `:117` | Fixed symbol-resolution cases. |
| `sjm-core/types/pure_typechecker.sjm` | `start application` at `:207` | Fixed type tuples; no AST input. |
| `sjm-core/codegen/pure_ir.sjm` | `start application` at `:252` | Builds fixed IR programs; no parser input. |
| `sjm-core/codegen/pure_regalloc.sjm` | `start application` at `:2234` | Real allocator over **hand-built IR arrays**; not connected to a parser. |
| `sjm-core/codegen/pure_x86_emitter.sjm` | `start application` at `:721` | Real encoder self-tests; no persisted output. |
| `sjm-core/codegen/pure_coff_writer.sjm` / `pure_pe_linker.sjm` | `:599` / `:266` | In-memory byte image self-tests. |

`pure_pipeline.sjm` claimed to integrate these, but:
- It was a hardcoded orchestration returning a constant.
- After the Stage 0 ambiguity guard, it is rejected at codegen with ambiguous untyped `.kind` access (`LexToken`, `PureSymbol`, `TypeDesc`, `ParsedNode`). It is explicitly non-authoritative.

Therefore there is no existing Stage 1 compiler core to build on.

### 3.5 Native FFI and process execution are unavailable

- `define native library Kernel32: source is "kernel32.dll"` passes `sjm check` and is silently ignored at runtime (probe returns 7).
- Codegen has **no** reference to `native_libs` (`grep` over `sajimora-codegen/src` returns none). There is no extern-function declaration or call form.
- No `spawn`, `exec`, `argv`, `stdin`, or `stdout` primitive exists in the language.

### 3.6 Stage 0 `run` is fail-open on parse errors

`run.rs` lowers HIR and typechecks, but does not call the parser's error check. A file beginning with `import other` produces parse errors under `sjm check`, yet `sjm run` still executed and returned 7. A bootstrap harness must use `sjm check` and verify runtime behavior; it must not treat `sjm run` alone as fail-closed evidence.

---

## 4. Smallest viable Stage 1 analysis

A genuine Stage 1 compiler that compiles *the same compiler source* needs all of:

1. **Input:** read the compiler source from a file (or stdin/argv/env).
2. **Dynamic buffer:** hold arbitrary source, tokens, AST, IR, and output bytes.
3. **Output:** write the Stage 2 artifact and reload it.
4. **Frontend:** a real lexer/parser/type-checker/lowering for the language subset used by the compiler source.
5. **Backend:** machine encoding + executable image generation (Component 7/8 are usable but not integrated).
6. **Build contract:** a single-file assembly/import mechanism for the compiler source.

Rows 1-3 are **not expressible in Revision 3 today**. Rows 4-6 are large implementation work that cannot be validated without rows 1-3. A bounded "toy" compiler over fixed arrays would not be able to compile its own source, so it would not be Stage 1.

**Decision:** stop at the boundary. Do not fabricate a Stage 1 binary, transcript, or hash. The smallest legitimate next step is the host interface proposed in `BOOTSTRAP-REPRODUCIBILITY.md`, kept separate from compiler semantics.

---

## 5. What is already usable

- **Component 7:** real CFG liveness, linear scan, spills, x64 ABI lowering, executable interpreter tests, 8 mutation detections; JIT/AOT parity at exit mask `1048575`.
- **Encoder:** field conformance, `target_label` for control flow, `MRet` → RAX, self-tests return 213.
- **Stage 0 AOT:** list literals/indexing and list runtime implemented; JIT/AOT parity test passes.
- **Pure COFF/PE:** byte image construction logic exists, but cannot be persisted or independently validated.

These are necessary but not sufficient. They do not constitute Stage 1.

---

## 6. Verdict

| Requirement | Status | Evidence |
|---|---|---|
| Stage 0 → Stage 1 | **BLOCKED** | No source input or artifact output; no real frontend. |
| Stage 1 → Stage 2 | **BLOCKED** | No Stage 1. |
| Stage 2 → Stage 3 | **BLOCKED** | No Stage 2. |
| Independent artifact generation | **BLOCKED** | No file output channel. |
| Independent execution | **BLOCKED** | No artifact to execute. |
| Anti-circular verification | **BLOCKED** | No stage transcript. |
| Clean environment rebuild | **BLOCKED** | Stage 0 still needs Rust/Cranelift/rustc. |
| Rust fallback detection | **BLOCKED** | Final toolchain is Stage 0 Rust/Cranelift. |

No PASS is claimed for any bootstrap row.
