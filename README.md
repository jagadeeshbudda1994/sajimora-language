# Sajimora: Rust-First, AI-Native Programming & Repository Intelligence Platform

> **"LLM Proposes. Sajimora Verifies."**  
> *A unified platform delivering capability-secure systems compilation and enterprise-grade cross-language API verification.*

---

## What is Sajimora?

Sajimora is an integrated software engineering platform uniting two core pillars:

1. **Sajimora Language (`sjm`):** A capability-secured, statically typed systems programming language with pythonic indentation, sub-5ns RequestArena memory allocation, Cranelift JIT execution, and compiler-enforced intent verification via the **Rowan Truth Gate**.
2. **Sajimora Platform (`sajimora`):** A high-performance, deterministic contract analysis engine that inspects polyglot codebases (Java Spring, NestJS, Next.js, Angular, React) and mathematically proves whether API changes break frontend or downstream consumers before deployment.

---

## Monorepo Architecture

```
E:\sajimora/
├── crates/
│   ├── compiler/          # Rowan CST, Salsa DB, Types, and Cranelift codegen
│   ├── platform/          # Contract-core, Source-index, Verifier, and MCP server
│   └── cli/
│       ├── sjm-cli/       # Developer language toolchain binary (sjm)
│       └── sajimora-cli/  # Enterprise verification CLI binary (sajimora)
├── ai-engine/             # Grounded AI intent engine & execution planner
├── models/                # GGUF model distribution and cryptographic manifests
├── examples/              # Reference services written in .sjm
├── fixtures/              # Preserved golden test fixtures and multi-repo evidence
├── docs/                  # Technical whitepaper, specifications, and roadmaps
└── site/                  # Production landing page and benchmark viewer
```

---

## Quickstart

### Build the Toolchain
```bash
cargo build --release
```

### 1. Language & Intent Features (`sjm`)
```bash
# Execute standalone application natively via Cranelift JIT
cargo run --release -p sajimora-lang-cli -- run examples/standalone_demo.sjm

# Expand natural language intent blocks through the Rowan Truth Gate
cargo run --release -p sajimora-lang-cli -- expand examples/intent_demo.sjm

# Export C-ABI compatible ANSI C99 headers
cargo run --release -p sajimora-lang-cli -- export-c examples/user_service.sjm
```

### 2. Polyglot Verification Features (`sajimora`)
```bash
# Run deterministic contract verification across Java and TypeScript
cargo run --release -p sajimora-platform-cli -- verify

# Start native MCP server for Cursor and Claude Desktop
cargo run --release -p sajimora-mcp
```

---

## Subsystem Contracts & Verification

Sajimora enforces three immutable boundaries:
* **The Intent Contract:** AI emits candidate Canonical Intermediate Representation (CIR) or `.sjm` syntax, never arbitrary unverified code execution.
* **The Compiler Contract:** The compiler validates all ASTs through Rowan and Salsa, failing closed on capability or type violations.
* **The Verification Contract:** The platform evaluates wire inclusion algebra using deterministic SMT solvers and Ed25519 sealed evidence.

---

## License

* **Core Compiler & Language (`crates/compiler/*`):** Apache License, Version 2.0.
* **Enterprise Verification Platform (`crates/platform/*`, `ai-engine/*`):** Sajimora Software License Agreement (Proprietary Evaluation & Commercial).
