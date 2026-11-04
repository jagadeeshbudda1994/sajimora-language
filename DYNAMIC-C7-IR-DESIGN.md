# Dynamic Component 7 IR — Design and Evidence

Baseline: `0e324a6`. Implementation commits: `4ce5954` (storage), `8270a7e`
(lowering), `e65b11d` (encoder and composition).

## 1. Defect being removed

The baseline `Vec` was a hand-written 64-slot record: `vset` read 64 locals and
rebuilt a 64-element list, and had no index 64. `emit` also refused to append
past 64 machine instructions. Executable consequences:

- 65 `func_inst` calls increased `inst_count` to 65 but instruction 64 was not
  stored (baseline capacity probe exited 3, proving count/storage divergence).
- 11/100 otherwise valid straight-line programs exceeded the 64 machine
  instructions after spilling and failed closed.
- Liveness used integer bitmasks (`pow2`) so vreg indices ≥ 63 overflowed i64.
- The machine held exactly two `Code` values, a 64-slot memory window
  (512..1023), 64-slot return stacks and a 640-step driver.

## 2. Storage representation

`Vec` keeps its shape (`Vec { xs as List of Int }`) but `xs` is a host-buffer
handle created by `host_buf_new()` and mutated through the existing host ABI
(`host_buf_len/get/set/push`). Revision 3 lists are immutable, so this is the
only dynamic storage available without extending the host ABI.

- `vec_get` is deterministic: out-of-range reads return 0.
- `vec_set` grows with zero fill to the requested index; out-of-range writes
  are never silently dropped.
- `zero_vec()` is an empty buffer (not a 64-zero list), and every record field
  that holds a vector gets its own buffer. (`make_empty_func` initially shared
  one buffer across 18 fields; this was caught by the module's own executable
  assertions and fixed.)
- `emit` no longer has a capacity check; `Code` vectors grow with the program.

## 3. Liveness

The dataflow algorithm is unchanged: backward fixed point with
`out[b] = union(in[succ])`, `in[b] = use | (out - def)`. Only the
representation changed: four dynamic sets, one 0/1 entry per `(block, vreg)`
at `b * n + v`. `def_bits` doubles as the running "defined earlier in this
block" set used by `use_mark`. The loop has change detection and a bound of
`(nb + 1)^2 + 16` passes; non-convergence sets `is_valid = 0` and allocation
fails closed instead of returning a wrong allocation.

## 4. Allocator and ABI lowering

No algorithm was replaced. Interval construction, linear scan with expiry,
farthest-end spilling, unique spill slots, frame alignment and Windows x64
lowering are the baseline code, now reading/writing dynamic vectors. The only
added guard is `if lv.is_valid == 0 then invalid allocation`.

## 5. Functions and machine

- All functions are lowered to `Code` locally with labels relative to their own
  instruction stream, then concatenated into one code image. `fn_first[i]` and
  `fn_count[i]` identify each function's slice. `Machine.pc` is function-local.
- `Call(callee)` uses the function index; `Return` pops the dynamic return
  stack and restores the caller's function and pc. Recursion uses the same
  path; no special case exists.
- Memory is a dynamic zero-filled vector indexed from address 512. `rsp`
  starts at 65536, so recursive frames grow into fresh storage. Addresses
  below 512 are reserved and read as 0.
- The step limit is an explicit parameter (`run_out(..., max_steps)`); the
  frontend executor passes 2,000,000 and fails closed on exhaustion.

## 6. Boundary evidence

`python verification/pure_backend/probe_capacity.py` builds native probes
against `pure_regalloc.sjm` and writes `C7-CAPACITY-EVIDENCE.json`.

| Probe | Boundary | Checks | Result |
|---|---|---|---|
| instructions | 64 | count, storage, first/last immediate, execution | 79/79 |
| instructions | 65, 128, 256, 1000 | count, storage, index 63/64, last, execution | 127/127 each |
| vregs | 64, 65, 128, 256 | vreg count, instruction count, liveness, allocation, spills, unique slots, frame alignment, execution | 255/255 each |
| blocks | 64, 65, 128 | block table, liveness, allocation, lowering, no back-edge, execution | 63/63 each |

The end-to-end pipeline was also exercised with a 70-statement source
(213 IR instructions, 284 vregs) returning the correct value 70.

## 7. Status

Dynamic instruction storage: **PASS**. Capacity beyond 64: **PASS**.
Vregs/blocks/spills/return stack/steps are dynamic or explicitly bounded.
Native byte emission and PE generation remain **BLOCKED** and are not claimed
(see `C7-ENCODER-CORRECTNESS.md`).
