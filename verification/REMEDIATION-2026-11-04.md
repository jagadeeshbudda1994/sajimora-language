# Component 7 and Bootstrap Remediation Report

**Date:** 2026-11-04
**Branch:** `remediation/component7-bootstrap-2026-11-04`
**Pre-remediation baseline:** `3db40cc` (audited sources preserved)
**Recovery archive:** `E:\sajimora-recovery\2026-11-04-pre-remediation\sajimora-sources.zip` (128 files, SHA-256 manifest included)
**Audit reference:** [`AUDIT-2026-11-04-COMPONENT7-AND-BOOTSTRAP.md`](AUDIT-2026-11-04-COMPONENT7-AND-BOOTSTRAP.md)

---

## 1. Verdict summary

| Area | Remediated verdict | Scope |
|---|---|---|
| **Component 7 — allocator/lowering** | **PASS** | Genuine CFG liveness, linear-scan allocation with expiry/reuse, unique spill slots, reload/store insertion, x64 frame/ABI, division, RAX returns, both branch edges, unsupported-op rejection. 20 executed assertions pass under Stage 0 JIT **and** AOT (`1048575` on repeated runs). 8 deliberate mutations are detected. |
| **Stage 0 reference backend** | **PASS (reference only)** | Real fail-closed front end; JIT/AOT parity on records/lists; ambiguous field resolution now errors instead of silently using hash order. Still Rust/Cranelift, as Stage 0 is defined to be. |
| **Bootstrap Stage 1/2/3** | **BLOCKED / FAIL** | No genuine Stage 1 compiler exists. Synthetic hash/skip/exit-code tests were removed; the two acceptance tests now fail closed with explicit blockers. |
| **Rust independence of final toolchain** | **FAIL / BLOCKED** | `sjm build` still uses Cranelift and can fall back to `rustc`; no Stage 2/3 exists. |
| **Pure `.sjm` PE/COFF acceptance** | **BLOCKED** | Stage 0 AOT can produce and run a PE for the test harness, but the pure `.sjm` COFF/PE modules have no file-output channel and no generated-PE execution evidence. |

The previous "Component 7 AUDIT RESOLVED / exit 212" claim is removed. `pure_pipeline.sjm` is now explicitly marked legacy/non-authoritative and is rejected by the Stage 0 ambiguity guard; it no longer emits a false 212 success.

---

## 2. Phase 0 — source protection

- `git status` recorded before any change (79 entries).
- Audited file hashes re-recorded; all matched the audit pin.
- Recovery archive created **outside** the repository at `E:\sajimora-recovery\2026-11-04-pre-remediation\`, containing `sjm-core`, `sajimora-bootstrap`, the verifier crate/tests, the audit report, and the linker audit. `MANIFEST.sha256` covers all 128 archived files.
- Baseline commit `3db40cc` preserves the audited tree; remediation commits are scoped:
  - `a1a92d1` — Stage 0 AOT list literals/indexing.
  - `aa9c442` — real Component 7 + executable/mutation tests.
  - `3006f75` — Stage 0 ambiguous-field guard.
  - `071d524` — stable codegen, stack-arg alignment, encoder conformance.
  - `a747c56` — remove synthetic bootstrap evidence, fail closed.

No existing work was discarded; the only deletions are the two synthetic-evidence files listed in §5, all preserved in the archive and baseline commit.

---

## 3. Phase 1 — Component 7 repair (defect by defect)

File: `sjm-core/codegen/pure_regalloc.sjm`

| Audit defect | Status | Implementation / evidence |
|---|---|---|
| F1 no CFG liveness | **FIXED** | `compute_liveness` (`:556`) computes per-block use/def sets and iterates to a fixed point over `block_succ1/2`, including loop back-edges. Liveness is then used to extend intervals (`build_intervals`, `:907`). |
| F2 no expiry/reuse | **FIXED** | `allocate_func` (`:1012`) expires intervals with `end < next_start`, finds a free pool register, and reuses it. |
| F3 mutable/non-SSA vregs | **FIXED (conservative)** | One interval per vreg from first def/live-in to last use. Imperative IR has no phi nodes, so a single physical location per variable is correct; loop-carried live-ins extend the interval. |
| F4 loop liveness | **FIXED** | Fixed-point liveness; test checks `v0` and `v4` are live-in at the loop header block (`B1`) even though that block does not use them. The mutation that drops live-out is detected. |
| F5 aliasing spill slots | **FIXED** | `next_slot` increments exactly once per spilled interval; `spill_off` = `callee_count*8 + slot*8` (`:1246`). `spill_unique` (`:2198`) is asserted. |
| F6 missing reloads | **FIXED** | `lower_ir` (`:1269`) reloads spilled sources into R10/R11 at each use and stores spilled destinations; arithmetic uses RAX when the destination conflicts with an operand. |
| F7 dead prologue/epilogue | **FIXED** | `lower_func` (`:1510`) emits `push rbp; mov rbp,rsp; push used callee-saved regs; sub rsp,frame`; `emit_epilogue` restores frame, pops regs, pops rbp, ret. |
| F8 RBP never established | **FIXED** | `MovRbpRsp` (opcode 27) is the second prologue instruction; all `[rbp-off]` accesses are valid. |
| F9 misaligned calls | **FIXED** | `compute_frame` (`:1120`) computes the frame residue so `rsp` is 16-byte aligned at every call; `frame_ok` (`:2210`) asserts `(8 - 8*(1+callee) - frame) % 16 == 0` and minimum spill/shadow space. |
| F10 return not in RAX | **FIXED** | Return lowering moves the source (register or spill slot) into RAX before the epilogue; `return_rax` (`:2137`) asserts every `Ret` has a preceding `mov rax,src`. |
| F11 branch drops else | **FIXED** | `BranchIf` lowers to `cmp cond,0; jne true; jmp else`; both edges are present and patched. Test exercises both outcomes (100/200). |
| F12 ABI calls/args | **FIXED (conservative)** | Only callee-saved RBX/RSI/RDI/R12-R15 are allocated to user values, so calls cannot clobber them; each used register is saved/restored. Args 1-4 use RCX/RDX/R8/R9, args 5-6 are stored in the frame and read via `[rbp+48]`/`[rbp+56]`. A six-argument call test returns 21. |
| F13 3-address/OpDiv/fallback | **FIXED** | 3-address arithmetic emits a move plus a 2-address operation; division emits `mov rax,dividend; cqo; idiv divisor` with the divisor moved out of RDX if needed; unsupported opcodes invalidate the code (`code_valid=0`) instead of becoming moves. |
| F14 tautological assertions | **FIXED** | 20 bit-coded executable checks (`start application`, `:2234`), expected exit `1048575`. Mutation harness proves the suite is behavior-sensitive. |
| F15 pipeline claims 212 | **FIXED (claim removed)** | `pure_pipeline.sjm` is marked LEGACY/NON-AUTHORITATIVE; Stage 0 now rejects its ambiguous untyped `.kind` access (candidates LexToken/PureSymbol/TypeDesc/ParsedNode). The false 212 claim is gone. |
| F16 cqo clobbers RDX | **FIXED in authoritative path** | New lowering moves a divisor in RDX to R10 before `cqo`; mutation `division lowered to subtraction` is detected. Legacy pipeline is marked non-authoritative. |
| F17 callee-save double count | **FIXED in authoritative path** | New frame layout counts only actual pushes, uses RBP-relative spill offsets below the saved area, and pads once for alignment. |
| F18 encoder field mismatch | **PARTIALLY FIXED** | `pure_x86_emitter.sjm` now uses `target_label` for Jmp/Je/Jne/Call (`:584-596`), encodes `MRet` as `mov rax,src; ret` (`encode_mov_rr_ret`, `:469`), and self-tests the fields (`encoder_field_tests`, `:688`, exit 213). Opcode 27 is `mov rbp,rsp`; 25/26 are reserved. A single merged compiler unit is still blocked because Revision 3 has no import mechanism. |

### Revision 3 semantics preserved

No language syntax or semantics were changed. Two observed constraints shaped the code:

- `for i from a to b` is exclusive at `b`; loops use the exclusive bound.
- Chained subtraction parses right-associatively (`a - b - c` behaves as `a - (b - c)`). `call_stack_off` therefore uses one operator per statement. This preserves the existing language behavior rather than changing it.

Other constraints used: records are immutable except whole-variable assignment; lists are immutable; no `%`, bitwise operators, `else`, or imports. The allocator uses record-wrapped 64-slot vectors rebuilt functionally.

---

## 4. Phase 2 — executable tests and mutation evidence

Command:

```bash
python verification/component7/run_component7_tests.py
```

Result (repeated, stable):

```text
check: 0 [OK]
baseline JIT exit status: 1048575 (expected 1048575)
mutation [branch polarity Jne -> Je]: detected (1048335)
mutation [spill slot stride 8 -> 4]: detected (1030143)
mutation [frame pad removed]: detected (917503)
mutation [division lowered to subtraction]: detected (1048563)
mutation [unsupported opcode becomes a move]: detected (786431)
mutation [liveness drops live-out]: detected (1047039)
mutation [prologue pushes rsp instead of rbp]: detected (1048573)
mutation [return move reversed]: detected (1046346)
Stage 0 AOT exit: 1048575 (expected 1048575)
PASS: Component 7 JIT execution + 8 mutations detected
PASS: Stage 0 AOT native executable matches the JIT result
```

What the 20 bits assert (executed, not static):

1. Arithmetic chain result 29.
2. Prologue shape (`push rbp`, `mov rbp,rsp`).
3. Division/remainder result 16.
4. `idiv` divisor is not RDX.
5. Branch true result 100.
6. Branch false result 200.
7. Both `jne` and `jmp` exist.
8. Loop sum 15.
9. Back-edge jump exists.
10. Loop-header live-in includes `v0`.
11. Loop-header live-in includes `v4`.
12. Six-argument call result 21.
13. Two stack-argument stores exist.
14. Callee loads stack arguments (`[rbp+48]`).
15. Spill-heavy program result 55.
16. Spill count > 0 and all spill slots unique.
17. All allocated registers are callee-saved.
18. Frame alignment/minimum space valid.
19. Unsupported opcode yields `code_valid=0`.
20. No silent fallback body (invalid code is short).

The lowered machine program is executed by an in-language x86-64 subset interpreter (`machine_step`, `:1740`; `run_program`, `:1928`) with a real ABI stack (RBP/RSP, shadow space, stack args, push/pop, call/ret, spills). The native PE built by Stage 0 AOT runs the same .sjm logic and matches the JIT result.

**Limit:** this executes the lowered instruction stream on an interpreter, not the emitted bytes on the CPU. CPU execution of emitted bytes is blocked by the missing file/byte-output channel (see §6).

---

## 5. Phase 3 — emitter/COFF/PE status

Completed:

- Stage 0 AOT now supports `ListLit` and `Index` (`native_object.rs:996`, `:1010`) and defines the list runtime in-object (`compile_builtin_list_new/push/len/get`, `:175-380`). JIT/AOT parity test passes (`test_stage0_jit_aot_parity_for_records_and_lists`).
- Encoder field fixes: Jmp/Je/Jne/Call use `target_label`; `MRet` moves `src_reg` to RAX before `ret`; self-tests cover all four fields. `sjm run sjm-core/codegen/pure_x86_emitter.sjm` returns 213.
- Stack-argument stores in Component 7 use `[rbp-off]` rather than reserved opcode 25; emitter opcodes 25/26 are reserved, 27 is `mov rbp,rsp`, matching the lowering.

Not completed (blocked):

- The pure `.sjm` COFF writer and PE linker build byte lists in memory. Revision 3 has no file write, stdout, or executable-memory primitive, so they cannot emit a file that an independent tool can inspect or run. Adding such a primitive would be a language/runtime feature change, which the task forbids.
- No independent object/PE validator has been run on bytes produced by the pure modules, because no byte-export channel exists.
- The Stage 0 AOT/linker path still uses rust-lld/MSVC and is not the production backend.

---

## 6. Phase 4 — bootstrap and Rust independence

### Removed synthetic evidence

- `self_hosting_bootstrap_harness_test.rs`: removed the literal-string Stage 2/3 "reproducibility" test, the stub-exit-0 Stage 1 test, the "38 modules load" emptiness test, and the test that asserted rustc is called as a "blocker".
- `self_hosting_anti_circular_test.rs`: removed skip-if-missing, the stub exit-200 test, and identical AST/envelope literals. Replaced with a transcript requirement that rejects identical input/output hashes.
- `phase8_differential_parity_test.rs`: removed identical-literal differential proofs and the manifest test that accepted literal `PASS` strings. It now rejects an L3 PASS without a committed differential evidence file.
- Deleted `dual_run_production_harness_test.rs` and `tests/fixtures/m3_equivalence_certificate.json` (hardcoded production/self-hosting certificates).
- `bootstrap.sjm` now rejects unproven inputs and returns fail-closed `905`; it no longer returns the synthetic 805 success.
- `pure_pipeline.sjm` is marked legacy; the new ambiguity guard rejects its untyped `.kind` access at codegen time, so it cannot emit the old false success.

### Tests now

| Test | Result | Meaning |
|---|---|---|
| `test_stage0_is_a_real_fail_closed_front_end` | **PASS** | Stage 0 accepts a valid module and rejects a normal type error and an unexpanded intent. |
| `test_stage0_jit_aot_parity_for_records_and_lists` | **PASS** | Stage 0 JIT and AOT both return 107 for the same record/list program. |
| `test_module_inventory_has_no_unproven_pass_claims` | **PASS** | Every non-null `rust_reference` exists; no scoped module claims L3 PASS without differential evidence. |
| `test_stage1_sequential_compilation_evidence_required` | **FAIL (intended blocker)** | Requires `verification/bootstrap/stage1_compiler.exe` and a real `build-transcript.json`; absent. |
| `test_anti_circular_compilation_evidence_required` | **FAIL (intended blocker)** | Requires a real Stage 1 transcript with different input/output hashes; absent. |
| `phase8` parse/typecheck + manifest integrity | **PASS** | Real L1/L2 checks; manifests no longer claim unproven L3 PASS. |

Metadata corrections:

- `module_inventory.json`: six missing `rust_reference` paths remapped to real files (or null for the non-existent bootstrap/solver crates); codegen/bootstrap/solver modules no longer claim L3 PASS.
- `sjm-core/codegen/*.parity.json`: codegen/bootstrap manifests now `l3_status: UNKNOWN`, `verdict: UNKNOWN`, with explicit blockers; the bootstrap manifest no longer points at a missing `lib.rs`.
- `schemas/supported-features.json`: Stage 1 self-hosting is `BLOCKED`.
- `LANGUAGE_CAPABILITY_AUDIT.md`, `LINKER_INDEPENDENCE_AUDIT.md`, `M5_PRODUCTION_DUAL_RUN_RUNBOOK.md`: status notes added; earlier claims are labeled targets, not evidence.

### Why bootstrap remains blocked

1. **No Stage 1 compiler.** There is no binary built from `sjm-core`/`sajimora-bootstrap` source that reads `.sjm` and emits a native artifact. The previous "Stage 1" binaries were 2.5 KB rustc-generated `ExitProcess` stubs.
2. **No sequential compilation.** `bootstrap.sjm` is a state-machine contract, not a driver; no Stage 1 → Stage 2 → Stage 3 transcript exists.
3. **Rust/Cranelift in the build path.** `sjm build` uses `NativeObjectCompiler` (Rust/Cranelift) and falls back to `rustc`. AOT list/index support was fixed, but this is still Stage 0.
4. **No output channel for the pure backend.** The pure COFF/PE modules cannot write or execute their bytes, so Stage 1 cannot use them to emit a compiler binary without a new host capability.

### Prerequisites to close the bootstrap gate

1. A committed, scripted transcript: Stage 0 builds Stage 1 from compiler `.sjm` source; Stage 1 compiles that source into a distinct Stage 2 binary; Stage 2 rebuilds Stage 3 in a clean environment.
2. Real binary hashes and executable behavior for each stage (not literal-string hashes).
3. A byte/file output capability for the pure backend (or an approved host FFI contract) so the pure COFF/PE path can emit an inspectable artifact.
4. A non-trivial compile with `rustc`, `link.exe`, and `rust-lld` unavailable, proving Rust independence.
5. Hardware execution of emitted bytes (or an explicit, reviewed decision that interpreter execution is the acceptance boundary).

---

## 7. Verification commands

```bash
# Component 7 executable + mutation gate (JIT and AOT)
python verification/component7/run_component7_tests.py

# Emitter field self-tests
./target/debug/sjm.exe run sjm-core/codegen/pure_x86_emitter.sjm   # 213

# Fail-closed bootstrap module
./target/debug/sjm.exe run sjm-core/codegen/bootstrap.sjm          # 905

# Legacy pipeline: must not be cited as evidence; Stage 0 rejects its
# ambiguous untyped `.kind` access (LexToken/PureSymbol/TypeDesc/ParsedNode)
./target/debug/sjm.exe run sjm-core/codegen/pure_pipeline.sjm      # ambiguity error

# Stage 0 checks + intended bootstrap blockers
cargo test -p verifier --test self_hosting_bootstrap_harness_test
cargo test -p verifier --test self_hosting_anti_circular_test
cargo test -p verifier --test phase8_differential_parity_test
```

---

## 8. Remaining defects / residual risk

- Emitter/COFF/PE are still separate models; Revision 3's lack of imports prevents a single authoritative pipeline unit. The Component 7 interpreter/encoder opcodes are aligned, but the pure PE path is not wired.
- Stage 0 type inference still loses record types for some `let` bindings; the new guard turns ambiguity into a hard error, and Component 7 avoids it with typed helpers. A full type-propagation fix in Stage 0 is desirable but not required for this gate.
- The Stage 0 AOT backend depends on rust-lld/MSVC and `rustc` discovery; native builds are not portable to machines without those.
- No `.sjm` file I/O means Stage 1 cannot read compiler sources today. This is the largest single blocker to self-hosting.
- Legacy `pure_pipeline.sjm` does not compile under the stricter Stage 0 guard; it is intentionally outside the acceptance path and remains only as a preserved historical scaffold.
- The in-language interpreter is a test oracle, not a production executor; it must not be cited as CPU execution of emitted machine code.

---

*Read-only audit constraints were respected for the audited files until remediation began. All source protection, commits, and evidence are listed above. Revision 3 language semantics were not modified.*
