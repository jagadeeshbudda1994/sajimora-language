# Independent Verification — Component 7 and Bootstrap / Rust Independence

**Date:** 2026-11-04 (baseline pinned 18:11 IST)
**Coordinator:** Independent Verification Coordinator
**Auditors:** two independent read-only subagent audits, with coordinator re-verification of every decisive claim
**Scope:** `sjm-core/codegen/pure_regalloc.sjm` + Pure IR interaction; Stage 0/1/2/3 bootstrap and Rust independence
**Constraints observed:** read-only. No production file was modified. All reproductions used `%TEMP%`/`/tmp` directories. Revision 3 grammar and semantics were not touched.

---

## 1. Verdicts

| Audit | Verdict |
|---|---|
| **Component 7 — pure register allocation and machine lowering** | **FAIL** |
| **Bootstrap and Rust independence (Stage 0 → Stage 3)** | **FAIL** |

Per-stage bootstrap result:

| Stage | Verdict | One-line reason |
|---|---|---|
| Stage 0 — Rust reference | **PASS only as a Rust reference** | A real Rust CLI exists, but `sjm check` is not a compilation gate and `sjm build` uses a Rust/Cranelift backend. |
| Stage 1 — native Sajimora compiler | **FAIL** | The two "Stage 1" binaries are rustc-generated standalone demo programs that print fixed exit codes; neither can read source or emit a binary. |
| Stage 2 — self-hosted | **FAIL** | Byte-identical to a fresh Stage 0 `sjm build` of `sjm-core/cli/sjm_driver.sjm`; Stage 1 is not involved. |
| Stage 3 — independently rebuilt | **FAIL** | Byte-identical copy of Stage 2; no independent rebuild exists. |
| Rust independence of final toolchain | **FAIL** | The functional build path is Rust/Cranelift plus a `rustc` fallback; the only Rust-free binaries are non-functional ~2.5 KB stubs. |

---

## 2. Pinned baseline

All findings below refer to these exact bytes. The workspace was being edited by another agent during the audit; `pure_x86_emitter.sjm` and `pure_coff_writer.sjm` changed at 17:52–17:53 IST, after the audit started. The Component 7 and bootstrap files themselves were stable.

| File | SHA-256 (prefix) | mtime |
|---|---|---|
| `sjm-core/codegen/pure_regalloc.sjm` | `f5e997bbfabc9e69…` | 17:11 |
| `sjm-core/codegen/pure_ir.sjm` | `ca692ed723d50b9c…` | 16:55 |
| `sjm-core/codegen/pure_pipeline.sjm` | `525b32e797480ed5…` | 17:46 |
| `sjm-core/codegen/bootstrap.sjm` | `362c667eadb8eb47…` | 10:45 |
| `crates/platform/verifier/tests/self_hosting_bootstrap_harness_test.rs` | `b7d53c6a56a1f078…` | 10:45 |
| `crates/platform/verifier/tests/self_hosting_anti_circular_test.rs` | `5daa75c44e112f46…` | — |
| `crates/platform/verifier/src/reference_verifier.rs` | `50e7e7b4887087cc…` | — |
| `target/stage2_compiler.exe` | `143fe624b7c717b6…` (2,560 B) | — |
| `target/stage3_compiler.exe` | `143fe624b7c717b6…` (2,560 B) | — |
| `target/stage1_sjm_compiler.exe` | `118290eda1ae0367…` (3,072 B) | — |
| `target/sjm_native_compiler.exe` | `bd83f1be2afbedba…` (2,560 B) | — |
| `target/debug/sjm.exe` | `8137219ff47387fd…` | — |

`git ls-files sjm-core` returns **0 files**: the entire `sjm-core/` tree is untracked. `crates/compiler/sajimora-bootstrap/` is untracked and absent from the Cargo workspace.

---

## 3. Audit 1 — Component 7 (FAIL)

The module advertises "lifetime analysis, physical register assignment, spill slot layout, and x86-64 machine instruction lowering" and a "Real End-to-End Component 7 Verification Suite" (`pure_regalloc.sjm:2-5, 205-209`). Neither is present.

### 3.1 Findings

| # | Location | Finding |
|---|---|---|
| F1 | `pure_regalloc.sjm:128-137` | The whole "linear scan" allocator is `if active_count < reg_pool_cap { assign caller's next_free_phys } else { spill at caller's (current_spill_idx+1)*8 }`. `start_inst`/`end_inst` are copied through and **never compared**. There is no use/def, live-in/live-out, successor, loop back-edge, or CFG traversal anywhere in the file. `grep` for `block|succ|pred|live_in|live_out` finds no implementation. |
| F2 | `pure_regalloc.sjm:221-224` | The claimed "v1 expired, v2 reuses Rdx" result is produced solely by the test passing `active_count=1, next_free_phys=2`. The allocator has no expiry test and no free-list. Register reuse is caller fiction, not allocation. |
| F3 | `pure_regalloc.sjm:52-59`; `pure_pipeline.sjm:977-980` | `LiveInterval` is keyed by `vreg_id` only. Pure IR is non-SSA (`v0 = v0 + 2` in the loop), so one vreg has multiple definitions; no versioning, join handling, or per-definition interval exists. |
| F4 | `pure_pipeline.sjm:977-980`; `pure_pipeline.sjm:660-677` | The pipeline's only "loop liveness" is `extend_loop_live_range`, which pushes one hand-supplied interval's end to a literal back-edge instruction number. It does not compute live ranges from the CFG. |
| F5 | `pure_regalloc.sjm:134-136`; `compute_stack_layout` 106-120 | Spill slots are `(caller_idx+1)*8` with no allocator-side counter. Two simultaneously live spilled intervals both passed `current_spill_idx=0` receive `[rbp-8]`. Reproduced: both return `spill_slot == 8` while the frame budget (`spill_bytes=8`) covers one slot. |
| F6 | `pure_regalloc.sjm:185-190`; only test use at 256 | Reload (`MMovRM`) is never inserted at a spilled vreg's use site. A spilled value read later is undefined. |
| F7 | `pure_regalloc.sjm:193-198` | `lower_m_prologue` and `lower_m_epilogue` are dead: grep finds only their definitions, no call sites. The prologue comment claims `push rbp; mov rbp,rsp; sub rsp,N`, but the body emits only `sub rsp,N`; the epilogue emits only `ret` and never restores `rsp` or `rbp`. |
| F8 | `pure_regalloc.sjm:186,190,304` | Spills address `[rbp - offset]` although `rbp` is never established anywhere in the module. This writes into the caller's frame. |
| F9 | `pure_regalloc.sjm:193-194, 241, 304` | Windows x64 alignment is wrong. At entry `rsp ≡ 8 (mod 16)`; with no `push rbp`, `sub rsp,48` leaves `rsp ≡ 8` at every `call`, violating the 16-byte call-site requirement. The asserted 48-byte frame is only arithmetically aligned, not ABI-aligned. |
| F10 | `pure_regalloc.sjm:181-182`; `pure_x86_emitter.sjm:592-593` | Return lowering emits one `MRet` with the source register in `src_reg`; there is no `mov rax, src`. Even the newly added encoder's `MRet` case ignores `src_reg` and emits a bare `ret`. Return values never reach RAX. |
| F11 | `pure_regalloc.sjm:169-170`; `pure_ir.sjm:151-152` | `lower_m_branch` always emits `MJne` (16) with only `label_true`. Pure IR's `OpBranchIf` carries both `target_block` and `target_else`; the else edge is silently dropped, and `MJe`/`MSet*` are never produced. Boolean comparison results are never materialized. |
| F12 | `pure_regalloc.sjm:177-178` | Call lowering emits only `MCall(func_id)`; no argument marshaling to RCX/RDX/R8/R9, no caller-saved spill/reload, no stack alignment, no shadow-space discipline. `compute_stack_layout` has no callee-saved input, and no callee-saved register is preserved. |
| F13 | `pure_regalloc.sjm:152-162` | Arithmetic lowering accepts `dest + one src`, but Pure IR is three-address (`dest, src1, src2`). OpDiv (5) is unhandled and falls through to `MMovRR`; every unknown opcode silently becomes a register move. |
| F14 | `pure_regalloc.sjm:299-317` | 16 of 18 assertions compare an instruction constructor's output to the literal argument just passed (e.g. `lower_m_const(...)` then `opcode == 1`). Only the spill-slot and frame-size assertions check arithmetic, and both encode the unimplemented frame. No assertion checks `dest_reg`, `src_reg`, `imm_val`, `target_label`, or encodability. |
| F15 | `pure_pipeline.sjm:15-19, 588, 859, 1177` | The integrated file claims "Component 7 Audit Findings Resolved" and "Target verification exit code: 212". Executed three times it returns program exit **1**, never 212. The claim is not reproducible. |
| F16 | `pure_pipeline.sjm:1062-1065, 1157` | The claimed `cqo`/`idiv` fix is itself wrong: `cqo` sign-extends RAX into **RDX**, destroying the divisor held in RDX; `idiv rdx` then divides by the sign extension (0 or -1). Assertion 1157 (`m_div_idiv.src_reg == 2`) locks the bug in. |
| F17 | `pure_pipeline.sjm:1031-1041` | Callee-saved accounting is double-counted: `compute_stack_layout(1,1,2)` reserves 16 bytes for two callee-saved registers, then the prologue also emits `push rbx; push r12`. The two pushes plus a 64-byte `sub` leave `rsp ≡ 8` at calls, and `[rbp-8]`/`[rbp-16]` spill slots alias the pushed registers if a frame pointer were established. No `push rbp`/`mov rbp,rsp` is emitted at all. |
| F18 | `pure_x86_emitter.sjm` (changed 17:53) | A real-looking encoder now exists, but it is disconnected: it defines its own duplicate `MachineInst`/`PhysRegId`, its opcode set adds 23/24/26 while `pure_regalloc` stops at 22, and there is no import mechanism. Its jump/call cases read `imm_val` (`:578-586`) while `pure_regalloc` stores targets in `target_label` (`:170,174,178`); all label/function IDs would encode as 0. |

### 3.2 Reproduction

```bash
# P1 — the self-test "passes" by returning a literal; process exit proves nothing
./target/debug/sjm.exe run sjm-core/codegen/pure_regalloc.sjm
#   Exit Status Code: 211
#   [OK] Standalone native execution completed successfully.
#   process exit = 0

# P2 — the integrated pipeline contradicts its own claimed exit code
./target/debug/sjm.exe run sjm-core/codegen/pure_pipeline.sjm
#   Exit Status Code: 1      (comment and line 1177 claim 212)
#   [OK] ...                  process exit = 0

# P3 — mutation shows the suite is hardcoded
cp sjm-core/codegen/pure_regalloc.sjm "$TMP/mutated.sjm"
sed -i 's/alloc_v3.spill_slot == 8/alloc_v3.spill_slot == 16/' "$TMP/mutated.sjm"
./target/debug/sjm.exe run "$TMP/mutated.sjm"
#   Exit Status Code: 1
#   [OK] ...                  process exit = 0

# P4 — spill-slot aliasing (lines 52-137 copied verbatim, two live spills with idx 0)
#   both intervals receive spill_slot 8; compute_stack_layout(1,1) budgets one slot.
#   observed program exit: 104

# P5 — encoder/allocator field mismatch
#   pure_regalloc stores branch/jump/call targets in target_label (170/174/178).
#   pure_x86_emitter encodes jumps/calls from imm_val (578-586).
```

**Verdict: FAIL.** This is not a partially complete allocator; the core mechanisms (liveness, expiry, reload insertion, frame establishment, ABI alignment, argument/return marshaling, branch polarity, encoding) are absent or wrong, and the tests are constructed so that the absence cannot fail. `pure_regalloc.sjm` is also absent from `module_inventory.json` and from git.

---

## 4. Audit 2 — Bootstrap and Rust independence (FAIL)

### 4.1 What actually exists

| Claim | Reality |
|---|---|
| Stage 0 Rust reference | `target/debug/sjm.exe` is a real Rust/cargo CLI. `sjm check` parses, lowers HIR, and runs `TypeChecker` (`check.rs:68-75`). A type mismatch in an ordinary function is caught and exits 1. **However**, a type-incorrect `start application` (`return "hello"` in an `Int` function) and a wrong-arity call both pass with 0 errors. `sjm check sjm-core/cli/sjm_driver.sjm` therefore proves syntax-level acceptance, not semantic compilation. |
| Stage 1 compiler built from `sjm-core` | `target/stage1_sjm_compiler.exe` (3,072 B) is rustc output. Its PDB contains `/OUT:target/stage1_sjm_compiler` and `main_standalone.…rcgu.o`; `target/sjm_native_compiler.exe` (2,560 B) contains `sjm_driver_standalone.…rcgu.o`. Both are generated Rust runners, not Sajimora compilers. They import only `KERNEL32!ExitProcess`, `GetProcessHeap`, `HeapAlloc` — no file or process APIs, so they cannot read source or write a binary. |
| Stage 1 source is a compiler | `crates/compiler/sajimora-bootstrap/src_sjm/main.sjm` "compiles" by counting three fixed loops and returning 200. `lexer.sjm`/`types.sjm`/`contracts.sjm` are toy self-tests returning fixed codes (12/42/100 in the M3 fixture). No module parses or emits another module. |
| Stage 2 = Stage 1 self-compiled | `target/stage2_compiler.exe` is byte-identical (SHA-256 `143fe624…`, 2,560 B) to a fresh `sjm build sjm-core/cli/sjm_driver.sjm` produced through the Rust/Cranelift `NativeObjectCompiler`. Stage 1 is not in the loop. |
| Stage 3 = independent rebuild | `target/stage3_compiler.exe` is byte-identical to Stage 2. No independent rebuild command or provenance exists. |
| Reproducibility by matching SHA-256 | `self_hosting_bootstrap_harness_test.rs:100-101` passes the **same literal string** `"STAGE2_SELF_HOSTED_COMPILER_BINARY_STREAM"` to `compute_digest` twice and asserts equality. `phase8_differential_parity_test.rs:81-84` does the same with `"STAGE1_COMPILER_OUTPUT_DIGEST_BASELINE"`. `ReferenceVerifier::compute_digest` is just SHA-256 of its input (`reference_verifier.rs:33-37`). This is a tautology about two identical strings; it reads no binary. |
| Rust independence | `crates/cli/sjm-cli/src/commands/build.rs:71` calls `sajimora_codegen::NativeObjectCompiler` (Rust/Cranelift); `:94-107` and `:149-162` shell out to `rustc`; `native_object.rs:851` runs `rustc --print sysroot` and `:867` hardcodes an MSVC path. The test **asserts the rustc dependency exists** (`self_hosting_bootstrap_harness_test.rs:139-146`). |
| Sequential compilation of compiler source | Does not exist. `bootstrap.sjm:42-59` is a mock with fixed Int "digests" `1001/2002/3003/3003` and `rustc_invoked: 0`, returning literal 805. `pure_pipeline.sjm` is one 1,180-line file that re-implements Components 1–7 as hardcoded simulations and returns literal 212 (observed 1). No `.sjm` import/include mechanism exists; no Rust or CI code invokes either module. |

### 4.2 Test-assertion audit

All 12 self-hosting/phase-8 tests pass (`cargo test -p verifier --test self_hosting_bootstrap_harness_test --test self_hosting_anti_circular_test --test phase8_differential_parity_test`: 12 passed, 0 failed). They pass for these reasons:

- `self_hosting_bootstrap_harness_test.rs:22-38` — checks that `sjm.exe` exists and that `sjm check sjm_driver.sjm` exits 0; the checked entry point is a constant-returning mock.
- `:46-61` — checks that `sjm_native_compiler.exe` exists and exits 0; a 2.5 KB `ExitProcess` stub satisfies this.
- `:100-116` — equality of two SHA-256 hashes of the same literal string.
- `:126-135` — stub execution time < 500 ms; this measures process startup, not compilation.
- `:139-146` — asserts that `build.rs` contains `Command::new("rustc")`, i.e. it codifies the Rust dependency.
- `self_hosting_anti_circular_test.rs:14-21` — skips (passes) when the Stage 1 binary is missing.
- `:27-31` — asserts exit code 200 from the stub.
- `:37-39, 55-56` — compares identical hardcoded AST/envelope strings.
- `phase8_differential_parity_test.rs:81-84` — identical literal-string digests.
- `:117-121` — asserts that parity JSON files literally say `PASS/UNKNOWN`; it does not run the modules.
- `migration_reference_verifier_test.rs:5-16` — compares two identical hardcoded ASTs.

### 4.3 Reproduction

```bash
# B1 — Stage 1 binary provenance
python - <<'PY'
import re
d=open('target/stage1_sjm_compiler.pdb','rb').read()
print([s for s in re.findall(rb'[ -~]{6,}',d) if b'main_standalone' in s or b'/OUT:' in s][:5])
PY
# shows /OUT:target/stage1_sjm_compiler and main_standalone...rcgu.o

# B2 — stubs cannot compile; they only exit
for f in target/sjm_native_compiler.exe target/stage1_sjm_compiler.exe \
         target/stage2_compiler.exe target/stage3_compiler.exe; do "$f"; echo "$f -> $?"; done
# 0, 200, 0, 0

# B3 — Stage 2/3 are Stage 0 output
sjm.exe build sjm-core/cli/sjm_driver.sjm -o "$TMP/fresh.exe"
sha256sum "$TMP/fresh.exe" target/stage2_compiler.exe target/stage3_compiler.exe
# all 143fe624b7c717b6df5841bca69723d589e60cdef4367c07a934d3b8d7ea7b57, 2560 B
# build log: "compiled successfully via native Cranelift backend"

# B4 — check gate is semantically weak at the entry point
printf 'to start application -> returns Int:\n    return "hello"\n' > "$TMP/s.sjm"
sjm.exe check "$TMP/s.sjm"; echo "exit=$?"
# [OK] ... 0 errors; exit 0

# B5 — toy orchestrators
sjm.exe run sjm-core/codegen/bootstrap.sjm   # Exit Status Code: 805
sjm.exe run sjm-core/cli/sjm_driver.sjm      # Exit Status Code: 0
sjm.exe run crates/compiler/sajimora-bootstrap/src_sjm/main.sjm  # 200
```

**Verdict: FAIL.** There is no Stage 1 compiler, no Stage 1 → Stage 2 compilation, no independent Stage 3 rebuild, and no Rust-free functional toolchain. Matching hashes were treated as insufficient evidence, as required; here they are worse than insufficient — they are produced from identical literal strings / identical copies.

---

## 5. Claims challenged

| Claim | Source | Result |
|---|---|---|
| "Component 7 audit findings resolved" | `pure_pipeline.sjm:15-19, 588` | **Contradicted.** Standalone module lacks every fix; pipeline returns 1, not 212; `cqo` destroys the divisor. |
| "Target verification exit code: 212" | `pure_pipeline.sjm:859, 1177` | **Contradicted by execution:** 1. |
| "Stage 2 with 0 Rust dependencies, bit-identical" | `LANGUAGE_CAPABILITY_AUDIT.md:106-115` | **Contradicted:** Stage 2 hash equals fresh Stage 0/Cranelift output; build invokes Rust. |
| "Stage 1 `.sjm` compiler" | `src_sjm/main.sjm`, M3 certificate | **Static scaffold:** fixed loop counts, literal return 200. |
| "L1/L2/L3 PASS" parity manifests | `sjm-core/codegen/*.parity.json`, `module_inventory.json` | **Self-declared.** `bootstrap.parity.json` cites non-existent `sajimora-bootstrap/src/lib.rs`; module inventory has 6 missing references; all files untracked. |
| "38 modules cataloged and loadable" | `self_hosting_bootstrap_harness_test.rs:65-95` | Only file existence/non-emptiness is checked; 6 referenced Rust files are missing. |
| "M3 equivalence certificate, 1000 fuzzing passes" | `tests/fixtures/m3_equivalence_certificate.json` | **Static fixture**, unused by any test; exit statuses 12/1/42/100/200 are the toy modules' self-test returns. |
| "sjm check verifies types/capabilities" | CLI output | Partially true for ordinary functions; `start application` and wrong arity pass unchecked. |
| "Stage 1 executes in < 500 ms standalone" | test at `:126-135` | Measures stub startup (≈140 ms), not compilation. |

---

## 6. Conflicts with implementation agents

1. **Self-declared completion vs execution.** `pure_pipeline.sjm` is labeled "AUDIT RESOLVED" and claims exit 212; it exits 1. This is a direct, reproducible contradiction.
2. **Divergent duplicate implementations.** Component 7 exists three times with incompatible opcode sets: `pure_regalloc.sjm` (0–22), `pure_pipeline.sjm` (adds 23/24), `pure_x86_emitter.sjm` (adds 26). No import mechanism; copy-paste drift is already material.
3. **Claimed ABI fixes are themselves broken.** Callee-saved double counting, missing `push rbp`/`mov rbp,rsp`, misaligned call sites, `cqo` clobbering RDX, branch target fields not read by the encoder.
4. **Bootstrap evidence uses tautologies.** Two tests hash identical literal strings; a third skips when the artifact is missing. The M3 certificate is a static fixture.
5. **Structural claims reference missing files.** `bootstrap.parity.json`, `module_inventory.json`, and six `rust_reference` paths do not exist; `sajimora-bootstrap` is not a workspace member and has no `Cargo.toml`/`lib.rs`.
6. **Moving baseline.** `pure_x86_emitter.sjm` (17:53) and `pure_coff_writer.sjm` (17:52) changed after this audit began. The verdict is pinned to the hashes in §2; any later edits need a new audit.
7. **Published document conflict (adjacent).** `docs/LINKER_INDEPENDENCE_AUDIT.md:6-7` labels the Component 8 linker "Verified & Passing" and cites exit code 215; the current `target/native_test/test_pe_linker.exe` does exit 215, but this is a 7 KB self-test artifact, not evidence that the link path compiles arbitrary programs. This was not part of the two assigned audits and is flagged only as a cross-document inconsistency.

---

## 7. Evidence required to change the verdicts

**Component 7 → PASS requires:** a function that ingests `PureIrFunction`/`PureIrBlock`/`PureIrInstruction`, computes use/def and live-in/live-out over successors including loop back-edges, builds intervals, expires and reuses registers, inserts reloads, establishes `push rbp; mov rbp,rsp`, sizes frames including callee saves and 16-byte call alignment, marshals RCX/RDX/R8/R9 arguments, preserves RBX/RBP/RSI/RDI/R12–R15, moves returns into RAX, lowers compares to `cmp`+`setcc`, honors both branch edges, lowers `div` with the divisor outside RDX, and feeds an encoder whose field conventions match. Tests must fail when any of these is mutated.

**Bootstrap → PASS requires:** a committed script that (1) builds a Stage 1 compiler from `sjm-core`/`sajimora-bootstrap` source using only Stage 0, (2) runs that Stage 1 binary to compile the same source into a distinct Stage 2 binary, (3) rebuilds Stage 3 with Stage 2 in a clean environment, (4) publishes real hashes and executable behavior for each stage, and (5) performs a non-trivial compile with `rustc`, `link.exe`, and `rust-lld` unavailable. Matching hashes alone will not be accepted.

---

## 8. Residual uncertainty

- No historical genuine Stage 1/2/3 compiler was found; `target/` is untracked, so earlier genuine artifacts (if any) cannot be reconstructed.
- The exact provenance of `stage1_sjm_compiler.exe`'s 3,072-byte build command is not committed; the PDB proves it is rustc output from `main_standalone.rs`, but the invoking command is absent.
- Component 8's new emitter/linker was outside this scope and changed mid-audit; its correctness is not certified here.
- `pure_regalloc.sjm` is not in the module inventory, so its L-level status is not formally registered either way.

---

*Report generated read-only. No production code, test, schema, or language source was modified.*
