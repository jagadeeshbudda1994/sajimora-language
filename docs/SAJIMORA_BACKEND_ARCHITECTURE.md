# Sajimora Toolchain Backend Architecture Specification (Milestone M5.2)

## 1. Architectural Overview

The Sajimora compiler toolchain employs a **Dual-Backend Architecture** tailored for two distinct operational profiles:

```mermaid
flowchart TD
    A["Sajimora Source Code (.sjm)"] --> B["Rowan CST Parser (Lossless)"]
    B --> C["Salsa HIR Lowering & Gate 1 Type / Capability Checker"]
    C --> D{"Execution Target Mode"}
    
    subgraph JIT_Backend ["Tier 1: Cranelift JIT Engine (Dynamic / Development)"]
        D -->|"sjm run / microservices"| E["sajimora_codegen::StandaloneCompiler & CraneliftCompiler"]
        E --> F["Cranelift IR (CLIF) Generation"]
        F --> G["Host Machine Code Generation (x86_64 / AArch64)"]
        G --> H["Executable Memory Execution (Sub-microsecond latency)"]
    end

    subgraph AOT_Backend ["Tier 2: Native Standalone AOT Compiler (Production CLI)"]
        D -->|"sjm build --target standalone"| I["sajimora_codegen::StandaloneAotEmitter"]
        I --> J["Self-Contained Native Source Lowering (No external dependencies)"]
        J --> K["Platform-Native Compilation & Optimization (rustc -O)"]
        K --> L["Independent Standalone Executable (.exe / ELF / Mach-O)"]
    end
```

---

## 2. Backend Classification Matrix

| Dimension | Tier 1: Cranelift Standalone JIT | Tier 2: Native Standalone AOT |
| :--- | :--- | :--- |
| **Command** | `sjm run <file.sjm> --target standalone` | `sjm build <file.sjm> --target standalone` |
| **Core Engine** | `cranelift` / `cranelift-jit` / `cranelift-module` | `sajimora_codegen::StandaloneAotEmitter` + `rustc -O` |
| **Input Representation** | Lowered `sajimora_hir::SymbolTable` | Lowered `sajimora_hir::SymbolTable` |
| **Compilation Latency** | **Fast** (~5–10 ms cold JIT compile) | **Optimized** (~400–1200 ms native optimization) |
| **Execution Model** | Directly in-process via executable memory func ptr | Independent standalone OS process |
| **External Dependencies** | Zero external runtime dependencies | Zero external runtime dependencies |
| **HTTP Server / RequestArena** | **Zero** (Completely stripped for standalone targets) | **Zero** (Completely stripped for standalone targets) |
| **Runtime Bounds Safety** | Emits fail-closed panic `[E303]` (abort exit code 134) | Emits fail-closed panic `[E303]` (abort exit code 134) |

---

## 3. Rationale for the Dual-Backend Design Decision

1. **JIT for Developer Velocity & Microservices**:
   - Cranelift JIT provides sub-microsecond route dispatch (13.19 ns) and instantaneous local iteration without writing intermediate object files to disk.
   - Ideal for interactive development, test harnesses, and containerized microservice daemons.

2. **AOT for Production Distribution**:
   - Lowering the validated HIR symbol table directly to independent native source code and invoking `rustc -O` guarantees full platform-specific linker compatibility across all OS targets (MSVC on Windows, GNU/LLVM on Linux, Apple Clang on macOS) without requiring manual object-file linker management.
   - Emitted native code is strictly self-contained and carries zero external crate dependencies, producing minimal, highly optimized standalone executables.

3. **Roadmap for Direct Cranelift Object Emission**:
   - A direct `cranelift-object` backend emitting raw `.o` / `.obj` files directly to disk via `ObjectModule` is scheduled for future post-v1.0 releases as an alternative compilation tier.

