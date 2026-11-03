# The Sajimora Language User Manual & Reference Handbook
**Version 0.5.0 — Contract-First Systems & Services Programming Language**

---

## 1. Executive Overview

**Sajimora (`.sjm`)** is a statically-typed, contract-first systems programming language designed for high-performance microservices, mission-critical infrastructure, and deterministic distributed systems.

### Core Architectural Pillars
- **Lossless Rowan CST**: Indentation-sensitive grammar preserved byte-for-byte in a Red-Green Concrete Syntax Tree, enabling round-trip fidelity, instant formatting, and refactoring without AST loss.
- **Salsa Incremental Query Engine**: Demand-driven compiler architecture guaranteeing sub-50ms incremental recomputations (benchmarked at **2.93ms**).
- **Two-Tier Capability Security**: Granular compile-time capability tracking (`db.read`, `db.write`, `mail.send`, `Network.Socket`) preventing unauthorized ambient I/O.
- **Three-Region Memory Arenas**: 
  1. *Request Arena*: Ephemeral bump-pointer allocation per HTTP request with **1-CPU-cycle reset**.
  2. *Application Store*: Long-lived transactional persistence with mandatory compile-time `detach()` escape checking (`[E031]`).
  3. *Task Arena*: Structured concurrency lifetimes for `run concurrently:` blocks.
- **Cryptographic Evidence Protocol**: Bidirectional wire contract verification via RFC 8785 canonical JSON sorting, Ed25519 digital signatures, and mathematical Contravariant Inbound / Covariant Outbound evolution rules.
- **Cranelift Native Codegen**: Direct compilation into host x86_64 machine code executing routes in **sub-300ns**.
- **Embedded AI Intent Engine**: Offline single-pass slot tagging (< 1ms) with Salsa symbol grounding and Rowan Truth Gate verification, backed by a **fail-closed CI gate (`[E042]`)**.

---

## 2. Quickstart Tutorial

### 2.1 Writing Your First Service

Create a file named `user_service.sjm`:

```text
define choices for Role:
    Admin, Member, Guest

define choices for AccountStatus:
    Active, Suspended, PendingVerification

define schema User version 2:
    id is UUID
    email is Email
    display_name is Text (previously "name" in version 1)
    role is Role, default Member
    status is AccountStatus, default Active
    created_at is Timestamp

    # Inbound: Older v1 clients send requests with "name"
    upcast from version 1 as v1:
        set display_name to v1.name
        set role to Role.Member
        set status to AccountStatus.Active

    # Outbound: Older v1 clients expect "name" in responses
    downcast to version 1:
        set name to self.display_name

define error ApiError:
    NotFound(message is Text) with status 404
    Conflict(message is Text) with status 409

define service UserService using database as db (read, write), mailer as mail (send):

    # Route 1: Create User
    to create user from POST "/api/users" with body as User -> returns User or ApiError:
        if db has record in users where email is body.email:
            fail with ApiError.Conflict("Email already registered")

        save body into db.users as saved_user

        run concurrently:
            send welcome_email via mail to saved_user.email

        return saved_user

    # Route 2: Get User by ID
    to get user from GET "/api/users/{id: UUID}" -> returns User or ApiError:
        find record in db.users where id is id into found_user
            otherwise fail with ApiError.NotFound("User not found")

        return found_user

to start application -> returns Void or SystemError:
    read secret "DATABASE_PASSWORD" into db_pass
    read env "DATABASE_URL" into db_url
    read env "SMTP_URL" into smtp_url

    connect database at db_url with password db_pass into db
    connect mailer at smtp_url into mail

    start server on port 8080 with:
        mount UserService(db, mail)
```

---

## 3. Toolchain CLI Cheatsheet (`sjm`)

The unified Sajimora compiler toolchain provides everything needed for development, verification, and deployment:

### Contract & Semantic Verification
```bash
# Verify syntax, types, capabilities, and bidirectional wire contracts
sjm check examples/user_service.sjm

# Emit machine-readable JSON report for CI/Azure automation
sjm check examples/user_service.sjm --json
```

### Inline Intent Expansion
```bash
# Expand all inline '?>' intent prompts in-place into verified code
sjm expand examples/user_service.sjm
```

### Native Execution & Live HTTP Server
```bash
# Start the production HTTP/1.1 server on port 8080
sjm serve examples/user_service.sjm --port 8080

# Execute route natively in-memory with Cranelift JIT & RequestArena
sjm run examples/user_service.sjm --id 42
```

### Standalone Executable Binary Compilation
```bash
# Compile to a standalone native Windows binary (.exe)
sjm build examples/user_service.sjm -o target/user_service.exe

# Run the standalone binary
./target/user_service.exe
```

### Cross-Language Interop & C Headers
```bash
# Export ANSI C99 / C++ compatible C-ABI header (.h)
sjm export-c examples/user_service.sjm -o target/user_service.h

# Verify Two-Tier Native Library Isolation (InProcess vs SubprocessWorker)
sjm verify-native examples/user_service.sjm
```

### Multi-Service Graph Analysis
```bash
# Analyze dependencies, shared capabilities, and wire contracts across microservices
sjm graph examples/
```

### Language Server Protocol (LSP)
```bash
# Launch JSON-RPC stdio daemon for IDEs (VS Code, Antigravity, Neovim)
sjm lsp
```

---

## 4. Language Syntax & Grammar Reference

### 4.1 Choices (Enumerations)
```text
define choices for Role:
    Admin, Member, Guest
```
- Emits typed discriminant enums in Cranelift codegen.
- Maps to strongly typed C enums (`typedef enum sjm_role_t { ... }`).

### 4.2 Schemas & Evolution
Schemas define wire models with mandatory explicit versioning:
```text
define schema User version 2:
    id is UUID
    email is Email
    display_name is Text (previously "name" in version 1)
    role is Role, default Member
    status is AccountStatus, default Active
    created_at is Timestamp
```

#### Supported Primitive Types
| Sajimora Type | Description | C-ABI Type | Memory Representation |
|:---|:---|:---|:---|
| `UUID` | RFC 4122 128-bit Identifier | `sjm_uuid_t` | 16 raw bytes |
| `Timestamp` | Microsecond Epoch Timestamp | `int64_t` | 8 bytes signed int |
| `Email` | Validated RFC 5322 String | `sjm_string_t` | Pointer + length slice |
| `Text` | UTF-8 String | `sjm_string_t` | Pointer + length slice |
| `Int` | 64-bit Signed Integer | `int64_t` | 8 bytes |
| `Float` | 64-bit IEEE 754 Float | `double` | 8 bytes |
| `Boolean` | Boolean flag | `bool` | 1 byte |
| `Void` | Unit / Void type | `void` | 0 bytes |

### 4.3 Bidirectional Wire Evolution Rules
Sajimora enforces two mathematical invariants at compile time:
1. **Contravariant Inbound Upcast**:
   When reading requests from older clients ($v_1 \to v_2$), every new field lacking a default must be explicitly computed or assigned in an `upcast from version N` block.
2. **Covariant Outbound Downcast**:
   When writing responses to older clients ($v_2 \to v_1$), every deprecated or renamed field must be explicitly populated in a `downcast to version N` block.

**Missing either cast results in a fatal compile error (`Verdict::Fail`), stopping breaking wire mutations before merge.**

---

## 5. Three-Region Memory Model

```
┌────────────────────────────────────────────────────────────────────────┐
│                        THREE-REGION MEMORY MODEL                       │
├───────────────────────────────────┬────────────────────────────────────┤
│           Request Arena           │         Application Store          │
│       (Ephemeral bump slab)       │       (Long-lived persistence)     │
├───────────────────────────────────┼────────────────────────────────────┤
│ • Allocated per HTTP route        │ • Shared transactional state       │
│ • Sub-500ns allocation            │ • Requires explicit `detach()`     │
│ • 1-CPU-cycle reset (cursor=base) │ • Prevents pointer escape [E031]   │
└───────────────────────────────────┴────────────────────────────────────┘
```

### The `detach()` Promotion Rule (`[E031]`)
Values created during an HTTP request reside in the ephemeral `RequestArena`. If a handler attempts to store an arena value into the persistent `ApplicationStore` without deep-copying, the compiler emits:

```text
error: Memory region violation [E031]: ephemeral value 'new_user' from Request Arena cannot escape into Application Store without explicit 'detach()'
help: Wrap assignment with 'detach(new_user)' to perform a verified deep copy.
```

---

## 6. Two-Tier Native Capability Security

Sajimora enforces explicit capability declarations on services:
```text
define service UserService using database as db (read, write), mailer as mail (send):
```

### Isolation Tiers
- **Tier 1 (`InProcess`)**: Trusted C/Rust libraries executed directly in host memory for maximum performance (e.g., cryptographic hashing).
- **Tier 2 (`SubprocessWorker`)**: Untrusted C drivers executed in sandboxed worker processes with bounded IPC sockets (protecting the host against memory corruption and segfaults).

---

## 7. Embedded AI Intent Engine (`?>`)

Developers can write natural language intent blocks directly in `.sjm` files:

```text
define service UserService using database as db (read, write):
    ?> get user by id from "/api/users/{id}" or fail with 404
```

1. **In-Place Expansion**: Run `sjm expand user_service.sjm` to expand the prompt in **4.89ms** into fully grounded, contract-verified Sajimora syntax:
   ```text
   to get user from GET "/api/users/{id: UUID}" -> returns User or ApiError:
       find record in db.users where id is id into found_user
           otherwise fail with ApiError.NotFound("User not found")
       return found_user
   ```
2. **Fail-Closed CI Gate**: Leaving an unexpanded `?>` prompt triggers immediate build failure:
   ```text
   FATAL ERROR [E042]: Unexpanded intent block at user_service.sjm:14
   --> ?> get user by id from "/api/users/{id}" or fail with 404
   Hint: Run 'sjm expand' and commit the verified code. Unexpanded intents are rejected in production builds.
   ```

---

## 8. Multi-Service Microservice Mesh

To verify an entire repository of microservices:
```bash
sjm graph examples/
```

- Discovers inter-service schema dependencies (e.g. `OrderService ──► User ──► UserService`).
- Detects cross-service schema collisions.
- Maps shared infrastructure capabilities (`database`, `mailer`).
- Enforces ecosystem-wide contract safety before deployment.

---

## 9. Conclusion

Sajimora v0.5.0 delivers the ergonomics of modern high-level languages alongside the performance and deterministic safety of systems programming. By grounding developer intent in strict mathematical wire contracts, Sajimora provides unmatched velocity without compromising enterprise reliability.

