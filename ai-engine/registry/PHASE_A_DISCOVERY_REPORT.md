# Phase A — Repository and Interface Discovery Report

**Subsystem:** Sajimora Intelligent AI v1  
**Source Repository:** `E:\sajimora-lang` (Inspected strictly READ-ONLY)  
**Execution Environment:** `E:\sajimora-v32`  
**Status:** Completed & Frozen  

---

## 1. Verified Architecture & Subsystem Inventory

During Phase A, all 11 core Rust crates in `E:\sajimora-lang\crates` were inspected to catalog real, implemented interfaces without making any assumptions or modifying any core source files.

### A. Salsa Incremental Query Engine (`sajimora-hir`)
* **Tracked Query:** `lower_hir_query(db: &dyn HirDb, file: SourceFile) -> SymbolTable`
  - Defined in `crates/sajimora-hir/src/db.rs`.
  - Takes a Salsa input `SourceFile { path: String, text: String }`.
  - Parses text through `sajimora_parser::parse` into a Rowan CST, then lowers it into a strongly typed `SymbolTable`.
* **Salsa Database:** `pub trait HirDb: salsa::Database` and `pub struct Database` implementing `salsa::Database`.
* **HIR Definitions:** `SymbolTable`, `SchemaDef`, `RecordDef`, `FieldDef`, `UpcastDef`, `DowncastDef`, `ServiceDef`, `RouteDef`.

### B. Rowan Lossless Concrete Syntax Tree (`sajimora-syntax`, `sajimora-parser`)
* **Grammar & Syntax Kinds:** 236 distinct `SyntaxKind` variants in `crates/sajimora-syntax/src/syntax_kind.rs`.
  - **Composite Nodes:** `SourceFile`, `ChoicesDecl`, `SchemaDecl`, `RecordDecl`, `FieldDecl`, `ServiceDecl`, `RouteDecl`, `FunctionDecl`, `StartDecl`, `IntentStmt`, `UpcastBlock`, `DowncastBlock`.
  - **Inline Intent Anchor:** `IntentPrompt` (`?>`) and `IntentStmt`.
* **Lossless Parser:** `sajimora_parser::parse(text: &str) -> (sajimora_syntax::SyntaxNode, Vec<ParseError>)`.
  - Guarantees lossless round-trip CST representation with full trivia preservation.

### C. Contract Verification Authority (`sajimora-contract`)
* **Sole Arbiter:** `VerdictAuthority::evaluate_evolution(table: &SymbolTable, previous_envelope: Option<&ContractArtifactEnvelope>) -> Verdict`.
  - Located in `crates/sajimora-contract/src/authority.rs`.
  - **Enforces Bidirectional Invariants:**
    1. Inbound Upcast: Added fields without default values must have an upcast block.
    2. Outbound Downcast: Removed or renamed fields must have a downcast block.
  - **Verdicts:** `Verdict::Pass`, `Verdict::Inconclusive(String)`, `Verdict::Violation(Vec<ContractViolation>)`.
* **Artifact Envelope:** `ContractArtifactEnvelope` with SHA-256 canonical digest integrity verification (`verify_integrity()`).

### D. Grounded Intent Expansion & Truth Gate (`sajimora-ai`)
* **Slot Tagger:** `SlotTagger::extract_slots(prompt: &str) -> IntentSlots`.
  - Identifies `action`, `entity`, `http_method`, `route_path`, `param_name`, `error_status`.
* **TruthGate:** `TruthGate::validate_expansion(prompt: &str, slots: &IntentSlots, code: &str) -> Result<(), String>`.
  - Ensures AI-generated expansions do not hallucinate endpoints or fields ungrounded by the intent slots.
* **Expand Engine:** `ExpandEngine::expand_intents(source_text: &str) -> Result<String, Vec<String>>`.
  - In-place AST transformation replacing `?>` intent blocks with verified Sajimora code.

### E. Native Codegen & Runtime (`sajimora-codegen`, `sajimora-runtime`)
* **Cranelift JIT Compiler:** `CraneliftCompiler` compiling endpoints into executable function pointers.
* **AOT Native Compiler:** `StandaloneAotEmitter` generating standalone native binaries.
* **Runtime Drivers:** `DatabaseDriver` (SQLite), `HttpServer`, `MailerDriver`, `SandboxedFs`.

### F. CLI Toolchain (`sajimora-cli`)
* **Executable:** `E:\sajimora-lang\target\release\sjm.exe`.
* **Implemented Subcommands:**
  - `sjm parse <file> [--trivia]`
  - `sjm check <file> [--json] [--target <mode>]`
  - `sjm symbols <file>`
  - `sjm lock <file>`
  - `sjm run <file>`
  - `sjm expand <file>`
  - `sjm serve <file>`
  - `sjm build <file> [-o <out>]`
  - `sjm export-c <file>`
  - `sjm verify-native <file>`
  - `sjm graph <file>`
  - `sjm bench`

---

## 2. Capability Registry & Mapping

The formal capability registry has been committed to:
[`ai-engine/registry/sajimora_capability_manifest.json`](file:///E:/sajimora-v32/ai-engine/registry/sajimora_capability_manifest.json)

It defines 13 canonical internal capabilities, each specifying:
- Stable ID (e.g. `salsa.lower_hir`, `contract.evaluate_evolution`, `rowan.parse_cst`)
- Source provenance (crate, file, signature)
- Authority gate (`VerdictAuthority`, `TruthGate`, `CompilerTypeChecker`)
- Required permissions and inputs/outputs.

---

## 3. Compact Intermediate Representation (CIR v1.0)

The CIR v1.0 schema has been frozen and committed:
- **JSON Schema:** [`ai-engine/candidate-schema/cir_schema_v1.json`](file:///E:/sajimora-v32/ai-engine/candidate-schema/cir_schema_v1.json)
- **Pydantic Validation Model:** [`ai-engine/candidate-schema/cir_model.py`](file:///E:/sajimora-v32/ai-engine/candidate-schema/cir_model.py)

### The Canonical Boundary
```mermaid
graph TD
    User[Developer Natural Intent] --> IntentInterp[AI Profile: intent_interpreter]
    IntentInterp --> CIR[Compact Intermediate Representation CIR v1.0]
    CIR --> PydanticVal[Pydantic CIR Policy Validator]
    PydanticVal --> DetPlanner[Deterministic Execution Planner]
    DetPlanner --> CapReg[Sajimora Capability Registry]
    CapReg --> Salsa[Salsa HirDb: lower_hir_query]
    CapReg --> Rowan[Rowan CST: parse_cst]
    CapReg --> Verdict[VerdictAuthority: evaluate_evolution]
    CapReg --> TruthGate[TruthGate Grounder]
    Verdict --> FinalResult[Deterministic Final Verification]
```

Under this model, the neural network **never chooses or specifies internal compiler function names**. It generates domain intents, targets, requirements, and constraints; the deterministic execution planner binds them to the verified capability registry.
