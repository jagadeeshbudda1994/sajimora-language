# AI Engine (Offline Prototype & Evaluation Workbench)

> [!NOTE]
> This directory contains the exploratory Python-based prototype, evaluation scripts, and prompt workbench.
>
> **Production AI Grounding** is implemented in pure Rust within the compiler workspace:
> - [`crates/compiler/sajimora-ai`](../crates/compiler/sajimora-ai) (Slot tagging, syntax expansion, compiler intent gating)
> - [`crates/platform/sajimora-mcp`](../crates/platform/sajimora-mcp) (Language MCP server)
> - `sjm expand` / `sjm check` CLI commands

## Structure
- `adapters/`: Legacy provider adapters for LLM APIs (OpenAI, Gemini, Anthropic).
- `evaluation/`: Benchmark evaluation harnesses and test datasets.
- `orchestration/`: Multi-agent experiment workflows.
- `planner/`: Early AST planning prototype.
- `registry/`: Early metadata discovery and capability inventories.
- `retrieval/`: SQLite-based vector index experiment.

## Decoupling Policy
This directory is strictly offline. No crate in the `crates/` workspace depends on Python, virtual environments, or runtime interpreters.

