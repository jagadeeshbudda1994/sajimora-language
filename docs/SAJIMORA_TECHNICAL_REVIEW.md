# Sajimora Language Specification v0.1 — Complete Technical Review

> **\"Code should never hide its consequences.\"** — Sajimora Manifesto  
> **\"Architecture should never lie about its safety properties.\"** — This Review

---

## Executive Summary

Sajimora's core thesis — eliminating ambient magic via a fully isomorphic AST — is genuinely compelling and contains **novel, production-valuable ideas**. However, the v0.1 specification contains architectural claims that are internally inconsistent, security properties that are asserted but not enforced, and performance numbers that are platform-conditional. This review categorizes every drawback precisely, rates its severity, and proposes better-fit alternatives with concrete justification.

**Bottom line:** The `@wire` schema system, `Sajimora what-if`, `Sajimora check --against`, and explicit `main()` construction are breakthrough ideas worth building on. The compiler architecture, storage engine, concurrency model, and security model all need significant redesign before v0.1 can be considered technically sound.

---

## Severity Legend

| Badge | Meaning |
|---|---|
| 🔴 **CRITICAL** | Directly contradicts a core pillar, enables exploitable attack surface, or is categorically architecturally incorrect |
| 🟠 **HIGH** | Significant performance or correctness risk under real-world conditions |
| 🟡 **MEDIUM** | Architectural friction that impedes ecosystem growth or contains unsubstantiated claims |
| 🟢 **LOW** | Minor inconsistency or missed optimization opportunity |

---

## Part 1 — Performance Drawbacks

### 🔴 CRITICAL-P1: Tree-sitter as the Compiler Semantic Frontend Is a Category Error

**The Claim:** *"Tree-sitter IS the single source of truth for both the editor and the compiler."* The spec claims all semantic contracts are solvable as pure Tree-sitter S-expression queries.

**Why This Is Wrong:**

Tree-sitter produces a **Concrete Syntax Tree (CST)** — it has no concept of lexical scope, symbol tables, name resolution, or type environments. The gap between a CST and what a semantic compiler needs is the entire engineering effort of building a compiler:

| Semantic Requirement | Tree-sitter | Real Compiler Frontend |
|---|---|---|
| Name resolution | ❌ None — `node.kind() == "identifier"` strings | ✅ Full symbol table with scoping rules |
| Type inference | ❌ None | ✅ Bidirectional / Hindley-Milner |
| Generic instantiation | ❌ None | ✅ Monomorphization or constraint solving |
| Capability polymorphism | ❌ None | ✅ Effect/capability row types |
| Import graph traversal | ❌ None | ✅ Module resolution with cycle detection |
| Error-recovery soundness | ⚠️ `ERROR`/`MISSING` nodes propagate silently | ✅ Controlled error continuation |

**The Real-World Post-Mortem:** GitHub built `github/semantic` — a cross-language semantic analysis tool entirely on Tree-sitter. It was **abandoned** because writing a complete name resolution + type inference stack on top of a generic CST proved intractably expensive, brittle, and non-composable across languages.

**The Dual-Parser Reality:** `rust-analyzer` and `rustc` have *different* frontends by design. The IDE prioritizes error tolerance on broken code; the compiler prioritizes soundness. Conflating them forces a tragic choice: either break IDE responsiveness (compiler-grade work on every keystroke) or weaken compiler soundness (IDE tolerance in production checks).

**Better Fit:**

```mermaid
flowchart LR
    Source["Source (.sjm)"] --> TS["Tree-sitter\n(IDE Only: highlighting,\nfolding, structural nav)"]
    Source --> Rowan["Rowan Red-Green Tree\n(Lossless, full-fidelity\nfor both IDE + compiler)"]
    Rowan --> Salsa["Salsa Query Engine\n(Demand-driven incremental\ncomputation)"]
    Salsa --> NameRes["Name Resolution\n(Symbol Table)"]
    Salsa --> TypeCheck["Type + Capability Checker"]
    Salsa --> WireCheck["Wire Contract Verifier"]
```

- Use **Tree-sitter** only for syntax highlighting and outline (its design intent)
- Use a **Rowan red-green tree** (as rust-analyzer does) for lossless, full-fidelity syntax — shared between IDE and compiler
- Drive all incremental semantic computation via **Salsa** (demand-driven query engine) — this is exactly what Kotlin K2 and rust-analyzer do
- This gives the sub-100μs IDE feedback *and* compiler soundness — without conflating them

---

### 🔴 CRITICAL-P2: mmap Raw Pointer Cast Is Platform-Unsafe and Non-Deterministic

**The Claim:** `.Sajimora/contracts.store` is memory-mapped and the compiler "casts the raw pointer directly into typed structs without any deserialization passes" with "0.00 milliseconds" parse time.

**The Problems:**

1. **Windows vs. Linux behavioral divergence:** The `0.00ms` claim is a Linux POSIX assumption. On Windows, `MapViewOfFile` does not guarantee the page-flushing control that `mmap + msync` provides on Linux. Under memory pressure, Windows Cache Manager aggressively page-files mapped regions, causing latency spikes incompatible with the claim. File extension during an active mapping requires full unmap → resize → remap (not atomic).

2. **TOCTOU (Time-Of-Check-Time-Of-Use):** Between the compiler reading the Merkle root hash and dereferencing child nodes, another process can write to the mapped region. The compiler reads an inconsistent snapshot with zero locking.

3. **`SIGBUS` / Access Violation on truncation:** If the `.store` file is truncated while the compiler holds a live mapping, the next pointer dereference raises `SIGBUS` (Linux) or an Access Violation (Windows) — **not** catchable via standard Rust/Sajimora error handling. This is an unrecoverable crash.

4. **Struct alignment UB across compiler versions:** Casting raw `mmap` bytes to typed structs requires byte-for-byte layout identity between writer and reader. Any compiler version change, padding change, or target triple change causes **undefined behavior** silently.

5. **No WAL/COW = data corruption on power loss:** Out-of-order OS page flushing means the root Merkle hash can be written to disk before its child nodes — leaving the store in a state where the root hash points to non-existent children after a crash.

**What production Merkle engines actually do (Geth, Reth, LMDB):**
- LMDB uses **COW B-tree**: new nodes written to new pages; only the root pointer is atomically updated last.
- Geth uses **LSM-tree + WAL** (RocksDB) to absorb write amplification.
- Neither uses raw mmap pointer casts on mutable data.

**Better Fit:**

| Problem | Solution |
|---|---|
| Unsafe raw cast | **`rkyv`** — zero-copy deserialization with compile-time layout verification and bounds checking |
| No integrity | **BLAKE3 or CRC-32C** page header checksum, validated before any pointer use |
| No durability | **WAL or COW B-tree** (LMDB-style) — atomic root pointer swap |
| TOCTOU | **`flock()` / `LockFileEx()`** advisory locks before read |
| Write amplification | **Lazy hashing** — batch-commit Merkle root only at transaction boundaries |

---

### 🟠 HIGH-P3: Non-Colored Async — The Hidden Scheduler Tax

**The Claim:** M:N cooperative fibers abolish async coloring with "zero thread blocking."

**The Problems:**

1. **Cooperative = CPU starvation:** A CPU-bound fiber with no I/O or yield points holds its OS thread hostage and starves every other fiber scheduled on that thread. The spec mentions no preemption mechanism. **Go is the only mainstream M:N system with true async signal-based preemption** — and it took Go's team years to implement safely.

2. **Implicit coloring:** When `mailer.send_welcome()` suspends the fiber, *something* saves and restores the stack frame. That something is the runtime scheduler — now an implicit dependency every function has. This is "non-colored" in syntax only; the runtime overhead is real.

3. **Fiber-unsafe FFI:** Fibers that can migrate between OS threads cannot safely call C libraries using OS thread-local storage (TLS) — including OpenSSL, libpq (PostgreSQL client), libcurl, and most system libraries. Calling `libc` from a migrating fiber is undefined behavior.

4. **Algebraic effects remain unproven at scale:** If the "M:N cooperative runtime similar to... algebraic effect handlers" means the Koka/Multicore OCaml model, note that: continuation heap allocation causes GC pressure, multi-shot resumption breaks share-nothing actor semantics (duplicate side effects), and there is no preemption. No production language has shipped algebraic effects as the primary concurrency model.

**Better Fit:**

- Model on **Go goroutines**: dynamic stacks (~2–8KB), M:N work-stealing, async signal-based preemption. This is the gold standard for non-colored async.
- Add **structured concurrency** (Swift Concurrency / Kotlin coroutines style) with explicit `spawn` scopes and cancellation tokens to prevent goroutine-style leaks.
- Document which calls are "fiber-safe FFI" and which require pinning to an OS thread (`thread::spawn` escape hatch).
- Reserve algebraic effects for v1.0 only after a validated runtime benchmark exists.

---

### 🟠 HIGH-P4: "Arena + Linear Scopes" Is Undefined at v0.1

**The Claim:** Memory safety via "Arena + Linear Scopes" (cited in the comparison table vs. Rust's borrow checker).

**The Problem:** The spec **never defines what a "Linear Scope" is.** No BNF grammar, no ownership transfer syntax, no rules for cross-scope references, no rules for fiber boundary safety. The code examples show bare `let` bindings with no lifetime annotations. This is a placeholder claim, not a design.

**Arenas without compile-time lifetime brands are NOT memory-safe:**

| Vulnerability | Mechanism |
|---|---|
| **Arena UAF** | Arena resets for a new request; all retained pointers dangle and point to new data silently — no segfault, no indication |
| **Cross-arena references** | Object in Arena-1 holding a pointer to Arena-2 object; Arena-2 freed first = dangling pointer |
| **Fiber + arena** | Fiber suspended mid-computation; its arena allocations must stay live; spec is silent on this |
| **Security severity** | In security-critical code, arena UAF = arbitrary read/write primitive = code execution |

**Required mitigations (none present in spec):**
- **Compile-time lifetime brands** (`&'arena T`) — references cannot outlive their arena's scope
- **Generational indices** (`{ slot: u32, generation: u32 }`) as a runtime fallback: stale indices fail the generation check, converting silent UAF into a controlled panic
- **Memory poisoning** in debug builds (fill cleared arenas with `0xCC` to crash-fail UAF accesses)
- **Strict parent-child arena hierarchy** — objects may only point into their own arena or an ancestor arena

**Better Fit:**
- Adopt **Vale's generational region model** (designed specifically for ergonomic memory safety without a borrow checker) or a Rust-lite borrow checker with aggressive lifetime elision.
- Publish a formal grammar for ownership before claiming memory safety in the comparison table.

---

### 🟡 MEDIUM-P5: Cranelift / LLVM Listed as One Option

**The Problem:** Cranelift produces **10–20% slower code** than LLVM for CPU-bound workloads (measured by Wasmtime and `rustc_codegen_cranelift` benchmarks). They are not interchangeable — they have fundamentally different tradeoff profiles. Listing them as "`Cranelift / LLVM Backend`" obscures the build profile strategy.

| Dimension | Cranelift | LLVM |
|---|---|---|
| Compile speed | ~30–50% faster (dev builds) | Slow; standard for production |
| Runtime perf | ~10–20% slower | Peak / near-optimal |
| Safety | Memory-safe Rust codebase | C++ codebase; historical CVEs |
| Best use | Debug builds, JIT, Wasm | Release AOT, server workloads |

**Better Fit:** Be explicit — **Cranelift for debug builds** (enabling the sub-second build claim), **LLVM + LTO for release builds** (enabling the performance claim). This is exactly what Firefox does (Cranelift baseline JIT → Ion/LLVM optimizing JIT) and what `rustc` is moving toward.

---

### 🟡 MEDIUM-P6: Merkle Trie Write Amplification at Scale

**The Problem:** The spec presents SajimoraStore's Merkle trie as purely a read/lookup store, but contract mutation (during compilation of a changed file) requires recomputing hashes from the modified leaf all the way to the root. At Ethereum's branching factor of 16, every state update rewrites 5–15 nodes — **extremely write-amplified**. On a 15,000-file codebase with many concurrent edits (e.g., an AI agent doing mass refactoring), this becomes a bottleneck.

**Better Fit:**
- **Lazy hashing**: Only recompute Merkle root hashes at commit/check boundaries, not on every file save.
- Back the trie with an **LSM-tree** (like RocksDB) to absorb write bursts via in-memory memtables.
- Consider **Verkle Trees** (polynomial commitments) for future-proofing: dramatically smaller proofs and lower write amplification than Merkle Patricia tries.

---

## Part 2 — Security Drawbacks

### 🔴 CRITICAL-S1: Capability System Has No Binary-Level Enforcement

**The Claim:** `requires [db.Write, mailer.Send]` declares exactly what a function can touch. "The compiler guarantees this block CANNOT read the file system or call an undeclared microservice."

**The Problem:** The spec only describes capability checking at the *type-checker level*. The emitted binary is native CPU instructions — there is **zero capability enforcement mechanism** in the binary itself.

**Concrete attack:**
```ts
// library declares zero capabilities
pub fn innocent_helper() -> String requires [] {
    // ...but internally:
    unsafe { libc::socket(AF_INET, SOCK_STREAM, 0) } // raw syscall; type checker never sees this
}
```

The type-checker sees `requires []` and approves the call. The emitted binary opens a raw network socket. **The capability system is a linting tool, not a security boundary.**

**Better Fit:**
- Define capabilities as **OS-level syscall filters**: Linux `seccomp-bpf`, Windows `AppContainer`/Job Objects. The binary runs inside a syscall whitelist derived from its declared capabilities. This makes it physically impossible to exceed declared capabilities.
- Alternatively, compile to **WebAssembly + WASI** for the deployment target — WASI's capability model IS enforced at the runtime level.
- Study **Deno's model**: capabilities enforced at the runtime boundary, not just at compile time.

---

### 🔴 CRITICAL-S2: mmap Contract Store = Supply-Chain Attack Vector

**The Claim:** The compiler reads `.Sajimora/contracts.store`, compares Merkle root hashes, and trusts the result.

**Attack Scenario:**
1. Attacker compromises a build tool or CI runner that has write access to `.Sajimora/contracts.store`.
2. Attacker crafts a forged store file with a valid-looking Merkle root hash pointing to a `ContractNode` that claims a malicious dependency has `requires []` (zero capabilities) and has an "unchanged" hash.
3. Compiler opens the file, casts raw pointer, compares root hash — declares the codebase "clean."
4. Emits a binary silently including malicious code with no capability violations detected.

The spec provides **zero mention of store file signing or integrity verification**. Merkle integrity only works if the store file itself is trustworthy.

**Better Fit:**
- **Sign the contract store** with a developer/CI keypair (Ed25519 via `minisign` or `sigstore`).
- Verify the signature before any pointer operation.
- Store signing keys in the OS keychain (Windows DPAPI / Linux `libsecret` / macOS Keychain) — never in the repository.
- Add **per-page CRC-32C checksums** validated before each pointer cast.

---

### 🔴 CRITICAL-S3: `comptime` Wasm VM Writes to the Filesystem — Not Sandboxed

**The Claim:** `comptime` blocks execute in a "sandboxed Wasm/Bytecode VM."

**The Problem:** The spec's own examples show:
```ts
comptime {
    SdkGenerator.emit_typescript(UserService, "./client/src/api.ts"); // writes files
    DatabaseMigration.verify_schema(User, "./migrations");             // reads + writes files
}
```

A "sandboxed" Wasm VM that has filesystem write access **is not sandboxed in any meaningful security sense**. A malicious library's `comptime` block could:
- Overwrite arbitrary source files in the project
- Inject backdoor code into generated SDK files
- Exfiltrate secrets via generated filenames (covert channel)

Furthermore, Wasm runtimes have had CVEs (Cranelift JIT miscompilation bugs, Wasmer sandbox escapes in 2022/2023). The `comptime` VM increases the trusted computing base without delivering containment.

**Better Fit:**
- `comptime` filesystem operations must have an **explicit capability manifest** enforced by WASI capability tokens:
  ```ts
  comptime requires [WriteFile("./dist/**"), ReadFile("./migrations/**")] {
      // ...
  }
  ```
- Provide a **hermetic build mode** (`Sajimora build --hermetic`) that forbids all `comptime` filesystem writes, enabling fully reproducible builds.
- Scope `comptime` I/O through a **capability-audited WASI interface**, not ambient filesystem access.

---

### 🟠 HIGH-S4: Wire Alias Accumulation → Deserialization Confusion Attack

**The Claim:** `aliases = ["device_id"]` preserves backward compatibility when fields are renamed.

**The Problem:** As schemas evolve, alias lists grow:
```ts
schema DeviceTelemetry {
    deviceId: UUID @wire("device_id", aliases = ["dId", "device", "d_id", "deviceID", "dev_id"]),
}
```

A malicious payload can use *any* alias to inject the field. If validation rules only check the canonical form, attackers bypass field-level validation via obscure alias names developers have forgotten exist. This is a form of **mass-assignment attack** via the alias namespace.

**Better Fit:**
- **Aliases are ingestion-only**: normalize to the canonical name *before* any validation rule runs.
- **Aliases must be deprecated on a versioned schedule**: the compiler warns when an alias has been live longer than a configurable threshold (e.g., 2 major versions).
- Add `@wire(strict = true)` to disable alias acceptance entirely for security-sensitive schemas.
- **Compile-time alias audit**: `Sajimora what-if --list-aliases` should show all active aliases per schema.

---

### 🟠 HIGH-S5: Bespoke Git Object Parser — Unnecessary Attack Surface

**The Claim:** `Sajimora check --against origin/main` inspects Git "without executing untrusted external Git binaries."

**The Problem:** This means Sajimora implements its own Git pack file, delta encoding, and ref log parser. Git's object format is complex and has historically had parsing vulnerabilities (CVE-2022-41903 integer overflow in `git log`, CVE-2023-23946 path traversal in `git apply`). A bespoke Git parser in Sajimora that processes untrusted remote repositories is a new, unaudited attack surface.

**Better Fit:**
- Use **`gitoxide`** (a pure-Rust, memory-safe Git implementation by the Helix/rust-analyzer ecosystem) as the Git reading library — it's already production-tested and handles the full Git object format safely.
- Alternatively, use **`git2`** (libgit2 Rust bindings) — battle-hardened with 10+ years of security audits.
- Scope the Git reader to only compare `.Sajimora/contracts.store` hashes between commits — not full pack file traversal — to minimize the parsing attack surface.

---

### 🟠 HIGH-S6: Single Parse Tree = Single Point of Failure

**The Observation:** Tree-sitter is written in C. If Sajimora uses it for both the IDE language server and the compiler frontend, a vulnerability in the Tree-sitter C library affects **both surfaces simultaneously**. A maliciously crafted `.sjm` file could exploit a Tree-sitter buffer overflow to gain code execution in both the developer's IDE process *and* the build server.

**Better Fit:**
- Run the compiler's Tree-sitter invocation in a **separate sandboxed OS process** (process isolation) from the IDE language server, so a single exploit cannot compromise both.
- Long-term: consider a pure-Rust Tree-sitter reimplementation as the compiler's parser to eliminate the C FFI attack surface entirely.

---

### 🟡 MEDIUM-S7: `env()` for Secrets — No Secret Management Model

**The Observation:**
```ts
let db = Database.connect(env("DATABASE_URL"))?;
```

Environment variables are visible to all processes on the same OS user, appear in `/proc/<pid>/environ` on Linux, are logged by many process supervisors (systemd, Docker, Kubernetes operators), and leak into crash dumps. This is an antipattern for production secrets.

**Better Fit:**
- Provide a first-class **`secret()` primitive** that reads from the OS keychain (Windows DPAPI / Linux `libsecret` / macOS Keychain) or an injected secrets manager interface.
- `secret()` values should have a **non-printable type** in the type system: the compiler statically prevents passing them to `log()`, `format!()`, `String.from()`, or any function that doesn't declare `requires [Secret.Handle]`.
- Example:
  ```ts
  // secret() returns Secret<String> — cannot be printed, logged, or inspected
  let db = Database.connect(secret("DATABASE_URL"))?;
  ```

---

## Part 3 — Architectural Gaps (Missing from the Spec)

### 🟠 HIGH-A1: No Formal Memory Model

The spec claims "Arena + Linear Scopes" provides memory safety but provides zero:
- BNF grammar for ownership/borrowing syntax
- Rules for ownership transfer across fiber suspension boundaries
- Definition of what a "linear scope" *is*
- Rules for arena lifetimes in the M:N fiber model (are arenas per-request? per-fiber? global?)

**This section needs a complete Section 9: Memory Model** with a formal grammar before any memory safety claim can be made.

---

### 🟠 HIGH-A2: No Package / Dependency Management Design

The spec omits package management entirely. Given that:
- `comptime` blocks can write files
- Capabilities are declared by the library author (and can be falsified)
- The contract store can be forged without signing

Supply-chain security **requires** a package manager with:
- **Reproducible, content-addressed dependencies** (like Nix or Cargo's `Cargo.lock`)
- **Capability auditing at install time** — `Sajimora add <dep>` should display all capabilities the dependency declares and require explicit confirmation for sensitive ones
- **SBOM (Software Bill of Materials) generation** built into `Sajimora build`
- **`comptime` code sandboxing** per dependency (WASI-scoped)

---

### 🟠 HIGH-A3: Error Handling Taxonomy Incomplete

The spec uses `Result<T, E>` and `?` but does not define:
- Whether error types are **open unions** (extensible) or **closed unions** (exhaustive)
- How errors cross **service/wire boundaries** (what is the wire representation of `ApiError`?)
- Whether **panics/unrecoverable errors** exist, and how fibers handle a panicking peer
- How `?` interacts with fiber cancellation

---

### 🟡 MEDIUM-A4: Fiber + Arena Interaction Is Undefined

When a fiber is suspended mid-computation:
- Do its arena allocations stay live? (they must, but the spec is silent)
- If two fibers share an arena, what synchronization model prevents data races?
- If a fiber panics, is its arena cleaned up? Are other fibers' references into it now dangling?

These are critical correctness questions with no answers in the spec.

---

## Part 4 — Better-Fit Technology Stack (Full Replacement Map)

| Sajimora v0.1 Component | Drawback | Recommended Replacement | Justification |
|---|---|---|---|
| Tree-sitter as compiler frontend | CST only, no semantics, GitHub Semantic abandoned | **Rowan + Salsa** (red-green tree + demand-driven queries) | Used by rust-analyzer; proven for sub-100μs incremental IDE + sound compilation |
| mmap raw pointer cast | TOCTOU, alignment UB, SIGBUS, Windows-broken | **`rkyv`** + CRC-32C + WAL or COW B-tree | Zero-copy with compile-time layout verification and durability |
| Custom Git object reader | Unaudited bespoke parser | **`gitoxide`** (pure-Rust git) | Production-tested, memory-safe, full Git format coverage |
| Arena + Linear Scopes (undefined) | No formal definition, UAF risk | **Compile-time lifetime brands** + generational indices | Rust-proven model; arenas with `&'arena T` brands are safe |
| Cooperative-only M:N fibers | CPU starvation, TLS-unsafe FFI | **Goroutine model** (async signal preemption) + structured concurrency | Go runtime is the gold standard after 14 years of optimization |
| `comptime` VM with filesystem access | Not sandboxed, supply-chain risk | **WASI capability tokens** + hermetic build mode | Per-`comptime`-block capability manifest enforced at WASI boundary |
| `env()` for secrets | Process-visible, logged, leaked in dumps | First-class **`secret()` type** with OS keychain integration | Non-printable type prevents accidental logging |
| Compile-time-only capability system | No binary enforcement; unsafe FFI bypasses it | **`seccomp-bpf`** (Linux) / **WASI** as deployment target | Capabilities enforced at the syscall level, not just the type checker |
| Cranelift / LLVM as one option | Conflated; Cranelift is 10–20% slower for production | **Cranelift** (debug) + **LLVM + LTO** (release) — two explicit profiles | Firefox model; right tool for each build stage |
| No package manager | Supply-chain open, no SBOM, no capability auditing | **`sajpkg`** with content-addressed deps + `comptime` sandbox | Required for `comptime` safety and capability system integrity |

---

## Part 5 — What Sajimora Gets RIGHT (Preserve These)

> [!TIP]
> These features are the genuine differentiators. Do not trade them away for ecosystem compatibility.

| Feature | Why It Is Correct and Novel |
|---|---|
| **`@wire` first-class schemas** | The single strongest idea in the spec. Eliminates runtime serialization drift at compile time — genuinely better than Serde, Jackson, or Zod |
| **`Sajimora what-if` refactor simulation** | Extraordinarily high value for large codebases and AI agents. Sub-5ms blast-radius analysis is a killer feature |
| **`Sajimora check --against <revision>`** | Novel CI enforcement primitive. No other language toolchain has this built in |
| **Explicit `main()` construction** | Absolutely correct. Zero IoC magic containers; transparent dependency wiring |
| **`Result<T, E>` + `?` operator** | Correct. Do not add checked exceptions, implicit propagation, or nullable returns |
| **Discriminated unions + mandatory exhaustive pattern matching** | Proven correctness tool. Do not make pattern matching optional |
| **`comptime` goal: OpenAPI / SDK generation from AST** | The *goal* is correct and valuable. The sandbox needs hardening, but the concept is right |
| **Capability `requires []` declarations** | The *visibility* is correct and valuable even as a linting-only tool. Augment with binary enforcement — don't remove it |

---

## Part 6 — Revised Architecture

```mermaid
flowchart TD
    subgraph Parse["Parsing Layer"]
        TS["Tree-sitter\n(IDE Only: highlighting + outline)"]
        Rowan["Rowan Red-Green Tree\n(Lossless, error-tolerant\nshared IDE + compiler)"]
    end

    subgraph Semantic["Semantic Layer — Salsa Query Engine"]
        NameRes["Name Resolution\n(Symbol Table + Module Graph)"]
        TypeCheck["Bidirectional Type Checker\n(Generics + Subtyping)"]
        CapCheck["Capability Verifier\n(requires[] — linting layer)"]
        WireCheck["Wire Contract Verifier\n(@wire schema consistency)"]
    end

    subgraph Store["Contract Store — SajimoraStore v2"]
        rkyv["rkyv zero-copy layout\n(compile-time verified)"]
        CRC["CRC-32C Page Checksums"]
        Sign["Ed25519 Store Signature\n(CI keypair)"]
        COW["COW B-tree + WAL\n(LMDB-style durability)"]
        MerkleIdx["Merkle Index\n(lazy hashing at commit boundary)"]
        GitOxide["gitoxide\n(Git diff reading)"]
    end

    subgraph Comptime["Comptime Layer — Sandboxed"]
        WASI["WASI Capability Tokens\n(per-comptime-block manifest)"]
        VM["Wasm/Bytecode VM\n(hermetic mode available)"]
    end

    subgraph Codegen["Code Generation"]
        Cranelift["Cranelift\n(Debug builds — sub-second)"]
        LLVM["LLVM + LTO\n(Release builds — max perf)"]
    end

    subgraph Runtime["Runtime Safety Layer"]
        Goroutines["Goroutine-Model Fibers\n(async preemption, work-stealing)"]
        StructConc["Structured Concurrency\n(spawn scopes + cancellation)"]
        Seccomp["seccomp-bpf / WASI runtime\n(capability enforcement at syscall level)"]
        SecretType["secret() primitive\n(non-printable type → OS keychain)"]
        GenArena["Arena + Lifetime Brands\n(&'arena T + generational indices)"]
    end

    Source[".sjm Source Files"] --> TS
    Source --> Rowan
    Rowan --> NameRes
    NameRes --> TypeCheck
    TypeCheck --> CapCheck
    TypeCheck --> WireCheck
    WireCheck --> rkyv
    rkyv --> CRC --> Sign --> COW --> MerkleIdx
    MerkleIdx --> GitOxide
    CapCheck --> WASI
    WASI --> VM
    TypeCheck --> Cranelift
    TypeCheck --> LLVM
    Cranelift --> Goroutines
    LLVM --> Seccomp
    Goroutines --> StructConc
    Goroutines --> GenArena
    LLVM --> SecretType
```

---

## Summary Risk Matrix

| Area | Component | Risk | Top Priority Action |
|---|---|---|---|
| **Performance** | Tree-sitter as compiler frontend | 🔴 CRITICAL | Replace with Rowan + Salsa; Tree-sitter → IDE only |
| **Performance** | mmap raw pointer cast | 🔴 CRITICAL | `rkyv` + CRC checksums + WAL/COW + `flock` |
| **Performance** | Cooperative-only fibers | 🟠 HIGH | Async signal preemption (goroutine model) + structured concurrency |
| **Performance** | Arena + Linear Scopes (undefined) | 🟠 HIGH | Publish formal grammar + lifetime brands + generational indices |
| **Performance** | Cranelift/LLVM conflated | 🟡 MEDIUM | Two explicit build profiles: debug (Cranelift), release (LLVM+LTO) |
| **Performance** | Merkle write amplification | 🟡 MEDIUM | Lazy hashing at commit boundaries |
| **Security** | Capability: compile-time only | 🔴 CRITICAL | `seccomp-bpf` / WASI runtime enforcement at syscall level |
| **Security** | mmap contract store forgery | 🔴 CRITICAL | Ed25519 store signing + per-page CRC-32C |
| **Security** | `comptime` VM writes filesystem | 🔴 CRITICAL | WASI capability tokens per `comptime` block + hermetic mode |
| **Security** | Wire alias confusion attack | 🟠 HIGH | Aliases ingestion-only, deprecated on schedule, `strict` mode |
| **Security** | Bespoke Git parser | 🟠 HIGH | Replace with `gitoxide` (pure-Rust, audited) |
| **Security** | Single parse tree single point of failure | 🟠 HIGH | OS-process isolation between IDE LSP and compiler |
| **Security** | `env()` for secrets | 🟡 MEDIUM | `secret()` type with OS keychain integration |
| **Architecture** | No formal memory model | 🟠 HIGH | Add Section 9: Memory Model with BNF grammar |
| **Architecture** | No package manager design | 🟠 HIGH | Design `sajpkg` with content-addressed deps + capability auditing |
| **Architecture** | Error handling taxonomy | 🟠 HIGH | Define open/closed error unions and wire error representation |
| **Architecture** | Fiber + arena interaction | 🟡 MEDIUM | Specify arena lifetime rules across fiber suspension boundaries |

---

---

## Part 7 — Sajimora Codebase Reality Check (Spec vs. Implementation)

> [!IMPORTANT]
> A security subagent audited the actual `e:/sajimora-v32` codebase against every spec claim. This section records where the **real implementation is ahead of the spec** and where the spec's claims diverge from current reality.

### Where the Real Codebase Is Already Correct (Spec Overclaims)

| Spec Claim | Actual Codebase Reality | Status |
|---|---|---|
| "mmap zero-copy raw pointer cast" | Contracts are read via `fs::read()` + `serde_json` + **SHA-256 integrity verification** ([`envelope.rs:453–467`](file:///e:/sajimora-v32/rust/crates/contract-core/src/envelope.rs#L453-L467)) before any field access. No mmap. | ✅ Safer than spec claims |
| "Tree-sitter = compiler semantic truth" | Tree-sitter used **only** for extraction in `source-index`. Certified analysis uses the **TypeScript Compiler API** (`ts.Program`/`TypeChecker`) independently. No IDE extension shares the parser. | ✅ Blast radius is contained |
| "comptime Wasm VM executes user code" | No `comptime` layer or Wasm VM exists. Sajimora is purely static — it reads source files and produces contract artifacts. No user code is ever executed. | ✅ Not yet applicable |
| "capability system enforces security" | No `requires []` user-code capability language. Internal `LanguageCapability` enum describes **tool** capabilities, not application security scopes. | ℹ️ Not yet implemented |

### Where the Real Codebase Has Security Invariants Worth Preserving

These are correctly implemented — the spec must not weaken them in any future language design:

| Invariant | Implementation | Source |
|---|---|---|
| **Fail-closed verdict algebra** | Missing evidence → `INCONCLUSIVE`, never `LIKELY_PRESERVED` | VerdictAuthority |
| **SHA-256 before field access** | `verify_envelope_integrity()` → `validate_artifact_fields()` → comparison | [`admission.rs:242`](file:///e:/sajimora-v32/rust/crates/contract-core/src/admission.rs#L242) |
| **`deny_unknown_fields`** | Prevents JSON injection into envelope struct | [`envelope.rs:214`](file:///e:/sajimora-v32/rust/crates/contract-core/src/envelope.rs#L214) |
| **Duplicate key rejection** | `check_no_duplicate_keys()` at parse time prevents key-confusion attacks | `admission.rs` |
| **Monotonic deployment sequence** | Replay protection via `DeploymentStateLedger` | `replay.rs` |
| **Key revocation before signature** | Revoked keys rejected even with a valid signature | Key infra |

### Highest-Priority Real Security Gaps (Found in Codebase)

These are **not theoretical** — they exist in the current `e:/sajimora-v32` code:

| Priority | Gap | Fix | Effort |
|---|---|---|---|
| 🔴 1 | **Git hook injection** — `sajimora check --against origin/main` invokes `git` as a subprocess; `.git/config`'s `core.fsmonitor` or hook settings execute arbitrary code on the dev/CI machine | Pass `-c core.hookspath=/dev/null -c core.fsmonitor=false` to every Git subprocess call | Low |
| 🔴 2 | **Tree-sitter memory corruption → artifact poisoning** — crafted Java/TS source file exploits Tree-sitter heap overflow, corrupts `ContractArtifactEnvelope` *before* SHA-256 computation → legitimately-signed artifact with poisoned IR | Run Tree-sitter parsing in a **sandboxed subprocess** with `seccomp-bpf` | Medium |
| 🟠 3 | **`trusted_local = true` bypass** — skips signature verification; no enforcement prevents CI usage ([`admission.rs:310–312`](file:///e:/sajimora-v32/rust/crates/contract-core/src/admission.rs#L310-L312)) | Reject `trusted_local` in prod trust policies; add CLI warning | Low |
| 🟠 4 | **V1 envelope legacy signing** — `V1_DIGEST_UTF8` format signs only the hex digest string, not the full canonical envelope; weaker binding vs. `V2_ENVELOPE` domain-separated signing | Migrate all producers to `V2_ENVELOPE`; deprecate V1 | Low |
| 🟠 5 | **Alias DoS** — no cap on `aliases.len()` per field; crafted envelope with 500 aliases per field makes `wire_inclusion()` O(fields × aliases × consumer_fields) | Add admission hard cap (max 8 aliases per field) | Low |
| 🟠 6 | **Extraction-phase secret leakage** — Tree-sitter error nodes may include credential-like source bytes in error messages; `redact_secrets()` runs only at report serialization, not at extraction | Apply `redact_secrets()` at extraction-layer error construction | Low |
| 🟡 7 | **Concurrent CI torn writes** — two `sajimora analyze` jobs publishing simultaneously; SHA-256 digest file updated before artifact file → reader verifies stale bytes | Add `.sajimora/.lock` advisory lock during artifact write | Low |
| 🟡 8 | **Tree-sitter quadratic parse DoS** — adversarially crafted inputs at grammar ambiguity points → minutes-long extraction → CI timeout | Add per-file 30s wall-clock timeout via `tokio::time::timeout` | Low |

---

*Review synthesized from:*
- *Primary architectural analysis*
- *Language design research subagent (Tree-sitter, async models, storage engines, capability systems, Cranelift/LLVM, comptime)*
- *Security subagent with direct codebase audit of `e:/sajimora-v32`*

*Sajimora v0.1 specification source: [Sajimora_LANGUAGE_SPECIFICATION_V0.1.md](file:///C:/Users/jagad/.gemini/antigravity/brain/60c56055-0fcb-433b-86ad-35c5399dc766/Sajimora_LANGUAGE_SPECIFICATION_V0.1.md)*
