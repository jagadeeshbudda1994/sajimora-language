# Polyrepo Architecture: Contract IR Artifact Exchange

## The Problem in Polyrepos

1. **Frontend developers don't have Java/Maven installed**, and backend developers don't want to install Node/NPM.
2. **Security & Permissions**: Frontend engineers may not have read/write access to the private backend Git repository (and vice versa).
3. **Bandwidth & Speed**: Cloning a massive multi-gigabyte backend repository just to check frontend types is impractical.

---

## The Solution: The "Contract IR Artifact" Exchange

Because Sajimora already operates on a **Universal Canonical Contract IR** (`CanonicalContractIR.ts`), we can decouple the backend extraction from the frontend verification. Each repository’s CI exports contracts, and the other side reads approved, versioned artifacts.

> **CRITICAL PREREQUISITE:** Recursive compatibility, strict completeness, and serializer correctness must be implemented *before* artifact distribution. Otherwise, the exchange simply distributes incorrect, partial contracts.

```mermaid
flowchart TD
    subgraph Backend ["Backend Repository (github.com/org/backend)"]
        BDev["Developer edits Java / Spring"] --> BExport["sajimora export-contract (Proposed)"]
    end
    
    subgraph Frontend ["Frontend Repository (github.com/org/frontend)"]
        FDev["Developer edits React / TS"] --> FExport["sajimora export-contract (Proposed)"]
        FDev --> FCheck["sajimora check-contract (Proposed)"]
    end

    BExport -- Produces sealed backend contract --> BContract["backend-contract.json"]
    FExport -- Produces sealed client contract --> FContract["frontend-contract.json"]
    
    BContract -- Ingested by Frontend CI --> FCheck
    FContract -- Ingested by Backend CI --> BCheck["sajimora check-contract (Proposed)"]

    style BContract fill:#f9f,stroke:#333,stroke-width:2px
    style FContract fill:#9cf,stroke:#333,stroke-width:2px
```

### Artifact Details: The Shared Envelope

Both Backend and Frontend artifacts are wrapped in a single, unified schema envelope ensuring authenticity, completeness, and traceability.

**Shared Envelope Metadata:**
- **Schema Version:** Version of the Canonical Contract IR.
- **Repository/Service ID:** Canonical identity of the producing project.
- **Identity:** Resolved commit SHA or snapshot ID.
- **Integrity:** Content digest (computed via canonical JSON serialization, excluding the digest and signature fields themselves).
- **Tooling:** Tool/profile versions and configuration fingerprint.
- **State:** Completeness flags and extraction blockers.

#### `backend-contract.json` (Payload)
- **Service Identity:** Base URL mappings, proxy prefixes, method, route constraints, and request/response direction.
- **Canonical Wire Shapes:** Property names, types, nullability, required/optional boundaries.

#### `frontend-contract.json` (Payload)
- **Consumer Details:** HTTP calls, request shapes, and response expectations.
- **Decoder Behavior:** Strict vs. passthrough decoder types.
- **Locations & Traceability:** Consumer file paths and component locations.

---

## How It Works in Practice

### Workflow A: Backend PR (Preventing Breaking Changes at the Source)
When a backend developer opens a PR:
1. **Backend CI** exports contracts (proposed) for both the PR **base** (parent) and **candidate**.
2. **Backend CI** runs Sajimora (proposed), comparing *both* base and candidate against selected `frontend-contract.json` deployed versions.
3. **CI advisory report/comment**: 
   > ⚠️ **Sajimora Advisory**: Potential contract mismatch affecting 3 identified consumer sites in the production Web Portal (`src/pages/OrdersPage.tsx:42`). Coordinate with the frontend team or maintain backwards compatibility.

*(Note: The backend exporter still requires its own runtime and qualified extraction dependencies; the artifact exchange simply removes this burden from frontend users).*

### Workflow B: Frontend PR (Preventing Outdated or Broken API Calls)
When a frontend developer builds a new UI feature:
1. They don't need the Java backend repo or JDK installed.
2. **Frontend CI** runs Sajimora check (proposed), comparing the frontend **base** and **candidate** against each selected backend version. This explicitly distinguishes existing, legacy mismatches from newly introduced ones.
3. Sajimora inspects their TypeScript AST, verifying against the backend shapes.

### Workflow C: Local Multi-Folder Workspace (Dual-Repo)
Sajimora has a **proposed capability** for dual-root targeting:
```bash
sajimora check --backend-repo ./backend --frontend-repo ./frontend
```
*(Note: This is currently undefined. When implemented, it must capture each repository independently with explicit parent/candidate selectors, binding the report to both immutable snapshot identities).*

---

## Critical Architectural Constraints

### 1. Compatibility Outcomes (Decision Table)
Compatibility rules dictate strict directional recursive validation. *Note: A `LIKELY_PRESERVED` outcome for a single rule does not establish overall preservation. Overall preservation is prohibited unless every relevant obligation is fully resolved and compatible.*

| Scenario | Rule Outcome |
| :--- | :--- |
| **Endpoint Deletion** | `LIKELY_VIOLATED` if any active consumer expects it. |
| **Added Response Field** | `LIKELY_VIOLATED` if the backend may emit a field the strict decoder rejects; otherwise `LIKELY_PRESERVED` for this obligation. |
| **Removed Optional Response Field** | `LIKELY_PRESERVED` *only* if consumer behavior cleanly tolerates absence; `LIKELY_VIOLATED` if consumer assumes presence. |
| **Added Required Request Field** | `LIKELY_VIOLATED` if the frontend request payload does not provide it. |
| **Added Response Enum Value** | `LIKELY_VIOLATED` if the frontend strict-matches or expects only the old values. |
| **Removed Request Enum Value** | `LIKELY_VIOLATED` if active consumers might still send it. |
| **Nullability Added (Response)** | `LIKELY_VIOLATED` if consumer types do not handle `null`. |

### 2. Incomplete-Export Handling
- **Missing != Deleted**: Missing facts within an incomplete extraction scope are strictly `UNRESOLVED`, never interpreted as deletions.
- **Reporting Definite Violations**: Definite violations can and should be reported alongside blockers.
- **Prohibited Preservation**: `LIKELY_PRESERVED` is strictly **prohibited** unless *every* relevant obligation is fully resolved.

### 3. Deployment Selection & Rollout
- **Inventory Sourcing**: The CI/CD release management system must supply the inventory of relevant deployed artifact versions (e.g., "what is currently running in prod/staging"). Pinning alone does not establish relevance.
- **Fallback**: If the inventory is unavailable, the analysis must fail or clearly state `INCONCLUSIVE`.
- **Coordinated Deployment**: Two repaired PRs can still break production if deployed in the wrong order. Rollout windows and deployment order must be established.

### 4. Authenticity Verification
- A digest identifies bytes but does not authenticate the producer.
- **Authentication**: Artifacts must be fetched from a trusted publication channel (e.g., internal Artifactory, S3 with IAM access controls) or pass cryptographic signature verification.
- **Rejection Behavior**: If the configured policy requires signatures or trusted provenance, unauthenticated/unauthorized producers must immediately trigger rejection and an `ANALYSIS_ERROR`.

### 5. Information Disclosure (No Implementation Source by Default)
While zero implementation source code is included, the artifact is *not* "Zero IP leakage". Endpoint names, shapes, and consumer locations still disclose sensitive API structures, and the current IR includes provenance.

### 6. Performance Reality
Target sizes (15–50 KB) and execution speeds are currently unmeasured targets pending strict benchmark validation.
