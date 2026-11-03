# Sajimora Rust CLI and MCP implementation handoff

Date: 2026-10-02. Status: ready for implementation; no Rust code has been created by this plan.

## 1. Objective and ownership

Deliver a native Rust artifact checker, then expose the same comparison service through an MCP stdio server. Preserve the existing TypeScript/Java extraction infrastructure. The first release consumes sealed JSON artifacts and does not need Node to perform artifact comparison.

The implementation agent owns code, fixtures, tests, build integration, and implementation status updates. The agent preparing this plan remains an auditor: review real code and behavior, reproduce bugs, examine parity evidence, and report findings. The auditor does not implement the migration. Do not interpret this document as authorization to publish, deploy, delete the existing engine, or message another chat.

User intent is gradual migration, with reduced exposure of proprietary comparison logic. A Rust binary does not prevent reverse engineering, and a Rust wrapper does not protect JavaScript shipped alongside it. Avoid promising source secrecy or tamper-proof licensing.

## 2. Scope and boundaries

First milestone: `sajimora check-contract` reads base, candidate, and one or more target artifacts; validates and authenticates them; compares directional wire obligations; returns a structured advisory report with delta, artifact references, evidence, and completeness.

Second milestone: `sajimora mcp` exposes artifact comparison through the same Rust library. This release does not expose repository-analysis tools backed by incomplete compiler migrations.

Do not port TypeScript compiler semantics, repository indexing, database/storage pipelines, certified verdict authority, Java parsing, or all analysis engines in this project. Rust artifact comparison remains `ADVISORY_ONLY`; migration does not confer certification.

Keep these implementation files in TypeScript:

- `packages/analysis/src/sajimora/cross-language/TypeScriptContractParser.ts`
- `TypeScriptHttpClientExtractor.ts`, `HttpClientAdapters.ts`, `UrlConstantResolver.ts` in that directory.
- `JavaWireModelEngine.ts`, `JavaHttpEndpointExtractor.ts`, `JacksonWireShapeExtractor.ts`, `LombokSynthesizer.ts`, `SpringContainerUnwrapper.ts` in that directory.
- `CrossLanguageSnapshotPair.ts`, the snapshot, indexing, and compiler-backed production modules.
- `scripts/sajimora/exportContract.ts` and `scripts/sajimora/exportFrontendContract.ts`.
- Existing comparison engines remain available as reference implementations until explicitly retired after audit.

## 3. File migration map

All source paths below are relative to `E:/sajimora-v32`. Rust paths are proposed new files.

| TypeScript source | Rust destination | Responsibility |
| --- | --- | --- |
| `packages/analysis/src/sajimora/cross-language/CanonicalContractIR.ts` | `rust/crates/contract-core/src/ir.rs` | Tagged wire types, endpoint and property contracts |
| `CrossLanguageContracts.ts` in the same directory | `contract-core/src/report.rs`, `identity.rs` | Report DTOs, assurance, verdicts, finding IDs |
| `ContractArtifactEnvelope.ts` in the same directory | `contract-core/src/envelope.rs`, `canonical.rs` | Envelope DTOs, canonical bytes, integrity |
| `ArtifactSchemaValidation.ts` in the same directory | `contract-core/src/validation.rs` | Deep bounded admission |
| `ArtifactAdmission.ts` in the same directory | `contract-core/src/admission.rs` | Caller-controlled producer trust |
| `EndpointIdentity.ts` in the same directory | `contract-core/src/routes.rs` | Route normalization and matching |
| `WireInclusion.ts` in the same directory | `contract-core/src/inclusion.rs` | Produced-values subset of accepted-values |
| `ArtifactComparisonEngine.ts` in the same directory | `contract-core/src/comparison.rs` | Target-scoped orchestration and completeness |
| `AgentImpactJson.ts` in the same directory | `contract-core/src/serialization.rs` | Report output rules and limits |
| `scripts/sajimora/checkContract.ts` | `rust/crates/sajimora-cli/src/check_contract.rs` | CLI admission, baseline/delta, output |
| New MCP adapter | `rust/crates/sajimora-mcp/src/server.rs` | MCP transport and typed tool parameters |

Each shortened Rust destination above is under `rust/crates/`. Keep the core independent of CLI parsing and MCP runtime dependencies.

Proposed workspace:

```text
rust/
  Cargo.toml
  Cargo.lock
  rust-toolchain.toml
  crates/
    contract-core/{Cargo.toml,src/,tests/}
    sajimora-cli/{Cargo.toml,src/main.rs,src/check_contract.rs,tests/}
    sajimora-mcp/{Cargo.toml,src/lib.rs,src/server.rs,tests/}
  fixtures/{envelopes/,reports/,canonical/,trust/}
  parity/{generate-fixtures.ts,run-parity.ts,README.md}
  audit/{PHASE_STATUS.md,PARITY_RESULTS.json,KNOWN_LIMITATIONS.md}
```

## 4. Phase R0 — freeze the contract and qualify the reference

Read the current implementations, `POLYREPO_CODE_REVIEW_2026-10-02.md`, and the architecture document. Treat existing implementation as evidence, not as an infallible specification. Earlier documentation contains stale claims about unimplemented commands and canonicalization.

Record source hashes for all reference modules, Node/TypeScript versions, and the current Git revision plus hashes of uncommitted reference changes. This workspace contains substantial uncommitted work: do not reset, clean, or overwrite it. Create a manifest independent of commit SHA so tests actually identify the code used.

Use fixed JSON fixtures, not mutable scratch directories. Generate reference outputs from current TypeScript sources and verify imports do not resolve stale adjacent JavaScript. Generated files previously shadowed TypeScript; copies are in `scratch/polyrepo-generated-js-backup`. Do not restore them into source paths.

Document envelope and report extensions, optional-field omission versus null, validation limits, supported profiles, error classes, array ordering, and ID rules. Preserve existing external version strings unless a documented incompatibility requires a new version.

Known behavior requiring an explicit decision before freezing:

- Consumer traversal beyond HTTP call sites is not qualified. Exported frontend contracts have incomplete traversal. Do not convert them into fully preserved results.
- Request serialization, recursive TypeScript types, and unsupported Zod refinements remain UNKNOWN. A successful port must preserve uncertainty.
- Library comparison historically permits missing service mapping; CLI comparison requires mapping for relative URLs. Rust public comparison service should use the strict admission policy; compatibility-only helpers must be explicitly named and unavailable through CLI/MCP defaults.
- Route handler ambiguity, endpoint conditions/headers/query obligations, bodyless responses, and unsupported wire facts need independent checks. Mark unsupported relevant obligations unresolved rather than copying a false preservation result.
- Matching a client to an unrelated service must not fabricate a deletion. Conversely, skipping every target must not establish preservation: account for each client's mapped service/version coverage across the admitted target set. Evaluate deployed versions separately.
- Existing constraint inclusion is conservative and incomplete. Do not silently upgrade it to proof of compatibility or replicate an unsound constraint rule.
- Current counts and finding-ID semantics may need correction. Record corrections as intentional behavior changes, with independent expected fixtures.

Gate R0: an auditable reference manifest, fixture inventory, wire/report specification, and a disposition for every known semantic discrepancy. The 57 targeted TypeScript tests previously passed; the implementation agent must rerun them and record its own result. Directory-wide Vitest includes script-style files without Vitest suites and must not be reported as fully passing.

## 5. Phase R1 — Rust DTOs, canonicalization, and admission

Create the workspace and pin a Rust toolchain, dependency versions, and lockfile. Suggested dependency families: serde/serde_json for DTOs, SHA-256 and Ed25519 libraries for crypto, clap for CLI, and the official `rmcp` SDK with Tokio for MCP. Verify current APIs and licenses before selecting exact versions; avoid floating Git branches.

Use explicit tagged enums matching existing JSON discriminants. Validate recursively with budgets before comparison. Check invalid/missing required fields, duplicate property names, illegal kinds, invalid routes, malformed hashes, and unsupported profiles. Unknown fields must not disappear before digest verification: preserve the original parsed JSON value for hashing or reject them explicitly. Typed deserialize-and-reserialize is not automatically equivalent to hashing the envelope.

Canonicalization is a release-critical cross-language boundary:

- Current digest input sets top-level `integrity` to null and removes top-level `signature`. It does not simply remove both fields.
- Current TypeScript serializer sorts keys using JavaScript string ordering and serializes primitive numbers using `JSON.stringify`. Do not assume Rust map ordering or numeric rendering matches.
- Test UTF-16 key ordering including non-BMP keys, escaping, negative zero, exponent boundaries, large numeric values, and optional-field omission.
- Preserve array order. Reject duplicate JSON keys consistently at admission; do not allow parsers to hash different interpretations.
- Do not call the existing implementation fully RFC 8785 compliant without qualification. If strict JCS changes bytes, introduce an explicit versioned migration; do not break existing signatures under the V1 label.

Admission must check the bounded input, schema/profile, digest, and caller-controlled trust before analysis. Enforce the existing 20 MiB per-artifact limit while reading, not after allocating an unbounded input. Define aggregate target-count/input/work budgets and structured budget-exceeded behavior. Never treat truncation as completeness.

Trust policy: authorized `(repositoryId, serviceId)` entries; exact digest pins or Ed25519 public keys. `requireSignatures=true` must disallow digest-pin bypass. The current signature signs UTF-8 bytes of the lowercase hexadecimal digest, not raw SHA-256 bytes or entire JSON. Reject malformed keys, signatures, unauthorized producers, missing seals, and stale digests. `--trusted-local` is an explicit caller override that still requires schema/profile/integrity checks; it is never inferred from artifact contents or local file location.

Gate R1: exact cross-language canonical bytes, hashes, and signatures for the qualified V1 domain; adversarial malformed-input tests pass; no untrusted input reaches the comparator.

## 6. Phase R2 — routes, inclusion, comparison, and reporting

Implement directional inclusion: RESPONSE uses Java-produced values versus TS-accepted values; REQUEST uses TS-produced values versus Java-accepted values. Normalize nullable and optional metadata without conflating omission with null. Cover unions across multiple accepted branches, enums/literals, object required fields, strict extras, arrays, maps, and UNKNOWN nested at every position. Recursive/work budget exhaustion is unresolved, not a mismatch or empty object.

Route identity ignores parameter spelling but retains service, method, positional structure, regex, and wildcard constraints. Apply declared service base URLs and proxy prefixes with correct boundaries; qualify URI parsing and query handling. Unknown constraints, ambiguous overlapping handlers, and unsupported routing conditions must prevent preservation. REQUEST/RESPONSE contracts belong to a handler; removing one obligation does not necessarily delete that handler.

Admission validates same repository/service/kind for base and candidate, known envelope/report versions, qualified profiles, and the chosen API-version transition policy. Evaluate each relevant target independently. Report unmatched inventory obligations and target mismatches explicitly. Incomplete extraction cannot prove absence.

Use one verdict policy: `ANALYSIS_ERROR > LIKELY_VIOLATED > INCONCLUSIVE > LIKELY_PRESERVED`. Preserve definite supported violations alongside unrelated incomplete facts. Retain all candidate findings; compute new/existing/resolved delta separately. Never downgrade overall verdict by filtering legacy findings.

Keep comparison state per invocation. Concurrency must not mix unresolved evidence, counters, finding IDs, or linked clients. Reports include all artifact references/digests, source evidence when available, meaningful counts, and completeness dimensions that reflect actual coverage. Preserve stable ID byte rules and report ordering where qualified; document corrected ID behavior rather than hiding parity failures.

Gate R2: no unexplained differential mismatches, independently expected semantic regressions pass, multiple-target and repeated/concurrent-call tests pass. Parity alone is insufficient because both implementations can share a bug.

## 7. Phase R3 — native CLI

Implement:

```text
sajimora check-contract --base base.json --candidate candidate.json
  --target frontend.json [--target other.json]
  (--trust-policy policy.json | --trusted-local) [--out report.json]
```

Also provide `--help` and `--version`. Artifact comparison must run without Node or repository source files present. Use a shared service function for CLI and MCP, with identical defaults and admission rules.

Stdout contains exactly one JSON report when no output file is selected; diagnostics go to stderr. With `--out`, write atomically through a temporary file in the destination directory and report the destination on stderr. Test replace semantics on Windows. Bound output using a documented policy that exposes omissions, never by silently discarding violations.

Retain advisory exit semantics initially: valid reports including LIKELY_VIOLATED or INCONCLUSIVE exit 0; invocation/admission/tool failures exit nonzero with a structured error report where feasible. A build-breaking policy may be added later as an explicit flag, with separate tests. Do not silently change existing CI behavior.

Gate R3: real subprocess tests for valid, malformed, tampered, unauthorized, incomplete, baseline, multiple-target, Unicode/path-with-spaces, output-write failure, deterministic output, and Node-free operation.

## 8. Phase R4 — MCP stdio

Use the official Rust MCP SDK rather than hand-writing a partial JSON-RPC handshake. Let the SDK negotiate supported protocol versions; do not inherit the old plan's hard-coded 2024-11-05 implementation. Pin the audited SDK release.

Expose one first-release tool: `sajimora_check_contract`, with base/candidate paths and repeated target paths. Configure allowed filesystem roots, trust policy, and limits when starting the server. Tool input must not override producer policy, supply arbitrary public keys, or enable trusted-local bypass. If local trust is enabled for development, it is a server startup decision.

Resolve and validate paths under allowed roots, including symlinks/reparse points where supported. Prefer returning the report directly; omit arbitrary tool-controlled output writes. Bound tool inputs and concurrent jobs. Keep all diagnostics off stdout. Admission errors use SDK tool-error responses; valid advisory verdicts remain successful structured tool results. Cancellation and stdin EOF shut down cleanly.

Repository-analysis tools and Node-worker spawning are deferred to a separate audited milestone. If added later, use explicit executable/argv dispatch with no shell-string interpolation, bounded output, cancellation, and worker cleanup.

Gate R4: a real MCP client initializes, lists tools, calls valid/invalid cases, verifies CLI/MCP result equivalence, rejects unauthorized paths/policies, and confirms stdout framing, parallel-call isolation, cancellation, and EOF behavior.

## 9. Phase R5 — packaging and cutover

Build Windows x86-64 first because this workspace is Windows. Add Linux/macOS only with actual CI build and execution evidence. Record supported targets, dynamic runtime dependencies, executable checksums, licenses, and build instructions. Keep runtime dependencies distinct from build-time Node used for parity generation.

Use appropriate release optimization and optional symbol stripping, with private debug symbols retained for diagnostics. These are packaging choices, not source-protection guarantees. Do not embed secrets, signing private keys, or backend credentials.

Do not delete TypeScript implementations or redirect existing commands automatically. Produce a proposed cutover with evidence and rollback instructions. Default routing changes require the completed audit gates; publication remains a separate user action.

Gate R5: installation smoke test, real artifact export-to-Rust-check flow, release binary with Node absent, auditable parity evidence, and a documented fallback to the TypeScript command.

## 10. Required regression inventory

Minimum independent fixture categories:

1. Compatible/incompatible primitives, enum widening/narrowing, produced/accepted unions, nullable/optional wrapper and metadata combinations, nested arrays/maps/objects, strict extra fields.
2. Nested UNKNOWN, unsupported refinements/constraints, recursion/depth/work budget exhaustion, incomplete artifacts and truthful completeness.
3. Required missing request body, optional request property against required backend, optional response property against required frontend, bodyless response and relevant endpoint parameter obligations.
4. Parameter rename, constraints/wildcards, service mismatch, empty mapped inventory, missing mapping, declared absolute base, proxy boundary, ambiguous handler, missing API version coverage and multiple deployments.
5. Schema/profile/identity mismatch, invalid or missing seal, changed payload, unauthorized producer, valid/invalid signature, signature-required pin bypass, malformed/duplicate JSON keys and adversarial nesting.
6. Existing violation plus incomplete candidate, newly rejected enum member with legacy rejection, findings from different clients/directions/targets, resolved delta and deterministic ordering.
7. Canonical Unicode/numeric/escaping boundaries, unknown-field retention or rejection, signature interoperability, byte-identical ID fixtures.
8. CLI and MCP parity, Windows paths, trust-mode exclusivity, invalid flags, bounded reads/writes, concurrent calls and process lifecycle.

## 11. Audit workflow and acceptance evidence

After each phase, the implementer updates `rust/audit/PHASE_STATUS.md` with completed scope, changed files, source manifest, exact commands, exit codes, test totals, failing cases, intentional semantic changes, and limitations. Avoid claims such as "all tests pass" when only selected suites ran. A phase may proceed provisionally, but dependent release gates remain unaccepted until audit dispositions are closed.

Auditor checks real implementation, runs targeted adversarial reproductions, and records P1/P2 findings with exact files/lines. Critical trust, digest, false-preservation, scope-completeness, or isolation bugs block release. The implementer fixes findings; the auditor verifies fixes independently. Do not have the implementation agent approve its own audit gates.

Validation commands to establish as the workspace is implemented:

```text
cargo fmt --manifest-path rust/Cargo.toml --all -- --check
cargo clippy --manifest-path rust/Cargo.toml --workspace --all-targets --locked -- -D warnings
cargo test --manifest-path rust/Cargo.toml --workspace --locked
cargo build --manifest-path rust/Cargo.toml --release --locked
node scripts/test-runtime/run-tsx-command.cjs rust/parity/run-parity.ts
npm run build
```

Keep the 4 existing targeted Vitest suites (`ContractArtifactEnvelope`, `ArtifactComparisonEngine`, `ExportFrontendContract`, `PolyrepoCorrectness`) in the baseline check. Do not modify expected fixtures simply to make differential tests green. Every intentional difference needs a reason and an independent expected-behavior test.

Definition of done: native checker works without Node; artifact admission and comparison are qualified; CLI and MCP share the same service; parity and independent regression gates are accepted; unresolved extraction is visible; TypeScript exporters remain usable; documentation clearly distinguishes native artifact checking from compiler-backed repository analysis.

## 12. Prompt for the implementation agent

> Implement `SAJIMORA_RUST_CLI_MCP_IMPLEMENTATION_PLAN.md` in `E:/sajimora-v32`. Start with R0 and R1, then implement the Rust comparison core, native CLI, and MCP stdio adapter in phase order. Preserve all unrelated working-tree changes and keep compiler/extraction modules in TypeScript. Qualify current behavior before freezing fixtures; do not copy known unsoundness or silently change canonical digest rules. Record exact tests and limitations in `rust/audit/PHASE_STATUS.md` after each phase. Another agent owns independent audit; you own implementation and fixes. Do not delete or retire the existing engine, publish binaries, deploy, or claim complete consumer tracing. Deliver concrete code and evidence for audit.

## References

- Repository: `POLYREPO_CODE_REVIEW_2026-10-02.md`, `POLYREPO_CONTRACT_EXCHANGE_ARCHITECTURE.md`, `SAJIMORA_MCP_SERVER_IMPLEMENTATION_PLAN.md`. This Rust plan supersedes the Node-only/hard-coded-protocol transport choice for the new Rust adapter, not unrelated analysis requirements.
- [Official Rust MCP SDK](https://github.com/modelcontextprotocol/rust-sdk) and [rmcp documentation](https://github.com/modelcontextprotocol/rust-sdk/blob/main/crates/rmcp/README.md).
- [Cargo release profiles](https://doc.rust-lang.org/stable/cargo/reference/profiles.html).
- [Rust symbol-stripping limitations](https://doc.rust-lang.org/stable/rustc/codegen-options/index.html#strip).
