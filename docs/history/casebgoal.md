Goal
Make Sajimora useful on ordinary TypeScript repositories without weakening the existing certified path.
The product should provide:
- certified verdicts where the frozen pipeline can prove them;
- broader compiler-backed impact analysis elsewhere;
- concrete consumer breakage traces, not vague “likely” labels.
Target architecture
Git parent/candidate
        ↓
sealed Git-tree materialization
        ↓
shared revision/project model
        ├── Certified F0 pipeline
        │     └── PRESERVED / VIOLATED / NOT_APPLICABLE / UNKNOWN
        │
        └── Broad TypeScript analyzer
              └── consumer impact findings
        ↓
result reconciler
        ↓
user report / CI / IDE
The existing certified pipeline remains authoritative for certified results.
The broad analyzer must never upgrade:
UNKNOWN → certified PRESERVED or VIOLATED
Phase 1 — Define the result contract
Create explicit result types:
Certified
- PRESERVED
- VIOLATED
- NOT_APPLICABLE
- UNKNOWN
Advisory
- LIKELY_PRESERVED
- LIKELY_VIOLATED
- INCONCLUSIVE
- ANALYSIS_ERROR
Every result should include:
- parent/candidate commit SHA;
- provider declaration;
- consumer file and span;
- dependency path;
- compiler version;
- compiler options;
- completeness status;
- evidence references;
- diagnostics;
- confidence rationale;
- certification status.
Phase 2 — Build a sealed TypeScript compiler host
Use the TypeScript compiler API, but make it deterministic:
- read only from the sealed parent/candidate filesystem;
- no host filesystem fallback;
- no network access;
- pinned TypeScript version;
- explicit compiler options;
- recorded module-resolution traces;
- exact parent/candidate separation;
- bounded memory/time budgets;
- deterministic file ordering.
The compiler host must report unresolved files and unsupported configuration rather than silently resolving from the host machine.
Phase 3 — Extract provider changes
For each parent/candidate pair:
- identify the changed provider declaration;
- extract before/after signatures or type structures;
- classify the semantic change;
- retain source spans and canonical declaration IDs;
- record whether identity is Case-A or Case-B.
Examples:
- parameter removed;
- parameter narrowed;
- return type widened;
- property removed;
- property made optional;
- overload changed;
- export removed.
Phase 4 — Discover consumers
Build a compiler-backed consumer graph:
- imports and re-exports;
- direct symbol references;
- property/member accesses;
- calls;
- assignments;
- argument positions;
- return positions;
- type annotations;
- JSX references where applicable.
For every consumer, retain:
- source location;
- resolved symbol;
- parent/candidate declaration;
- dependency path;
- resolution completeness;
- whether the reference is direct or transitive.
Phase 5 — Compare consumer behavior
Analyze parent and candidate independently, then diff diagnostics and inferred types.
Classify each consumer:
- unaffected;
- newly failing;
- newly widened but safe;
- newly narrowed;
- unresolved;
- compiler-configuration dependent.
A violation should include the exact failing use site, for example:
consumer.ts:18
const user: User = getUser(id)

Candidate diagnostic:
Type 'User | undefined' is not assignable to type 'User'
Phase 6 — Produce impact traces
Each finding should include:
provider → imported symbol → consumer → usage site → diagnostic
Example:
api.ts:42 getUser
  ↓
service.ts:12 imported getUser
  ↓
ui.tsx:18 getUser(id).name
  ↓
candidate impact: possibly undefined member access
If closure is incomplete:
INCONCLUSIVE
3 consumers analyzed
2 dependencies unresolved
Never describe an incomplete analysis as preserved.
Phase 7 — Reconciliation policy
Use strict precedence:
1. Certified VIOLATED → final certified VIOLATED.
2. Certified PRESERVED → final certified PRESERVED.
3. Certified NOT_APPLICABLE → final certified NOT_APPLICABLE.
4. Certified UNKNOWN + advisory result → certified UNKNOWN, plus advisory finding.
5. Conflicting results → certified UNKNOWN, conflict report.
The broad analyzer may enrich explanations but cannot bypass Gates 1–10 or VerdictAuthority.
Phase 8 — User-facing output
Show two panels:
Certified result
Certified verdict: UNKNOWN
Reason: unsupported TypeScript construct at Gate 4
Broader impact analysis
Advisory result: LIKELY_VIOLATED
Confidence: HIGH
Consumers affected: 3
Consumers analyzed: 27
Unresolved dependencies: 0
Include expandable evidence:
- provider change;
- affected consumers;
- exact spans;
- diagnostics;
- dependency graph;
- compiler assumptions;
- unresolved/omitted areas;
- parent/candidate hashes.
Phase 9 — Validation
Build a benchmark containing:
- preserved changes;
- real breaking changes;
- deletions;
- type narrowing/widening;
- overload changes;
- JSX consumers;
- generics;
- package subpaths;
- unresolved dependencies;
- Case-B identity changes.
Measure:
- consumer discovery recall;
- true-positive rate;
- false-positive rate;
- false-negative rate;
- unresolved rate;
- certified/advisory agreement;
- runtime;
- peak RSS;
- deterministic repeatability.
Phase 10 — Gradual certification
Do not immediately certify the broad analyzer.
First run it in advisory mode. Promote a capability into a future certified profile only when it has:
- sealed evidence;
- deterministic replay;
- independently verifiable resolution;
- complete consumer coverage;
- explicit proof rules;
- adversarial tests;
- stable benchmark results.
Possible future profiles:
F0: small hand-verifiable subset
F1: broader sealed compiler-backed subset
Recommended implementation order
1. Result contract and report schema.
2. Sealed compiler host.
3. Provider declaration diffing.
4. Direct consumer discovery.
5. Before/after diagnostic comparison.
6. Impact traces and completeness reporting.
7. CI/JSON output.
8. IDE visualization.
9. Benchmark and calibration.
10. Promotion of selected capabilities into certified F1.
Success criteria
The first useful release should demonstrate:
- certified results remain unchanged;
- ordinary repositories receive concrete consumer-impact explanations;
- no host filesystem leakage;
- no unsafe positive certified verdicts;
- incomplete analysis is explicitly labeled;
- deterministic repeated output;
- users can see exactly which consumers break and why.