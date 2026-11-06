# Stage 2 Corruption Root Cause

## Statement of the defect

`verification/aggregate/native/file_stubs.asm`, `rt_read_file` push loop:

```
rf_push_loop:
    mov     r10, [rsp+50h]
    cmp     r10, [rsp+58h]     ; REX.W 64-bit compare of a DWORD-sized API output
    jae     rf_ok
```

`ReadFile`'s `lpNumberOfBytesRead` is a `LPDWORD`: it writes 4 bytes at `[rsp+58h]`. The stub
reserves 8 bytes there and then compares the loop index against the **whole qword**. Bits 32–63 of
that slot are never written by anything in `rt_read_file`, so they hold whatever the stack held
before. When the stale high dword is non-zero the bound becomes
`bytes_read + stale<<32` (measured: a 2-byte file yielded a bound of `0x100000002` =
4,294,967,298), and the loop keeps calling `rt_buf_push`, appending out-of-range read-buffer bytes
into the result list. The list doubles until a 32 MiB growth request can no longer be satisfied;
`rt_buf_push` then takes its documented abort path and the process exits with `134`.

Consequences, all observed:

- Every C7-built tool that reads a file is at risk, and the failure is **input- and
  history-dependent**, which is why small file-I/O fixtures passed while the real compiler
  modules failed: fresh stack pages read as zero, deeper call histories do not.
- The observed symptom — `rt_buf_push` seeing a "list handle" of `image_base + <large offset>` with
  `len == cap == 0x200000` — is the *result* of the runaway loop, not of a bad handle. The handle
  was self-consistent and round-trip-identical through `rt_buf_push`.

## What was NOT the cause

Machine-code emission (ops 28/29, ModRM/SIB/REX/disp, RIP-relative, call/return sequences), register
allocation and spill offsets, the record/aggregate ABI, argument handling for args 5–11, the arena
cursor/limit initialization, and `rt_buf_push`/`arena_take` arithmetic. Each was checked against the
failing binary and eliminated; the decisive cross-check is that with only the arena envelope
enlarged, the C7-built frontend reproduced Stage 1 byte-for-byte on all five output channels
(see `STAGE2-CODEGEN-FORENSIC-REPORT.md` §7).

## The fix

Authoritative source `verification/aggregate/native/file_stubs.asm`: the loop now compares the
count with its true width, and the count-width rule is documented at the top of the file.

```
    cmp     r10d, dword ptr [rsp+58h]   ; ReadFile count is a DWORD; high half is stale
```

`ml64` reassembles this to `44 3b 54 24 58` (REX.R, 32-bit) in place of `4c 3b 54 24 58`
(REX.WR, 64-bit). The encoding is the same length, so:

- blob length stays 692 bytes;
- all 18 relocation sites stay at their offsets `[24, 131, 160, 173, 188, 205, 255, 303, 334, 358,
  363, 376, 417, 521, 557, 639, 654, 675]`;
- exactly one byte of the embedded literal changes (offset `0x115`: `76 → 68`).

Regeneration chain, kept consistent (mission rule 8):

1. `file_stubs.asm` (hand-written authority)
2. `python verification/aggregate/native/build_file_stubs.py` → `file_stubs.obj`,
   `file_stubs_blob.json` (692 bytes, 18 patches)
3. `python verification/aggregate/native/sync_driver_blob.py` → rewrites the `to rt_file_blob`
   literal in `sjm-core/frontend/c7_native_driver.sjm` from the generated JSON
4. `python verification/aggregate/native/sync_driver_blob.py --verify` → fails (exit 1) if generated
   source and generator ever drift apart; currently reports `IN SYNC: 692 bytes, 18 chunks`
5. `python verification/pure_backend/compose_c7_native.py` → regenerates the composed
   `sjm-core/frontend/c7_native.sjm`

`sync_driver_blob.py` is new: before it, the 692-byte literal had no producer, so asm and embedded
bytes could only be reconciled by hand. `--verify` is the fail-closed gate for that drift.

## Verification of the fix

End-to-end, through the real pipeline (Stage 0 builds the tools, Stage 1 tools compile the source,
the resulting C7 binary executes):

| Check | Result |
|---|---|
| New `c7_native.exe` emits the fixed instruction | `stage2_checker_fixed.exe` disassembly at the loop: `443b542458 cmp r10d, dword ptr [rsp + 0x58]` |
| Stage 2 `checker.exe` on `lowerer.sjm` | exit **0** (was 134); `type_diag.txt` `2fe27c7007e03dcb` and `types.txt` `768e81972ba92806` **byte-identical to Stage 1** |
| Peak arena for that run | 25.64 MiB of the 64 MiB envelope |
| Run duration | 37.0 s (the 45–70 s earlier runs were the runaway loop) |
| Handle invariant | incoming == outgoing handle at every `rt_buf_push` call in the read loop |

Reproducer command (retained):

```
python target/wave1/lead/diffrun.py target/wave1/lead/stage2_checker_fixed.exe sjm-core/frontend/lowerer.sjm
```

## Remaining blocker (not a codegen defect)

The same C7-built frontend legitimately needs 54.82–91.66 MiB per module and the C7-built emitter
needs **216.95 MiB** to compile `frontend.sjm`, while the native heap design froze a bump arena with
no reclamation.

Progress on that axis, in order:

1. Measured the shortfall with byte-identical outputs (so it is capacity, not corruption): 91.9 MiB
   for `frontend.sjm` and 122.6 MiB for `c7_native.sjm` against a 64 MiB envelope.
2. Removed the per-integer temporary list in `append_int` (compiler sources, no contract change),
   cutting demand ~30 %: 63.58 MiB and 91.66 MiB. Verified byte-identical by A/B on an unchanged
   input.
3. Raised the envelope 64 → 128 MiB with the owner's approval, recorded with the falsified
   assumption in `NATIVE-HEAP-DESIGN.md`. That unblocks `frontend`, `checker` and `c7_lower`
   execution; the emitter still aborts at 100 % of 128 MiB.

Measured minimum is ≈ 220 MiB, so Stage 3 needs one further envelope step (256 MiB recommended).
The owner chose to stop and report rather than approve it, so the tree stays at 128 MiB and Stage 3
remains BLOCKED — see `STAGE3-BOOTSTRAP-EXECUTION-REPORT.md` for the exact remaining steps.
Capacity was deliberately not used as a substitute for the correctness fix above: that fix landed
first, and its effect is measurable on its own (the checker went from exit 134 to exit 0 using only
7.31 MiB of arena).
