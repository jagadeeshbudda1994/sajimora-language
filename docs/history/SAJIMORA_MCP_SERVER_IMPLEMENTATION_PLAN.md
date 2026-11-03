# Sajimora MCP Server Implementation Plan

## 1. Executive Summary & Goal

Developers and AI pair-programming agents should never have to memorize or manually execute complex Node command-line strings (e.g., `node scripts/test-runtime/run-tsx.cjs ... --repo . --parent HEAD --working-tree`).

This plan outlines the architecture, tool specifications, and phased rollout for the **Sajimora MCP Server** (`sajimora-mcp-server`), a native **Model Context Protocol (MCP)** service communicating over standard input/output (`stdio`) via JSON-RPC 2.0.

Once deployed, any MCP-compliant AI assistant (**Google Antigravity, Cursor, Claude Desktop, VS Code Copilot, Windsurf**) can autonomously invoke Sajimora tools to detect API breaks, trace TypeScript consumers, and suggest exact repairs during active pair-programming sessions.

```mermaid
flowchart TD
    subgraph Client_Ecosystem [AI Assistants & IDEs]
        A1[Google Antigravity]
        A2[Cursor]
        A3[Claude Desktop]
        A4[VS Code / Copilot]
    end

    subgraph MCP_Boundary [JSON-RPC 2.0 stdio Transport]
        Client_Ecosystem <-->|stdio stdin/stdout| S1[Sajimora MCP Server Core]
    end

    subgraph Tools [Exposed MCP Tools]
        S1 --> T1[sajimora_analyze_impact\nFull repo working-tree / commit analysis]
        S1 --> T2[sajimora_trace_consumers\nInstant AST search for JSX/TS consumers]
        S1 --> T3[sajimora_check_endpoint\nIn-memory file/snippet comparison]
        S1 --> T4[sajimora_get_status\nRepo API drift & completeness summary]
    end

    subgraph Core_Engine [Sajimora V2 Advisory Engine]
        T1 & T2 & T3 & T4 --> E1[FourWayCompatibilityEngine]
        E1 --> E2[ConsumerImpactGraph]
        E1 --> E3[JavaWireModelEngine]
        E1 --> E4[TypeScriptContractParser]
    end
```

---

## 2. Server Architecture & Protocol Specification

### 2.1 Transport Mechanism
- **Protocol**: Model Context Protocol (MCP) version `2024-11-05` (JSON-RPC 2.0 over `stdio`).
- **Channel Isolation**:
  - `stdout`: Strictly valid newline-delimited JSON-RPC messages (`{ "jsonrpc": "2.0", ... }`).
  - `stderr`: Diagnostic logging and execution timings (ignored by MCP client parsers).
- **Zero-Dependency Core**: Uses Node.js standard streams (`readline`, `process.stdin`, `process.stdout`) to ensure the server starts instantly in any environment without additional runtime `npm install` steps.

### 2.2 Standard MCP Protocol Handshake
1. `initialize`: Returns server identity (`name: "sajimora-mcp-server"`, `version: "32.9.0"`) and capabilities (`{ tools: {} }`).
2. `notifications/initialized`: Acknowledged.
3. `tools/list`: Returns JSON schemas for the 4 core tools.
4. `tools/call`: Executes the requested tool and returns structured text/JSON blocks with repair hints and line anchors.

---

## 3. Tool Specifications

### Tool 1: `sajimora_analyze_impact`
Runs cross-language impact analysis on the Git repository (working-tree or commit diff).
- **Parameters**:
  ```json
  {
    "repoPath": { "type": "string", "description": "Absolute path to repository root (defaults to CWD)" },
    "workingTree": { "type": "boolean", "description": "Whether to analyze uncommitted working-tree changes (default: true)" },
    "parentCommit": { "type": "string", "description": "Parent commit SHA or ref to compare against (default: 'HEAD')" },
    "candidateCommit": { "type": "string", "description": "Candidate commit SHA (if not analyzing working-tree)" },
    "javaRoot": { "type": "string", "description": "Optional subdirectory prefix for Java backend files" },
    "tsRoot": { "type": "string", "description": "Optional subdirectory prefix for TypeScript frontend files" }
  }
  ```
- **Returns**: Formatted summary including `verdict` (`LIKELY_PRESERVED`, `LIKELY_VIOLATED`, `INCONCLUSIVE`), total changed endpoints, exact surviving consumer locations (file, line, code snippet), and model-derived counterexample payloads.

### Tool 2: `sajimora_trace_consumers`
Finds all frontend consumer sites (JSX bindings, destructuring, member access) reading a specific Java DTO field.
- **Parameters**:
  ```json
  {
    "repoPath": { "type": "string", "description": "Repository root (defaults to CWD)" },
    "targetTypeName": { "type": "string", "description": "DTO/Interface name (e.g. 'UserDto')" },
    "propertyName": { "type": "string", "description": "Property name (e.g. 'displayName')" },
    "tsRoot": { "type": "string", "description": "Optional frontend directory scope" }
  }
  ```
- **Returns**: List of exact consumer sites with file path, line, column, consumer kind (`JSX_EXPRESSION`, `DESTRUCTURING`, `PROPERTY_ACCESS`), and source snippet.

### Tool 3: `sajimora_check_endpoint`
Lightweight, instant check between a Java controller snippet/file and a TypeScript client snippet/file without touching Git.
- **Parameters**:
  ```json
  {
    "javaCode": { "type": "string", "description": "Java controller source code or file content" },
    "typeScriptCode": { "type": "string", "description": "TypeScript client / interface source code" },
    "javaClassName": { "type": "string", "description": "Optional class name of controller" }
  }
  ```
- **Returns**: Immediate structural compatibility verdict (`COMPATIBLE` / `INCOMPATIBLE`) and detected wire mismatches.

### Tool 4: `sajimora_get_status`
Returns high-level repository health and cross-language drift statistics.
- **Parameters**:
  ```json
  {
    "repoPath": { "type": "string", "description": "Repository root (defaults to CWD)" }
  }
  ```
- **Returns**: Endpoint discovery counts, completeness dimensions, and active blocker codes.

---

## 4. Phase-by-Phase Implementation Plan

```mermaid
flowchart LR
    P1[Phase 1\nMCP Core & Protocol] --> P2[Phase 2\nTool Handlers & Engine Wiring]
    P2 --> P3[Phase 3\nIDE Configs & Templates]
    P3 --> P4[Phase 4\nE2E Automated Tests]
    P4 --> P5[Phase 5\nDocumentation & Verification]
```

### Phase 1: MCP Protocol Server Core & Transport
- **Target File**: `packages/analysis/src/sajimora/mcp/SajimoraMcpServer.ts`
- Implement robust JSON-RPC 2.0 message parser over Node.js `process.stdin` (handling line buffering and Content-Length if headers are present).
- Implement standard handlers: `initialize`, `notifications/initialized`, `ping`, `tools/list`.
- Export clean start function: `startSajimoraMcpServer(options)`.

### Phase 2: Tool Handlers & Engine Integration
- **Target File**: `packages/analysis/src/sajimora/mcp/SajimoraMcpTools.ts`
- Wire `sajimora_analyze_impact` directly to `captureSnapshotPair` + `FourWayCompatibilityEngine`.
- Wire `sajimora_trace_consumers` to `ConsumerImpactGraph`.
- Wire `sajimora_check_endpoint` to in-memory `JavaWireModelEngine` + `TypeScriptContractParser`.
- Wire `sajimora_get_status` to scan repository endpoints and summarize drift.

### Phase 3: Standalone Executable & Client Configuration
- **Target File**: `scripts/mcp/sajimora-mcp.cjs` (or executable CLI script)
  - Provides a single self-contained command to start the server:
    ```bash
    node scripts/mcp/sajimora-mcp.cjs
    ```
- **IDE Configurations**:
  - **Antigravity**: Create/update `~/.gemini/config/mcp_config.json` or project `.agents/mcp_config.json`.
  - **Cursor**: Create `.cursor/mcp.json` template.
  - **Claude Desktop**: Provide `claude_desktop_config.json` snippet.
  - **VS Code**: Provide `.vscode/settings.json` configuration.

### Phase 4: E2E Automated Test Suite
- **Target File**: `packages/analysis/tests/sajimora/mcp/SajimoraMcpServer.test.ts`
- Spawn the MCP server as a subprocess via `child_process.spawn`.
- Send JSON-RPC `initialize` request $\rightarrow$ assert capabilities.
- Send `tools/list` request $\rightarrow$ assert 4 tools registered with valid schemas.
- Send `tools/call` for `sajimora_trace_consumers` $\rightarrow$ assert exact AST consumer lines returned.
- Send `tools/call` for `sajimora_analyze_impact` against a temporary Git repo $\rightarrow$ assert verdict is returned as tool output.

### Phase 5: Documentation & Quickstart Runbook
- **Target File**: `MCP_QUICKSTART.md`
- 30-second setup instructions for developers and agents.
- Example natural language prompts:
  - *"Did my Java changes break any frontend components?"*
  - *"Find all JSX components using UserDto.displayName"*

---

## 5. IDE Configuration Templates

### Antigravity (`~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`)
```json
{
  "mcpServers": {
    "sajimora": {
      "command": "node",
      "args": ["scripts/test-runtime/run-tsx.cjs", "packages/analysis/src/sajimora/mcp/runMcpServer.ts"],
      "env": {
        "NODE_ENV": "production"
      }
    }
  }
}
```

### Cursor (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "sajimora": {
      "command": "node",
      "args": ["scripts/test-runtime/run-tsx.cjs", "packages/analysis/src/sajimora/mcp/runMcpServer.ts"]
    }
  }
}
```

### Claude Desktop (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "sajimora": {
      "command": "node",
      "args": ["e:/sajimora-v32/scripts/test-runtime/run-tsx.cjs", "e:/sajimora-v32/packages/analysis/src/sajimora/mcp/runMcpServer.ts"]
    }
  }
}
```

---

## 6. Acceptance Criteria

1. **Zero Terminal Friction**: No developer ever needs to run CLI flags manually; all operations are accessible via MCP tool calls.
2. **Strict Protocol Compliance**: Fully adheres to MCP specification (JSON-RPC 2.0, standard error codes, clean stdio separation).
3. **Execution Safety**: Server runs in advisory mode (`ADVISORY_ONLY`); never registers evidence with certified F0 authority.
4. **Sub-second Response Times**: In-memory queries (`trace_consumers`, `check_endpoint`) respond in $< 300\text{ ms}$; full working-tree analyses complete in $< 3\text{ s}$.
5. **100% Test Coverage**: Full integration suite passing via `SajimoraMcpServer.test.ts`.
