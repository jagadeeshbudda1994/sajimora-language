# Sajimora™ Ecosystem: Complete File, Purpose & Feature Catalog

> **"LLM Proposes. Sajimora™ Verifies."**  
> *A unified ecosystem delivering a capability-secure systems programming language and enterprise-grade cross-language API verification.*

---

## 1. Executive Overview

The **Sajimora Monorepo** (`E:\sajimora`) unites two revolutionary engineering pillars:
1. **Sajimora Language (`sajimora-lang` / `sjm`)**: A statically typed, capability-secured systems programming language with pythonic significant indentation, sub-5ns RequestArena memory allocation, Cranelift native JIT/AOT execution, and compiler-enforced intent verification via the **Rowan Truth Gate**.
2. **Sajimora Platform (`sajimora` / `sajimora-v32`)**: A deterministic contract analysis engine and formal verification platform that inspects polyglot codebases (Java Spring Boot, NestJS, Next.js, Express, React, Angular) to mathematically prove whether API changes break frontend or downstream consumers before deployment.
3. **Sajimora Intelligent AI (`ai-engine` & GGUF models)**: Grounded local domain model (1.5B / 3.1B) running offline with grammar-constrained decoding (GBNF) for inline intent expansion and safe autonomous repair.

```
                                  THE SAJIMORA MONOREPO
        ┌───────────────────────────────────┴───────────────────────────────────┐
        ▼                                                                       ▼
   PILLAR 1: SAJIMORA LANG                                            PILLAR 2: SAJIMORA PLATFORM
   (crates/compiler/*, crates/cli/sjm-cli)                            (crates/platform/*, crates/cli/sajimora-cli)
   • Rowan Red-Green CST Parser                                       • Deterministic Polyglot AST Extractors
   • Affine Ownership & Borrow Checker                                • Canonical Intermediate Representation (CIR)
   • Capability-Secured Effect System                                 • Mathematical Wire Inclusion Algebra
   • Cranelift Standalone JIT / AOT                                   • SMT Solver & Behavioral Bisimulation Gate
   • Rowan Truth Gate Intent Expansion                                • Ed25519 Cryptographic Envelope Sealing
        │                                                                       │
        └───────────────────────────────────┬───────────────────────────────────┘
                                            ▼
                           AI ENGINE & ORCHESTRATION LAYER
                           (ai-engine/*, models/*, schemas/*)
                           • Local GGUF GBNF-constrained inference
                           • Retrieval-Augmented Generation & SQLite index
                           • Rowan & Salsa compiler-in-the-loop adapters
```

---

## 2. Table of Contents

1. [Root Workspace & Configuration Files](#3-root-workspace--configuration-files)
2. [Pillar 1: Compiler & Language Subsystem (`crates/compiler/*`)](#4-pillar-1-compiler--language-subsystem-cratescompiler)
   - [sajimora-syntax](#41-sajimora-syntax)
   - [sajimora-parser](#42-sajimora-parser)
   - [sajimora-types](#43-sajimora-types)
   - [sajimora-hir](#44-sajimora-hir)
   - [sajimora-codegen](#45-sajimora-codegen)
   - [sajimora-runtime](#46-sajimora-runtime)
   - [sajimora-contract](#47-sajimora-contract)
   - [sajimora-ai](#48-sajimora-ai)
   - [sajimora-ffi](#49-sajimora-ffi)
   - [sajimora-lsp](#410-sajimora-lsp)
3. [Pillar 2: Platform & Polyglot Verification Subsystem (`crates/platform/*`)](#5-pillar-2-platform--polyglot-verification-subsystem-cratesplatform)
   - [contract-core](#51-contract-core)
   - [source-index](#52-source-index)
   - [verifier](#53-verifier)
   - [telemetry-core](#54-telemetry-core)
   - [sajimora-mcp](#55-sajimora-mcp)
4. [Command Line Interfaces (`crates/cli/*`)](#6-command-line-interfaces-cratescli)
   - [sjm-cli (`sjm`)](#61-sjm-cli-sjm)
   - [sajimora-cli (`sajimora`)](#62-sajimora-cli-sajimora)
5. [AI Engine & Model Runtime (`ai-engine/*`, `models/*`)](#7-ai-engine--model-runtime-ai-engine-models)
6. [Schemas & Specifications (`schemas/*`)](#8-schemas--specifications-schemas)
7. [Editor & IDE Tooling (`editors/*`)](#9-editor--ide-tooling-editors)
8. [Example Services & Test Programs (`examples/*`)](#10-example-services--test-programs-examples)
9. [Web & Documentation Portals (`site/*`, `docs/*`)](#11-web--documentation-portals-site-docs)
10. [Test Suites & Fixtures (`tests/*`, `fixtures/*`)](#12-test-suites--fixtures-tests-fixtures)
11. [Patent & Intellectual Property Deliverables (`patent_deliverables/*`)](#13-patent--intellectual-property-deliverables-patent_deliverables)
12. [Master Feature Matrix](#14-master-feature-matrix)

---

## 3. Root Workspace & Configuration Files

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Monorepo root workspace manifest | Configures 17 Rust workspace members across `crates/compiler`, `crates/platform`, and `crates/cli`; defines centralized dependencies (`rowan`, `logos`, `salsa`, `cranelift`, `rmcp`, `tokio`, `ed25519-dalek`); configures aggressive LTO release profile (`opt-level = 3`, `lto = "thin"`, `codegen-units = 1`). |
| `Cargo.lock` | Pinned dependency lockfile | Ensures 100% reproducible builds across all machines, lock-stepping all native Rust dependencies and compiler versions. |
| `rust-toolchain.toml` | Rust toolchain specification | Pins Rust channel, version, and necessary target components for Cranelift and cross-compilation. |
| `pyproject.toml` | Python project & AI Engine manifest | Declares Python 3.12+ project configuration, package metadata, build requirements, and scripts for the `ai-engine` intent subsystem. |
| `requirements.lock` | Pinned Python dependency lockfile | Locks Python packages for `ai-engine` (FastAPI, pydantic, llama-cpp-python, pytest, etc.). |
| `action.yml` | GitHub Actions composite action | Provides reusable CI/CD action for automatic contract verification, pull request gating, and advisory impact generation in GitHub workflows. |
| `README.md` | Monorepo introduction and quickstart | Outlines project architecture, core commands (`sjm`, `sajimora`), quickstart steps, subsystem boundaries, and licensing details. |
| `LICENSE` | Commercial and open source licensing | Dual-licensing model: Apache 2.0 for the Core Compiler (`crates/compiler/*`) and Proprietary / Commercial SLA for the Enterprise Verification Platform. |
| `SECURITY.md` | Security disclosure & vulnerability policy | Defines responsible disclosure workflows, supported versions, capability escape vulnerability handling, and contact details. |
| `THIRD_PARTY_NOTICES.md` | Attribution of open-source components | Formal legal notice cataloging all third-party libraries, licenses, and copyright notices utilized across the Sajimora platform. |
| `arch5Trace.json` | Architecture trace profile | Performance and execution trace data capture for architecture milestone 5 profiling. |
| `artifact.json` | Monolithic test contract artifact | Pre-extracted contract artifact containing routes, DTO shapes, and method signatures used for end-to-end integration tests. |
| `backend-artifact.json` | Sample backend contract artifact envelope | Sample backend contract envelope containing metadata, routes, schemas, and provider identity for verification tests. |
| `backend-contract.json` | Sample backend CIR contract | Extracted Spring Boot backend contract representation containing 300+ KB of real endpoints and schema models. |
| `frontend-artifact.json` | Sample frontend client contract artifact | Sample frontend consumer contract artifact envelope capturing consumer API requirements. |
| `frontend-contract.json` | Sample frontend consumer CIR contract | Extracted TypeScript/Angular/React consumer contract capturing required API fields and client endpoints. |

---

## 4. Pillar 1: Compiler & Language Subsystem (`crates/compiler/*`)

### 4.1 sajimora-syntax
*Path: `crates/compiler/sajimora-syntax`*  
Lossless lexical analysis and Rowan Red-Green Concrete Syntax Tree (CST) definitions.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures `logos` (0.16) and `rowan` (0.16) dependencies. |
| `src/lib.rs` | Crate root & Rowan integration | Defines the `SajimoraLanguage` type; implements `rowan::Language`; provides type aliases `SyntaxNode`, `SyntaxToken`, `SyntaxElement`, and syntax node constructors. |
| `src/lexer.rs` | Indentation-sensitive lexical scanner | Wraps `logos::Lexer`; implements stateful pythonic indentation tracking; synthesizes `Indent`, `Dedent`, and `Newline` tokens; maintains exact byte spans and token trivia. |
| `src/raw_token.rs` | Raw token definitions | Defines token types emitted by the lexer before trivia attachment (keywords, identifiers, literals, operators, delimiters). |
| `src/syntax_kind.rs` | Syntax kind enumeration | Enumerable AST node and token kinds (`SyntaxKind`) representing statements, declarations, expressions, capability requirements, and trivia (`Whitespace`, `Comment`). |

### 4.2 sajimora-parser
*Path: `crates/compiler/sajimora-parser`*  
Fault-tolerant recursive descent parser with red-green tree generation.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures dependencies on `sajimora-syntax` and `rowan`. |
| `src/lib.rs` | Parser public API | Exposes `parse(text) -> Parse` returning the lossless `SyntaxNode` CST root and collected parse errors. |
| `src/parser.rs` | Recursive descent parsing engine | Parses functions (`to <name>`), records (`type <name>`), traits, capabilities (`requires`), natural language intents (`intent "..."`), control flow, and pattern matching with error recovery. |
| `src/error.rs` | Syntax error representations | Defines `ParseError`, source text byte ranges, expected tokens, and diagnostic descriptions. |

### 4.3 sajimora-types
*Path: `crates/compiler/sajimora-types`*  
Affine type system, lexical borrow checker, capability effect lattice, and RequestArena memory model.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures `miette` fancy diagnostics, `salsa`, and internal compiler crates. |
| `src/lib.rs` | Type checker crate root | Defines `Type`, `RecordType`, `FunctionType`, `CapabilitySet`, and core typing traits. |
| `src/checker.rs` | Bidirectional type inference & checking | Type checks expressions, validates return types, enforces strict static typing without implicit casts. |
| `src/ownership.rs` | Affine ownership & borrow checker | Enforces single-owner semantics; rejects use-after-move (`E102`); enforces `Aliasing XOR Mutability` on references. |
| `src/capability.rs` | Capability effect system | Tracks privileges (`Network.Socket`, `Filesystem.Read`, `Database.Query`); computes transitive capability closures; rejects undeclared side effects (`E201`). |
| `src/memory.rs` | Memory model & arena allocation | Computes struct memory layouts; manages slab allocation rules; verifies RequestArena boundary safety. |
| `src/scope.rs` | Symbol resolution & lexical scoping | Tracks symbol tables, lexical blocks, shadow declarations, and variable lifetimes. |
| `src/diagnostic.rs` | Miette diagnostic definitions | Implements rich error diagnostics with source code spans, error codes (`E101`–`E303`), and actionable remediation hints. |

### 4.4 sajimora-hir
*Path: `crates/compiler/sajimora-hir`*  
High-Level Intermediate Representation and Salsa incremental query engine.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures Salsa demand-driven incremental computation DB. |
| `src/lib.rs` | HIR crate root | Exports HIR definitions and query database interfaces. |
| `src/hir.rs` | High-level AST definitions | Resolved AST nodes with distinct symbol IDs, desugared intents, and resolved types. |
| `src/db.rs` | Salsa query database | Implements the Salsa DB; caches AST lowering, symbol resolution, and type checking for sub-millisecond incremental recomputation. |
| `src/lower.rs` | CST to HIR lowering | Desugars Rowan CST into clean HIR symbols; maps syntax nodes to semantic definitions. |

### 4.5 sajimora-codegen
*Path: `crates/compiler/sajimora-codegen`*  
Cranelift native machine-code generator and RequestArena runtime synthesizer.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures `cranelift`, `cranelift-jit`, `cranelift-module`, and `cranelift-frontend`. |
| `src/lib.rs` | Codegen crate root | Central facade for JIT execution and AOT compilation. |
| `src/jit.rs` | Cranelift JIT engine | Compiles Sajimora functions directly into executable machine memory for instant evaluation. |
| `src/aot.rs` | Ahead-Of-Time code emitter | Emits native ELF/Mach-O/PE binary objects from HIR modules. |
| `src/arena.rs` | Sub-5ns RequestArena codegen | Inlines high-speed bump-pointer slab allocation into compiled functions, eliminating malloc overhead. |
| `src/standalone.rs` | Standalone binary builder | Links runtime symbols with compiled modules to produce self-contained executables. |

### 4.6 sajimora-runtime
*Path: `crates/compiler/sajimora-runtime`*  
Built-in execution runtime, microservice server, mailer, database driver, and capability sandbox.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures async networking and runtime primitives. |
| `src/lib.rs` | Runtime crate root | Exports core runtime traits: `DatabaseDriver`, `MailerDriver`, `HttpServer`. |
| `src/http.rs` | Built-in HTTP server | Capability-gated microservice HTTP listener with JSON route dispatch. |
| `src/mailer.rs` | Built-in mailer driver | Sandboxed email dispatch service interface. |
| `src/store.rs` | Key-value & DB persistence | Memory-backed and file-backed database runtime drivers. |
| `src/sandbox.rs` | Kernel handle-pinned sandbox | Enforces OS-level capability gates on file descriptors, socket operations, and child processes. |
| `src/task.rs` | Task scheduler | Lightweight coroutine / green-thread scheduler for concurrent requests. |
| `tests/http_e2e_test.rs` | Runtime integration tests | Validates end-to-end HTTP request processing, JSON serialization, and capability sandboxing. |

### 4.7 sajimora-contract
*Path: `crates/compiler/sajimora-contract`*  
Language-level contract verification, canonical serialization, and Ed25519 envelope signatures.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures `ed25519-dalek`, `sha2`, and `serde_json`. |
| `src/lib.rs` | Contract crate root | Exports contract types, envelopes, and admission gates. |
| `src/canonical.rs` | Deterministic JSON serializer | Canonicalizes JSON key ordering and floating-point representations for tamper-proof hashing. |
| `src/envelope.rs` | Artifact envelope definitions | Implements `ContractArtifactEnvelope` with cryptographic headers, payload digests, and signatures. |
| `src/admission.rs` | Admission gate | Verifies artifact timestamps, schema versions, and authority validity before compilation. |
| `src/authority.rs` | Cryptographic trust authority | Validates Ed25519 public keys and verifies publisher identity. |
| `src/graph.rs` | Service dependency graph | Tracks inter-service contract relationships and endpoint dependencies. |
| `src/verdict.rs` | Compatibility verdict | Represents contract comparison results (`Compatible`, `AdvisoryBreak`, `BreakingError`). |
| `tests/golden_v05_regression.rs` | Golden contract test suite | Prevents regressions in canonical serialization across platform updates. |

### 4.8 sajimora-ai
*Path: `crates/compiler/sajimora-ai`*  
Inline AI intent expansion, slot tagging, semantic grounding, and the Rowan Truth Gate.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Connects parser, syntax, and type checking for inline intent expansion. |
| `src/lib.rs` | AI crate root | Exports `ExpandEngine`, `TruthGate`, and grounding resolvers. |
| `src/expand.rs` | Intent expansion orchestrator | Takes natural language `intent "..."` blocks, queries the local AI engine, and synthesizes code. |
| `src/gate.rs` | **Rowan Truth Gate** | Validates proposed AI code against CST parsing, Salsa types, and capability rules; fails closed if candidate code violates safety or types. |
| `src/grounding.rs` | Semantic symbol grounder | Resolves candidate AI variables and functions to existing repository symbols and types. |
| `src/slot_tagger.rs` | Intent slot extractor | Extracts parameters, constraints, and return expectations from natural language intent strings. |
| `tests/week6_verification.rs` | Truth gate verification suite | Proves that unsafe AI proposals (unauthorized network calls, type mismatches) are strictly blocked by the gate. |

### 4.9 sajimora-ffi
*Path: `crates/compiler/sajimora-ffi`*  
C-ABI compatibility, automatic ANSI C99 header export, and memory-isolated native foreign calls.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures FFI and code generation dependencies. |
| `src/lib.rs` | FFI crate root | Exports C-ABI header generator and foreign library invoker. |
| `src/c_header.rs` | C header synthesizer | Automatically exports ANSI C99 `.h` headers for Sajimora types and functions (`sjm export-c`). |
| `src/isolation.rs` | Two-tier native isolation | Wraps native C calls in guarded memory pages to prevent native memory corruptions from crashing the Sajimora runtime. |

### 4.10 sajimora-lsp
*Path: `crates/compiler/sajimora-lsp`*  
Language Server Protocol (LSP) implementation for VS Code, Cursor, and IDEs.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures JSON-RPC transport and LSP protocol types. |
| `src/lib.rs` | LSP crate root | Exports language server initialization and worker loop. |
| `src/server.rs` | JSON-RPC LSP server | Implements stdio LSP server handling document sync, hover, completion, and code actions. |
| `src/protocol.rs` | Protocol data structures | Maps LSP requests and notifications to internal compiler commands. |
| `src/analysis.rs` | IDE code intelligence | Computes go-to-definition, find-references, and type hover information. |
| `src/diagnostics.rs` | Real-time diagnostic publisher | Streams parser and typechecker errors directly into the editor view with squiggly underlines. |

---

## 5. Pillar 2: Platform & Polyglot Verification Subsystem (`crates/platform/*`)

### 5.1 contract-core
*Path: `crates/platform/contract-core`*  
Core domain models, wire inclusion algebra, cryptographic envelopes, and compatibility policies.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures `ed25519-dalek`, `sha2`, `serde`, and quick-xml. |
| `src/lib.rs` | Contract core root | Exports core types: `CanonicalRoute`, `ArtifactEnvelopeV2`, `TrustPolicy`, `InclusionVerdict`. |
| `src/ir.rs` | Canonical Intermediate Representation | Core AST for polyglot REST APIs: routes, methods, headers, query params, request bodies, and response shapes. |
| `src/routes.rs` | Route specification | Normalized route matching, path template normalization (`{id}` vs `:id`), and verb bindings. |
| `src/service.rs` | Service identity | Represents service name, version, repository URL, and commit hash. |
| `src/identity.rs` | Deterministic route hashing | Computes invariant hashes for routes based on method and normalized path. |
| `src/canonical.rs` | Canonical JSON engine | Guarantees identical JSON byte representations across platforms (deterministic key sorting, float formatting). |
| `src/serialization.rs` | Fast JSON serialization | High-throughput parsing and serialization of multi-megabyte contract artifacts. |
| `src/envelope.rs` | Cryptographic envelope container | Encapsulates contract payload, Ed25519 signatures, key IDs, timestamps, and hash chains. |
| `src/policy.rs` | Trust policy evaluator | Evaluates required signer keys, expiration dates, and permitted breaking changes. |
| `src/admission.rs` | Pipeline admission gate | Rejects untrusted, expired, or tampered contract envelopes before verification begins. |
| `src/inclusion.rs` | **Wire Inclusion Algebra** | Evaluates whether the backend response type shape $\mathcal{B}$ mathematically subsumes the frontend expectation shape $\mathcal{F}$ ($\mathcal{F} \subseteq \mathcal{B}$). |
| `src/comparison.rs` | Contract diffing engine | Detects added routes, removed endpoints, field additions, removals, and type mutability changes. |
| `src/expansion.rs` | Schema wildcard expander | Expands dynamic types, generic wrappers, and wildcard schema references. |
| `src/observed.rs` | Dynamic traffic observation | Ingests runtime traffic logs to detect actual field usage in production. |
| `src/validation.rs` | Schema integrity checker | Validates that contract definitions conform strictly to CIR schema v1. |
| `src/synthesis.rs` | Test synthesizer | Generates property test specifications based on route schemas and constraints. |
| `src/request_synthesis.rs` | Realistic payload generator | Synthesizes compliant HTTP request bodies from schema definitions. |
| `src/advisory.rs` | Advisory reporting | Formats non-blocking warnings for deprecations and minor shape variations. |
| `src/report.rs` | Compatibility report generator | Renders human-readable and machine-readable JSON/Markdown verification reports. |
| `src/shape_report.rs` | Detailed shape difference report | Generates field-by-field visual diffs for breaking type mismatches. |
| `src/replay.rs` | Traffic replay verifier | Replays recorded network payloads against extracted contracts to verify schema fidelity. |
| `examples/gen_fixtures.rs` | Fixture generator utility | Generates synthetic test fixtures and golden contract envelopes. |
| `tests/candidate_integrity_bypass.rs` | Security test | Verifies that forged candidate contracts without matching signatures are rejected. |
| `tests/false_resolution_harness.rs` | Accuracy test | Ensures zero false-positive compatible verdicts on subtly broken types. |
| `tests/freshness_gate.rs` | Freshness test | Validates rejection of expired contract envelopes. |
| `tests/manifest_admission.rs` | Admission test | Verifies multi-contract manifest processing and admission rules. |
| `tests/observed_delta.rs` | Observed delta test | Verifies detection of changes between observed traffic and static contracts. |
| `tests/policy_waiver_tests.rs` | Policy test | Validates intentional breaking change waivers signed by authorized keys. |
| `tests/readiness.rs` | Readiness test | End-to-end readiness verification for production deployments. |
| `tests/request_synthesis_test.rs` | Synthesis test | Tests synthetic payload generation across complex nested schemas. |
| `tests/signing_test.rs` | Cryptography test | Validates Ed25519 signing, tampering detection, and multi-key verification. |
| `tests/synthesis_test.rs` | Property test synthesis | Tests automated jqwik and fast-check test code synthesis. |
| `tests/v2_digest_parity.rs` | Parity test | Verifies digest parity between TypeScript and Rust envelope hashing implementations. |
| `tests/wildcard_specificity_test.rs` | Specificity test | Validates route resolution order for overlapping parameterized routes. |

### 5.2 source-index
*Path: `crates/platform/source-index`*  
High-performance polyglot AST extractor and incremental source code indexer.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures tree-sitter, SQLite, git2, and regex dependencies. |
| `schema-v1.sql` | SQLite database schema | Defines tables for routes, call sites, method signatures, git commits, and symbol cross-references. |
| `src/lib.rs` | Source-index crate root | Exports framework extractors, SQLite indexer, and query APIs. |
| `src/discovery.rs` | Framework auto-detector | Automatically identifies Java Spring Boot, NestJS, Next.js, Express, Angular, and React repos. |
| `src/java.rs` | Java source analyzer | Parses Java source trees; resolves classes, records, imports, and method signatures. |
| `src/java_routes.rs` | Spring Boot route extractor | Extracts `@RestController`, `@GetMapping`, `@PostMapping`, `@RequestBody`, `@PathVariable`, and DTO types. |
| `src/java_dsl_routes.rs` | Spring WebFlux extractor | Parses functional route definitions (`RouterFunctions.route()`). |
| `src/nestjs_routes.rs` | NestJS route extractor | Extracts TypeScript `@Controller`, `@Get`, `@Post`, `@Body`, and DTO classes. |
| `src/nextjs_routes.rs` | Next.js route extractor | Extracts App Router (`app/api/**/route.ts`) and Pages Router (`pages/api/**/*.ts`) handlers. |
| `src/express_routes.rs` | Express.js route extractor | Extracts Express router registrations (`router.get`, `app.post`). |
| `src/file_system_routes.rs` | FS route scanner | Discovers file-based routes in modern JavaScript/TypeScript meta-frameworks. |
| `src/ts_routes.rs` | Frontend API client extractor | Scans frontend codebases to find API client calls (`fetch`, `axios`, custom wrappers). |
| `src/ts_shape.rs` | TypeScript shape extractor | Analyzes TypeScript `interface` and `type` definitions to compute required consumer fields. |
| `src/js_observed.rs` | JavaScript dynamic observer | Captures dynamically constructed endpoint URLs and query parameters. |
| `src/call_sites.rs` | Call site locator | Maps frontend UI components to the specific backend endpoints they consume. |
| `src/def_use.rs` | Cross-language def-use analyzer | Builds dependency chains from backend DTO field definitions to frontend consumers. |
| `src/endpoint_impact.rs` | Git diff impact analyzer | Maps modified files in a commit/PR to affected backend endpoints and frontend call sites. |
| `src/change_eval.rs` | Expected Change Model evaluator | Compares a developer's declared intent with the actual structural Git diff. |
| `src/contracts_db.rs` | SQLite persistence layer | Stores and queries extracted contracts, revisions, and symbol indices in sub-second SQLite queries. |
| `src/revision.rs` | Git revision indexer | Extracts contracts across multiple Git branches/commits for temporal comparisons. |
| `src/incremental.rs` | Incremental change cache | Tracks file hashes to avoid re-parsing unmodified files; speeds up indexing to < 50ms. |
| `src/signature_diff.rs` | AST signature diff engine | Detects parameter additions, renames, and type changes in Java and TypeScript methods. |
| `src/wire_wrapper.rs` | Response wrapper unwrapper | Automatically unwraps standard containers like `ResponseEntity<T>`, `Optional<T>`, `Observable<T>`. |
| `src/budget.rs` | Watchdog budget controller | Prevents analysis runaway on massive million-line codebases with execution and token budgets. |
| `src/git_stream.rs` | Streamed Git object reader | Reads file trees directly from Git blobs without checking out working directories. |
| `examples/check_tree_budget.rs` | Profiling utility | Benchmarks AST indexer budget consumption on large repositories. |
| `examples/profile_writes.rs` | Profiling utility | Benchmarks SQLite transaction write throughput. |
| `tests/*` (25 test files) | Comprehensive test suite | Unit and integration tests for route extractors (Spring, Nest, Next, Express), TypeScript types, Jackson serialization, and call sites. |

### 5.3 verifier
*Path: `crates/platform/verifier`*  
Formal verification engine, SMT constraint solving, symbolic branch testing, and bisimulation gate.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures SMT solver interfaces and symbolic execution structures. |
| `src/lib.rs` | Verifier crate root | Exports `BisimVerifier`, `SymbolicExecutor`, and `InvariantSynthesizer`. |
| `src/solver.rs` | SMT constraint solver | Solves path condition formulas for branch feasibility and counterexample generation. |
| `src/symbolic.rs` | Bounded symbolic executor | Explores method execution paths symbolically up to a configurable branch depth. |
| `src/cfg.rs` | Control Flow Graph builder | Constructs CFGs from Java and TypeScript method ASTs for branch analysis. |
| `src/bisim.rs` | **Behavioral Bisimulation Gate** | Mathematically proves observational equivalence across two code revisions (`sajimora diff`). |
| `src/invariants.rs` | Metamorphic invariant synthesizer | Synthesizes mathematical invariants (idempotence, commutativity, round-trip serialization) for property tests. |
| `src/mock_budget.rs` | 2-Hop mock budget controller | Restricts symbolic mock generation to 2 hops, preventing combinatorial mock state explosion. |
| `tests/bisim_tests.rs` | Bisimulation test suite | Validates regression detection when refactorings inadvertently alter side-effect behaviors. |
| `tests/symbolic_tests.rs` | Symbolic executor tests | Tests path feasibility and condition solving across branching algorithms. |
| `tests/verifier_tests.rs` | Verifier integration tests | Validates SMT-based contract and invariant verification. |

### 5.4 telemetry-core
*Path: `crates/platform/telemetry-core`*  
Test coverage aggregation, JaCoCo XML parsing, and OpenTelemetry trace ingestion.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures XML parsing (`quick-xml`) and OpenTelemetry data models. |
| `src/lib.rs` | Telemetry crate root | Exports `TelemetryBuilder`, `CoverageParser`, and `TraceCollector`. |
| `src/builder.rs` | Telemetry artifact builder | Assembles JaCoCo line coverage and OTel span data into a cryptographically sealed telemetry artifact. |
| `src/types.rs` | Telemetry schema definitions | Defines data structures for branch coverage, line hits, endpoint latencies, and call counts. |
| `src/jacoco.rs` | JaCoCo XML parser | High-speed streaming parser extracting class, method, and line coverage from Java JaCoCo reports. |
| `src/otel.rs` | OpenTelemetry span reader | Extracts endpoint invocation counts and request/response payloads from distributed OTel traces. |
| `src/hits.rs` | Endpoint hit analyzer | Correlates static endpoints with actual test and production execution frequencies. |
| `tests/telemetry_test.rs` | Telemetry test suite | Tests JaCoCo XML parsing, OTel span extraction, and artifact building. |

### 5.5 sajimora-mcp
*Path: `crates/platform/sajimora-mcp`*  
Native Model Context Protocol (MCP) server for Cursor, Claude Desktop, and agentic workflows.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures `rmcp` (3.5), `tokio`, and platform crates. |
| `src/main.rs` | MCP server executable entry | Initializes async Tokio runtime, registers tools, and starts stdio transport. |
| `src/lib.rs` | MCP server implementation | Core MCP server configuration and request router. |
| `src/server.rs` | Stdio JSON-RPC server | Implements the MCP protocol loop; manages client capabilities and tool registration. |
| `src/verify.rs` | MCP tool: `sajimora_verify` | Runs cross-language contract verification directly from AI agent contexts. |
| `src/check_contract.rs` | MCP tool: `sajimora_check_contract` | Checks compatibility between base, candidate, and target contract envelopes. |
| `src/behavior.rs` | MCP tool: `sajimora_verify_behavior` | Executes bounded behavioral bisimulation equivalence checks. |
| `src/change_evaluate.rs` | MCP tool: `sajimora_change_evaluate` | Evaluates Git diffs against declared change models for AI agents. |
| `src/endpoint_impact.rs` | MCP tool: `sajimora_endpoint_impact` | Returns impacted endpoints and client call sites for modified files. |
| `src/heal.rs` | MCP tool: `sajimora_heal` | Automatically synthesizes fixes for broken test call sites following method refactorings. |
| `src/invariants.rs` | MCP tool: `sajimora_gen_invariants` | Synthesizes metamorphic property tests via MCP. |
| `src/unit.rs` | MCP tool: `sajimora_gen_unit` | Synthesizes symbolic branch unit tests for target classes. |
| `src/query.rs` | MCP tool: `sajimora_query` | Provides sub-second queries on endpoints, consumer contracts, and DTO catalogs. |
| `src/what_if.rs` | MCP tool: `sajimora_what_if` | Simulates in-memory schema mutations and returns breaking change impact. |
| `src/run.rs` | MCP tool: `sajimora_run` | Executes the complete unified verification pipeline in one call. |
| `tests/*` (8 test files) | MCP integration test suite | Parity tests verifying identical behavior between CLI and MCP, token usage measurement, and caching. |

---

## 6. Command Line Interfaces (`crates/cli/*`)

### 6.1 sjm-cli (`sjm`)
*Path: `crates/cli/sjm-cli`*  
The primary developer toolchain CLI for the **Sajimora Systems Programming Language**.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures `clap` (derive), compiler crate dependencies, and binary metadata. |
| `src/main.rs` | Language CLI entry point | Implements the `sjm` command-line tool with full developer subcommands: |
| | • `sjm parse <file> [--trivia]` | Parses `.sjm` source files and prints the lossless Rowan CST green/red tree. |
| | • `sjm check <file> [--json]` | Verifies syntax, types, capabilities, affine ownership, and wire contracts. |
| | • `sjm symbols <file>` | Inspects HIR symbols, resolved types, and declared/inferred capabilities. |
| | • `sjm lock <file>` | Generates or updates `.sajimora/contract.lock` API baseline envelopes. |
| | • `sjm expand <file>` | Expands natural language `intent "..."` blocks via the Rowan Truth Gate. |
| | • `sjm run <file>` | Compiles and executes standalone `.sjm` applications natively via Cranelift JIT. |
| | • `sjm export-c <file>` | Exports ANSI C99 C-ABI compatible header files for C/C++ interop. |
| | • `sjm test <file>` | Executes unit and contract tests defined within `.sjm` modules. |

### 6.2 sajimora-cli (`sajimora`)
*Path: `crates/cli/sajimora-cli`*  
The enterprise CLI for **polyglot contract verification and autonomous test synthesis**.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `Cargo.toml` | Package manifest | Configures `clap`, platform crates, and terminal UI dependencies. |
| `src/main.rs` | Enterprise CLI entry point | CLI router with 24 subcommands and developer quickstart aliases (`check`, `fix`, `unit`, `props`, `diff`, `doctor`, `run`). |
| `src/run.rs` | `sajimora run` | Unified one-command pipeline: extracts contracts, verifies wire inclusion, checks telemetry, and synthesizes tests. |
| `src/verify.rs` | `sajimora verify` | Pure native verification of backend contracts against frontend consumers (zero Node.js/npm required). |
| `src/check_contract.rs` | `sajimora check-contract` | Low-level contract comparison across base, candidate, and target artifact files. |
| `src/extract_backend.rs` | `sajimora extract-backend` | Extracts CIR contract artifacts from Java Spring Boot codebases. |
| `src/extract_frontend.rs` | `sajimora extract-frontend` | Extracts CIR consumer contracts from TypeScript (Next.js, NestJS, Angular, React) codebases. |
| `src/build_telemetry.rs` | `sajimora build-telemetry` | Parses JaCoCo coverage XML and OTel traces into sealed telemetry artifacts. |
| `src/generate_tests.rs` | `sajimora generate-tests` | Synthesizes property-based tests (jqwik / fast-check) from contract schemas. |
| `src/heal.rs` | `sajimora heal` / `sajimora fix` | Automatically heals broken test call sites when method signatures change. |
| `src/gen_unit.rs` | `sajimora gen-unit` / `sajimora unit` | Autonomous bounded symbolic branch unit test generator with SMT solving. |
| `src/invariants.rs` | `sajimora invariants` / `sajimora props`| Synthesizes metamorphic property-based invariant test suites. |
| `src/verify_behavior.rs` | `sajimora verify-behavior` / `sajimora diff` | Dual-revision behavioral bisimulation regression verification. |
| `src/endpoint_impact.rs` | `sajimora endpoint-impact` | Maps Git diffs to impacted backend endpoints and client consumers. |
| `src/change_evaluate.rs` | `sajimora change-evaluate` | Evaluates declared Expected Change Models against structural Git changes. |
| `src/query.rs` | `sajimora query` / `sajimora find` | Sub-second query engine for consumer routes, contracts, and DTO catalogs. |
| `src/what_if.rs` | `sajimora what-if` / `sajimora mutate` | Simulates in-memory DTO mutations to preview breaking changes before coding. |
| `src/dashboard.rs` | `sajimora dashboard` | Interactive terminal UI dashboard displaying repository contract health. |
| `src/doctor.rs` | `sajimora doctor` | System health check: validates compilers, keys, git hooks, and manifests. |
| `src/init.rs` | `sajimora init` | One-touch repository initialization: configures `.sajimora/`, extracts baselines, and installs hooks. |
| `src/clean.rs` | `sajimora clean` | Reverts initialization, cleans `.sajimora/` artifacts, and restores git hooks. |
| `src/init_hook.rs` | `sajimora init-hook` | Installs Git pre-commit and pre-push hooks (advisory or blocking). |
| `src/keygen.rs` | `sajimora keygen` | Generates Ed25519 keypairs and matching `trust-policy.json` manifests. |
| `src/sign.rs` | `sajimora sign` | Cryptographically signs contract artifact envelopes with private keys. |
| `src/verify_envelope.rs` | `sajimora verify-envelope`| Verifies cryptographic signatures and digest integrity of contract envelopes. |
| `src/index_source.rs` | `sajimora index-source` | Indexes source trees into SQLite database for fast querying. |
| `src/remote.rs` | Remote artifact fetcher | Fetches and caches contract envelopes from remote repositories or registries. |
| `src/source_pilot.rs` | Source pilot navigation | Interactive source code navigator across multi-language API boundaries. |
| `tests/*` (28 test files) | Comprehensive CLI test suite | Integration tests covering end-to-end CLI commands, security DoS defenses, keygen, doctor, and pipeline execution. |

---

## 7. AI Engine & Model Runtime (`ai-engine/*`, `models/*`)

### 7.1 ai-engine
*Path: `ai-engine/`*  
Python-based grounded AI engine orchestrating intent expansion, GBNF grammar constraints, and compiler feedback loops.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `binary_resolver.py` | Native binary locator | Automatically finds compiled Rust binaries (`sjm`, `sajimora`) across debug and release build paths. |
| `adapters/rowan_adapter.py` | Python-to-Rowan bridge | Passes candidate code strings to `sjm parse` to obtain syntax tree validations. |
| `adapters/salsa_adapter.py` | Python-to-Salsa bridge | Queries Salsa database for type checking and capability inference feedback. |
| `candidate-schema/schema.py` | Candidate schema definition | Pydantic schema for candidate intermediate code generation proposals. |
| `candidate-schema/cir_model.py` | CIR Pydantic model | Strong typed Python representations of Canonical Intermediate Representation routes and types. |
| `candidate-schema/cir_schema.py` | CIR schema validation | Validates candidate CIR structures against official specification v1. |
| `candidate-schema/canonical_route.py` | Route data classes | Models normalized HTTP methods, path templates, and request/response structures. |
| `candidate-schema/intent_schema.py` | Intent block schema | Defines input slots, capability prerequisites, and expected outcomes for intent blocks. |
| `candidate-schema/json_schema.py` | JSON schema exporter | Converts Pydantic models into standard JSON Schemas for tool-use prompting. |
| `candidate-schema/cir_schema_v1.json` | Official CIR schema | Standard JSON Schema v1 validating contract artifact payloads. |
| `candidate-schema/sajimora_candidate.gbnf`| GBNF grammar specification | Enforces that local LLM output strictly conforms to valid candidate syntax (zero hallucinations). |
| `evaluation/audit_leakage.py` | Benchmark integrity auditor | Ensures benchmark evaluation datasets contain zero test data leakage from training corpora. |
| `evaluation/benchmark_harness.py` | Core evaluation harness | Runs comparative evaluation of code generation and intent resolution accuracy. |
| `evaluation/build_phase2_3_dataset.py` | Dataset generator | Generates ground-truth evaluation pairs from real-world repository refactorings. |
| `evaluation/comparative_runner.py` | Model benchmark runner | Compares Sajimora Intelligent AI against general LLMs across compilation success metrics. |
| `evaluation/eval_150_harness.py` | 150-scenario benchmark suite | Comprehensive 150-scenario evaluation harness measuring precision, recall, and compile rate. |
| `evaluation/perf_benchmark.py` | Throughput benchmark | Measures token generation latency, grammar sampling overhead, and memory consumption. |
| `execution/agent_executor.py` | Autonomous repair agent | Executes iterative loop: generate candidate $\to$ Truth Gate validation $\to$ feedback $\to$ repair. |
| `inference/local_runner.py` | Local GGUF model runner | Runs local quantized models via `llama-cpp-python` with GBNF grammar constraints. |
| `language/parser_feedback.py` | Compiler error translator | Converts compiler error diagnostics (`E101`–`E303`) into targeted prompting feedback for model self-correction. |
| `language/sajimora_assistant.py` | Interactive assistant service | High-level assistant interface answering developer queries and suggesting contract fixes. |
| `planner/execution_planner.py` | Multi-step task planner | Breaks high-level architectural refactoring goals into verifiable atomic code modifications. |
| `prompts/profiles.py` | Agent role profiles | Defines system personas (systems engineer, security auditor, contract verifier). |
| `prompts/system_prompt.py` | Core system prompts | Grounding prompts instructing the model on Sajimora syntax, capabilities, and safety contracts. |
| `registry/PHASE_A_DISCOVERY_REPORT.md`| Crate inventory report | Detailed architecture audit of all compiler and platform crate capabilities. |
| `registry/raw_crate_inventory.json` | Crate capability database | Machine-readable inventory of all internal crate APIs and module paths. |
| `registry/sajimora_capability_manifest.json`| System capability manifest | Master JSON registration of all supported language features, capabilities, and verifier rules. |
| `retrieval/source_indexer.py` | Repository RAG indexer | Chunks and indexes codebase files into SQLite vector/FTS database. |
| `retrieval/retriever.py` | Semantic symbol retriever | Retrieves relevant types, interfaces, and function signatures to ground AI prompts. |
| `retrieval/source_index.db` | Pre-built symbol database | SQLite database containing indexed repository symbols for rapid retrieval. |

### 7.2 models
*Path: `models/`*  
Offline quantized local model distribution and cryptographic verification manifests.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `manifest.json` | Model distribution manifest | Declares model architecture, parameter count, quantization format (Q4_K_M), context window, and SHA-256 hashes. |
| `checksums.sha256` | Cryptographic checksums | Verifies SHA-256 integrity of downloaded GGUF model weight files. |
| `sajimora-intelligent-1.5b-q4_k_m.gguf` | 1.5B parameter local model | Ultra-fast lightweight model for sub-second intent expansion and code completion. |
| `sajimora-intelligent-ai-q4_k_m.gguf` | 3.1B parameter domain model | Full domain-specific model fine-tuned for Sajimora language syntax, capability verification, and contract repair. |

---

## 8. Schemas & Specifications (`schemas/*`)

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `schemas/cir_schema_v1.json` | Canonical Intermediate Representation Schema | Formal JSON Schema v1 validating the structure of contract artifacts (routes, parameters, HTTP methods, headers, schemas). |
| `schemas/sajimora_candidate.gbnf` | GGML / Llama GBNF grammar | Formal context-free grammar guaranteeing that LLMs emit syntactically valid Sajimora code candidate blocks. |

---

## 9. Editor & IDE Tooling (`editors/*`)

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `editors/package.json` | VS Code extension manifest | Configures VS Code / Cursor extension: declares `.sjm` file association, syntax highlighting, and LSP client startup. |
| `editors/language-configuration.json`| Language configuration | Defines indentation rules (pythonic 4-space indent/dedent), comment markers (`#`), and bracket auto-closing pairs. |
| `editors/sajimora.tmLanguage.json` | TextMate syntax grammar | Rich syntax highlighting for keywords (`to`, `type`, `intent`, `requires`, `returns`), types, string literals, and capabilities. |
| `editors/README.md` | Extension documentation | Instructions for installing the Sajimora VS Code extension locally and connecting to `sajimora-lsp`. |

---

## 10. Example Services & Test Programs (`examples/*`)

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `examples/standalone_demo.sjm` | Standalone application demo | Demonstrates standalone entrypoint (`to start application`), loops, math, RequestArena allocations, and Cranelift JIT execution. |
| `examples/user_service.sjm` | Microservice example | Capability-secured REST user service declaring `requires Network.Socket, Database.Query`; demonstrates HTTP routing and C-ABI export. |
| `examples/order_service.sjm` | Service dependency example | Demonstrates inter-service contract consumption, strongly-typed domain records, and transactional mailer dispatch. |
| `examples/intent_demo.sjm` | Inline AI intent demo | Contains natural language `intent "..."` blocks to be expanded by `sjm expand` via the Rowan Truth Gate. |
| `examples/test_records_and_math.sjm` | Type system demonstration | Demonstrates record definitions, algebraic operations, immutability, and single-owner move semantics. |
| `examples/test_bounds_valid.sjm` | Memory safety positive test | Verifies safe array access and memory bounds enforcement. |
| `examples/test_bounds_fail.sjm` | Memory safety negative test | Verifies compile-time/runtime closed failure on out-of-bounds indexing (`E303`). |

---

## 11. Web & Documentation Portals (`site/*`, `docs/*`)

### 11.1 site
*Path: `site/`*  
Production web assets, interactive benchmark viewer, and technical documentation portal.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `site/index.html` | Official homepage | Interactive landing page presenting the Sajimora ecosystem, features, architecture diagrams, and quickstart commands. |
| `site/benchmark.html` | Interactive benchmark viewer | Rich web visualizer charting parser throughput (MB/s), verification latency, and comparative accuracy metrics. |
| `site/whitepaper.html` | Online technical whitepaper | Full web presentation of the Sajimora architectural whitepaper. |
| `site/Sajimora_Technical_Whitepaper.pdf` | Whitepaper PDF | Downloadable formal technical whitepaper document. |
| `site/logo.svg` | Vector brand logo | High-resolution scalable vector logo for Sajimora. |
| `site/favicon.ico` / `favicon.png` | Web favicons | Browser favicon icons. |
| `site/sajimora_hero_icon.png` | Hero visual asset | High-resolution hero icon for web and presentation materials. |
| `site/sajimora_hero_lockup.png` | Brand lockup asset | Brand lockup combining logo, mark, and typography. |
| `site/sajimora_brand_badge.png` | CI badge asset | README and CI/CD verification status badge. |
| `site/sajimora_icon.png` | Application icon | Standalone brand icon. |
| `site/publication-manifest.json` | Web publication manifest | Cryptographic SHA-256 manifest of all published static site assets. |
| `site/publication-manifest.txt` | Publication checksums | Text format SHA-256 hashes for site artifact verification. |

### 11.2 docs
*Path: `docs/`*  
Core architectural specifications, whitepapers, user manuals, and certification ledgers.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `docs/SAJIMORA_TECHNICAL_WHITEPAPER.md` | Formal Technical Whitepaper | Comprehensive 40+ page engineering whitepaper covering Rowan CST, Salsa DB, Cranelift codegen, and wire inclusion algebra. |
| `docs/Sajimora_Technical_Whitepaper.pdf` | Compiled Whitepaper PDF | Formal publication-ready PDF version of the technical whitepaper. |
| `docs/whitepaper_sha256.txt` | Whitepaper checksum | SHA-256 verification hash for the whitepaper PDF. |
| `docs/SAJIMORA_ECOSYSTEM_MASTER_FEATURE_CATALOG.md` | Master Feature Catalog | Complete architectural catalog and technical specifications across Pillar 1 and Pillar 2. |
| `docs/SAJIMORA_BACKEND_ARCHITECTURE.md` | Backend architecture guide | Deep dive into the Spring Boot and Java AST extraction engine. |
| `docs/SAJIMORA_CAPABILITIES_INTERNAL_GUIDE.md` | Capability system guide | Internal engineering guide explaining capability lattices, effects, and transitive propagation. |
| `docs/SAJIMORA_MCP.md` | Model Context Protocol guide | User and integration guide for connecting Sajimora MCP server to Cursor, Claude Desktop, and IDEs. |
| `docs/sajimora.mcp.json` | Example MCP config | Configuration snippet for registering Sajimora in Cursor / Claude `mcpServers` config. |
| `docs/SAJIMORA_USER_MANUAL.md` | Complete User Manual | User documentation detailing CLI command usage, CI/CD configuration, and IDE workflows. |
| `docs/SAJIMORA_SPECIFICATION_V0.5.md` | Language specification v0.5 | Formal grammar, type system semantics, and capability contracts for Sajimora v0.5. |
| `docs/SAJIMORA_V1_SPECIFICATION_M0.md` | Platform specification v1.0 | Architectural specifications for enterprise contract verification milestone 0. |
| `docs/SAJIMORA_STRATEGIC_MASTER_ROADMAP_2026_2027.md` | 2026–2027 Strategic Roadmap | Long-term roadmap covering multi-cloud deployment, hardware-assisted sandboxing, and autonomous repair. |
| `docs/SAJIMORA_STRATEGIC_MASTER_ROADMAP_VIEWER.html` | Interactive roadmap viewer | Interactive Gantt/timeline web viewer for strategic milestones. |
| `docs/SAJIMORA_TECHNICAL_REVIEW.md` | Independent technical review | Architectural evaluation, safety proofs, and verification benchmarks. |
| `docs/RELEASE_EVIDENCE.md` | Release qualification evidence | Test execution evidence, benchmark results, and verification run logs proving release readiness. |
| `docs/AGENT_VERIFICATION_GAPS.md` | AI agent verification audit | Audit of edge cases and gaps in autonomous AI agent code generation. |
| `docs/POLYREPO_RESUME.md` | Polyrepo exchange resume | Guide for verifying multi-repository distributed architectures without shared monorepo access. |
| `docs/publication-manifest.json` | Documentation manifest | Cryptographic SHA-256 manifest of all published documentation assets. |
| `docs/publication-manifest.txt` | Documentation checksums | Text format checksums for docs integrity verification. |
| `docs/m0-baseline.json` | Benchmark baseline data | Performance benchmark baseline data for Milestone 0. |
| `docs/m0-real-repos.json` | Enterprise repo metadata | Real-world enterprise repository test results and contract extraction benchmarks. |
| `docs/history/*` (38 files) | Historical engineering plans | Detailed engineering specs, TypeScript expansion plans, Java certification matrices, and review records. |
| `docs/specs/*` (18 files) | Technical specifications | In-depth technical specifications on recursive wire graphs, consumer flows, dynamic routes, and release gates. |

---

## 12. Test Suites & Fixtures (`tests/*`, `fixtures/*`)

### 12.1 tests
*Path: `tests/`*  
End-to-end integration tests, pipeline validation, and test vector suites.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `tests/test_phase_b_pipeline.py` | Pipeline integration test | Validates end-to-end contract extraction, admission, verification, and report generation in Python. |
| `tests/test_phase_c_language_assistant.py` | Language assistant test | Tests conversational AI assistant responses, grounding accuracy, and diagnostic explanations. |
| `tests/test_phase_d_adapters.py` | Compiler adapter test | Tests Python-to-Rowan and Python-to-Salsa IPC bridges and error handling. |
| `tests/test_phase_e_agent_execution.py` | Autonomous agent test | Tests multi-step iterative code generation and Truth Gate auto-repair loops. |
| `tests/fixtures/envelope_v2/generate_vectors.ts` | Test vector generator | Generates cryptographic test vectors for Ed25519 envelope hashing and signing. |
| `tests/fixtures/envelope_v2/signing_spec.md` | Signing specification | Formal specification of Ed25519 signing procedure, payload canon, and digest algorithm. |
| `tests/fixtures/envelope_v2/vector_*.json` (6 files) | Cryptographic test vectors | Valid and invalid test vectors (happy path, tampered repo, unknown key, duplicate shard, malformed digest, byte length mismatch). |
| `tests/fixtures/jackson_temporal/*` | Jackson serialization vectors | Pinned Jackson versions and ISO-8601 temporal wire expectations (`LocalDate`, `Instant`, `ZonedDateTime`). |
| `tests/sajimora/certified/closure/*` | Dependency closure tests | Validates package subpath resolution and dependency closure verification. |
| `tests/sajimora/cross-language/*` | Cross-language tests | Tests envelope deduplication parity across Rust and TypeScript implementations. |
| `tests/sajimora/fixtures/*` | Diagnostics fixtures | Zod runtime observation schemas and diagnostic test data. |
| `tests/sajimora/phase0/baseline.json` | Phase 0 baseline test data | Canonical reference data for phase 0 verification tests. |

### 12.2 fixtures
*Path: `fixtures/`*  
Real-world enterprise repository fixtures, golden contracts, and test envelopes.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `fixtures/backend-contract.json` | Golden backend contract | Pre-extracted 300+ KB backend CIR contract for integration testing. |
| `fixtures/frontend-contract.json` | Golden frontend contract | Pre-extracted frontend CIR consumer contract for integration testing. |
| `fixtures/spring-sample.contract.json` | Spring Boot sample contract | Extracted contract from sample multi-controller Spring Boot application. |
| `fixtures/baselineTrace.json` | Baseline trace fixture | Recorded execution trace for regression testing. |
| `fixtures/BASELINE_AUDIT_MANIFEST_PHASE0.json`| Audit manifest fixture | Baseline audit manifest for platform release qualification. |
| `fixtures/envelopes/` | Test envelope storage | Directory containing signed and unsigned test artifact envelopes. |
| `fixtures/trust/` | Trust policies | Test `trust-policy.json` manifests with sample public keys. |
| `fixtures/measurement/` | Performance test fixtures | Test payloads for measuring parser throughput and verification latency. |
| `fixtures/production-large-repo/` | Large monorepo fixture | Preserved holdout from Apache Fineract (1,000+ classes) used for stress testing. |
| `fixtures/spring-sample/` | Spring Boot test repo | Sample Spring Boot project used to test live backend contract extraction. |
| `fixtures/typescript-caseb-coverage-v1/` | TypeScript test repo | Sample Angular/React project used to test live frontend contract extraction. |

---

## 13. Patent & Intellectual Property Deliverables (`patent_deliverables/*`)

*Path: `patent_deliverables/`*  
Comprehensive patent filing documentation, formal Form 1 / Form 2 provisional specifications, technical drawings, and verification evidence for international patent submission.

| File Path | Purpose | Key Features & Capabilities |
| :--- | :--- | :--- |
| `README_FILING_GUIDE.md` | Patent filing guide | Step-by-step instructions for legal counsel and inventors submitting the patent application. |
| `Sajimora_Comprehensive_Provisional_Specification_Revision.md` | Comprehensive Provisional Spec | Complete formal patent specification detailing the Rowan Truth Gate, wire inclusion algebra, and RequestArena allocator. |
| `Sajimora_Comprehensive_Provisional_Specification_Revision.pdf` / `.docx` | Formal Spec Documents | Formatted PDF and editable Word versions of the comprehensive specification. |
| `Sajimora_Form_2_Provisional_Specification_Final_Draft.md` | Indian Patent Office Form 2 Draft | Standard Form 2 provisional specification formatted to statutory patent office requirements. |
| `Sajimora_Form_2_Provisional_Specification_Final_Draft.pdf` / `.docx` | Form 2 Documents | Formatted PDF and Word versions of Form 2 submission. |
| `Sajimora_Form1_Application_for_Grant_Draft.docx` / `.pdf` | Form 1 Application for Grant | Statutory Form 1 application for grant of patent with inventor and applicant declarations. |
| `Sajimora_Patent_Audit_Memorandum_Final.md` / `.pdf` | Patent Audit Memorandum | Legal and technical memorandum evaluating novel claims, prior art distinctions, and patentability. |
| `Sajimora_Invention_Evidence_Matrix.md` | Invention Evidence Matrix | Maps each patent claim directly to specific source code files, lines, and benchmark proofs in the repo. |
| `Sajimora_PreFiling_Checklist.md` / `.pdf` | Pre-filing compliance checklist | Complete legal checklist verifying inventor signatures, priority dates, and statutory requirements. |
| `Sajimora_Disclosure_Gap_and_Priority_Risk_Report.md` | Risk & gap assessment | Evaluates disclosure completeness and priority date preservation risks. |
| `Sajimora_Comprehensive_Revision_Diff.md` | Patent revision diff | Line-by-line diff tracking enhancements and additions made across patent drafts. |
| `Sajimora_Rectification_Report.md` | Claim rectification report | Technical review rectifying formal claims and specification language. |
| `Sajimora_Patent_Drawings.pdf` | Patent drawings document | Formal consolidated patent drawing sheets. |
| `Sajimora_Comprehensive_Patent_Drawings_Final.pdf` | Final patent drawings PDF | High-resolution publication-ready patent figures. |
| `Sajimora_Comprehensive_Form2_With_Drawings_Final.pdf` | Consolidated filing package | Single unified PDF containing Form 2 specification and all technical drawings. |
| `fig1_architecture_lifecycle.svg` / `.png` | Figure 1 | Architectural lifecycle of the capability-secured compiler and verification engine. |
| `fig2_execution_comparison.svg` / `.png` | Figure 2 | Execution flow comparison: traditional unverified AI code vs. Sajimora Truth Gate verification. |
| `fig3_compiler_state_lifecycle.png` | Figure 3 | Salsa incremental demand-driven query database lifecycle. |
| `fig4_multi_query_lifecycle.png` | Figure 4 | Multi-query dependency evaluation and cache invalidation mechanics. |
| `fig5_multiquery.png` | Figure 5 | Detailed multi-query resolution graph. |
| `fig6_memory.png` | Figure 6 | Sub-5ns RequestArena memory allocation and slab layout. |
| `fig_flow.png`, `fig_lifecycle.png`, `fig_retention.png`, `fig_before_after.png` | Auxiliary patent drawings | Detailed technical flowcharts and state diagrams supporting specific claims. |
| `phase5-patent-evidence.json` | Patent evidence dataset | Benchmark results and test execution logs supporting formal claims. |
| `phase6-production-evidence.json` | Production verification evidence | Empirical evidence from production repository verifications. |
| `phase7-native-thingsboard-evidence.json`| ThingsBoard IoT verification evidence | Empirical evidence verifying complex IoT backend contracts. |
| `zod-phase5-patent-evidence.db` | Patent evidence SQLite DB | Persistent database containing queryable evidence records. |
| `build_*.py` (10 Python scripts) | Document build automation | Automated Python scripts compiling Markdown specifications into compliant PDFs and Word documents. |
| `export_svgs.py` / `export_all_svgs.py` | Drawing export scripts | Converts SVG patent drawings to high-DPI PNGs and PDF vector sheets. |
| `scan_paths.py` | Path validation utility | Verifies code reference paths across patent deliverables. |
| `revise_specification_md.py` | Specification revision utility | Updates patent specification text with latest benchmark figures. |

---

## 14. Master Feature Matrix

| Capability / Feature | Key Implementing Files | Primary User Interface |
| :--- | :--- | :--- |
| **Lossless CST Parsing & Syntax** | `crates/compiler/sajimora-syntax/src/*`, `crates/compiler/sajimora-parser/src/*` | `sjm parse <file>` |
| **Affine Ownership & Borrow Checking** | `crates/compiler/sajimora-types/src/ownership.rs`, `src/checker.rs` | `sjm check <file>` |
| **Capability Effect System** | `crates/compiler/sajimora-types/src/capability.rs` | `sjm check <file>` |
| **Sub-5ns RequestArena Memory** | `crates/compiler/sajimora-codegen/src/arena.rs`, `crates/compiler/sajimora-types/src/memory.rs` | Automatic in generated code |
| **Native Cranelift JIT Compilation** | `crates/compiler/sajimora-codegen/src/jit.rs`, `src/standalone.rs` | `sjm run <file>` |
| **Rowan Truth Gate Intent Expansion** | `crates/compiler/sajimora-ai/src/gate.rs`, `src/expand.rs` | `sjm expand <file>` |
| **C-ABI Header Generation** | `crates/compiler/sajimora-ffi/src/c_header.rs` | `sjm export-c <file>` |
| **Language Server Protocol (LSP)** | `crates/compiler/sajimora-lsp/src/*`, `editors/*` | VS Code / Cursor IDE |
| **Spring Boot Contract Extraction** | `crates/platform/source-index/src/java_routes.rs`, `src/java.rs` | `sajimora extract-backend` |
| **TypeScript Client Extraction** | `crates/platform/source-index/src/ts_routes.rs`, `src/ts_shape.rs` | `sajimora extract-frontend` |
| **Mathematical Wire Inclusion Algebra** | `crates/platform/contract-core/src/inclusion.rs`, `src/comparison.rs` | `sajimora verify` |
| **Ed25519 Cryptographic Envelope Sealing** | `crates/platform/contract-core/src/envelope.rs`, `crates/cli/sajimora-cli/src/sign.rs` | `sajimora sign`, `sajimora keygen` |
| **Model Context Protocol (MCP) Server** | `crates/platform/sajimora-mcp/src/*` | Cursor / Claude Desktop MCP |
| **Behavioral Bisimulation Regression Gate** | `crates/platform/verifier/src/bisim.rs`, `src/cfg.rs` | `sajimora diff` / `sajimora verify-behavior` |
| **Bounded Symbolic Branch Test Generator** | `crates/platform/verifier/src/symbolic.rs`, `crates/cli/sajimora-cli/src/gen_unit.rs` | `sajimora unit` / `sajimora gen-unit` |
| **Metamorphic Invariant Test Synthesizer**| `crates/platform/verifier/src/invariants.rs` | `sajimora props` / `sajimora invariants` |
| **Autonomous Test Call-Site Auto-Healer** | `crates/cli/sajimora-cli/src/heal.rs` | `sajimora fix` / `sajimora heal` |
| **Sub-Second "What-If" Schema Mutation** | `crates/cli/sajimora-cli/src/what_if.rs`, `crates/platform/sajimora-mcp/src/what_if.rs` | `sajimora what-if` |
| **Interactive Terminal & Web Dashboard** | `crates/cli/sajimora-cli/src/dashboard.rs`, `site/benchmark.html` | `sajimora dashboard` |
| **Autonomous AI Intent Engine** | `ai-engine/*`, `models/*`, `schemas/*` | `python -m ai-engine.execution.agent_executor` |

---

*Catalog compiled for Sajimora Monorepo version 0.5.0. All rights reserved.*
