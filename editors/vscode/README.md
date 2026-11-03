# Sajimora Language Support for VS Code & Antigravity

Declarative, zero-dependency editor extension for **Sajimora (`.sjm`)**, the statically-typed, contract-first systems language.

---

## Zero Dependencies

This extension is **100% declarative**:
- **Zero Node.js runtime required**
- **Zero npm packages or JVM dependencies**
- **Zero build steps** — installs directly into `~/.vscode/extensions/` or any compatible editor.

---

## Features

- **Lossless Syntax Highlighting**: TextMate grammar for schemas, enum choices, HTTP routes, native library manifests, and inline `?>` intent blocks.
- **Indentation & Bracket Matching**: Python-like block indentation rules matching `.sjm` syntactical blocks.
- **Comment Toggling**: `#` line comments toggle with standard editor keybindings (`Ctrl+/` or `Cmd+/`).

---

## Language Server (LSP) Integration

Diagnostics, hover information, and in-place intent expansion are powered directly by the native, pure-Rust Sajimora CLI:

```bash
# Start language server over stdio
sjm lsp
```
