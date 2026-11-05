# Native Runtime Design

The generated executable has no CRT, no interpreter and no Sajimora runtime
library. Its only external dependency is `kernel32.dll!ExitProcess`.

## 1. Process entry stub

The writer appends this stub after all function bodies and points the PE entry
point at it:

```
48 83 E4 F0        and rsp, -16
48 83 EC 20        sub rsp, 32
E8 <rel32>         call start_function
89 C1              mov ecx, eax
48 83 C4 20        add rsp, 32
FF 15 <disp32>     call qword ptr [rip + ExitProcess_IAT]
CC                 int3
```

- `and rsp, -16` removes any unknown alignment from the loader and `sub rsp,32`
  allocates the shadow space. Before `call start` RSP is 16-byte aligned, so
  the start function enters with the Windows x64 invariant RSP % 16 == 8.
- `call start` is a rel32 relocation patched to the start function's `.text`
  offset.
- The return value is in RAX. `mov ecx, eax` passes the low 32 bits to
  `ExitProcess` (Windows exit codes are 32-bit).
- The ExitProcess call is RIP-relative through the IAT; its displacement is
  computed after `.idata` is placed.
- `ExitProcess` does not return. `int3` is unreachable padding.

## 2. Calling convention

- Integer arguments: RCX, RDX, R8, R9; arguments 5–6 on the stack above the
  32-byte shadow space.
- Return value: RAX.
- Division: RDX:RAX with `cqo`/`idiv`.
- Callee-saved allocation pool: RBX, RSI, RDI, R12–R15. Each used register is
  pushed in the prologue and popped in the epilogue.
- Every call site is 16-byte aligned by `compute_frame`; the callee's
  prologue/epilogue and the entry stub preserve the invariant.
- Spill slots and outgoing stack arguments live in the function's own frame;
  recursion gets fresh frames because RSP moves down on every call.

These are the same ABI decisions validated by the C7 interpreter and the
Stage 0 reference; the native path reuses the existing allocator/ABI lowering.

## 3. Runtime errors

There is no language-level error handling in the supported subset.

- Division by zero raises the hardware `#DE` exception; Windows terminates the
  process with an exception status. No program in the differential uses a zero
  divisor.
- Stack exhaustion terminates the process.
- Unsupported or malformed programs fail at compile time (`STATUS 1`, exit 9);
  no executable is produced.
- Native code does not call back into Stage 0, Rust, Cranelift or an
  interpreter.

## 4. Independence boundary

The compiler stage `c7_native.sjm` is itself executed by the Stage 0 bootstrap
host (the only available way to run `.sjm` today). That host executes the
compiler's own logic; it does not emit or link any of its code into the
artifact. The artifact consists solely of:

- bytes produced by the pure `.sjm` encoder (`EncodedInst`/`CodeBuffer`),
- relocations patched by `c7_native_driver.sjm`,
- the PE headers/import table written by `.sjm`,
- the 26-byte entry stub above.

After `c7_native.exe` exits, the `.exe` is a normal Windows process with only
the `kernel32!ExitProcess` import. The harness executes every artifact after
the compiler process has exited.

## 5. Scope limits

- No exceptions, unwinding, GC, bounds checks or standard library.
- No command-line arguments or environment access in the subset.
- Exit values are 32-bit; the harness normalizes signed results.
- No ASLR/relocation table (fixed preferred image base).

These limits are deliberate and documented; they do not affect the validated
integer/control-flow/call/recursion subset.
