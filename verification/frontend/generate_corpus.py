#!/usr/bin/env python3
"""Deterministic, independent source generator for the frontend differential suite.

The corpus is generated from a fixed seed; nothing here embeds token arrays or
expected compiler output. Files are written outside the repository (target/) so
they cannot be mistaken for compiler fixtures.

Classes:
  valid   - parses and typechecks under Revision 3 (integer core subset)
  syntax  - structurally malformed, no lexical errors
  lex     - contains invalid characters / unterminated strings
  token   - lexically interesting but not necessarily type-correct
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

INT_NAMES = ["n", "i", "acc", "x", "y", "k", "m"]


def expr(rng: random.Random, depth: int, names: list[str]) -> str:
    if depth <= 0 or rng.random() < 0.35:
        if names and rng.random() < 0.55:
            return rng.choice(names)
        return str(rng.randint(0, 9))
    op = rng.choice(["+", "-", "*", "/"])
    left = expr(rng, depth - 1, names)
    right = expr(rng, depth - 1, names)
    if op == "/" and right == "0":
        right = "1"
    if op in ("-", "*") and rng.random() < 0.15:
        return f"({left})"
    return f"{left} {op} {right}"


def cond(rng: random.Random, names: list[str]) -> str:
    op = rng.choice(["==", "!=", "<", "<=", ">", ">="])
    return f"{rng.choice(names)} {op} {rng.randint(0, 9)}"


def valid_program(rng: random.Random, idx: int) -> str:
    fn = f"compute_{idx}"
    a = expr(rng, 2, ["n", "acc"])
    b = expr(rng, 2, ["n", "i", "acc"])
    c = expr(rng, 2, ["acc", "i"])
    c1 = cond(rng, ["i", "n"])
    c2 = cond(rng, ["acc", "i"])
    style = rng.choice(["range", "nested", "recursive"])
    if style == "recursive":
        return (
            f"to {fn} with n as Int -> returns Int:\n"
            f"    if n <= 0:\n"
            f"        return {a}\n"
            f"    let sub be {fn}(n - 1)\n"
            f"    return sub + {b}\n\n"
            f"to start application -> returns Int:\n"
            f"    let r be {fn}({rng.randint(0, 6)})\n"
            f"    return r\n"
        )
    body = (
        f"to {fn} with n as Int -> returns Int:\n"
        f"    let mutable acc be {a}\n"
        f"    for i from 0 to n:\n"
        f"        if {c1}:\n"
        f"            set acc to {b}\n"
        f"        otherwise:\n"
        f"            if {c2}:\n"
        f"                set acc to {c}\n"
        f"    return acc\n\n"
        f"to start application -> returns Int:\n"
        f"    let r be {fn}({rng.randint(1, 8)})\n"
        f"    return r\n"
    )
    if style == "nested":
        extra = (
            f"to helper_{idx} with x as Int -> returns Int:\n"
            f"    let mutable y be x + {rng.randint(0, 5)}\n"
            f"    if y > {rng.randint(0, 5)}:\n"
            f"        set y to y - 1\n"
            f"    return y\n\n"
        )
        body = body.replace(f"    let r be {fn}", f"    let h be helper_{idx}(2)\n    let r be {fn}")
        return extra + body
    return body


def record_program(rng: random.Random, idx: int) -> str:
    f1 = rng.randint(0, 9)
    f2 = rng.randint(0, 9)
    return (
        f"define record Pair{idx}:\n"
        f"    first as Int\n"
        f"    second as Int\n\n"
        f"to sum with p as Pair{idx} -> returns Int:\n"
        f"    let a be p.first\n"
        f"    let b be p.second\n"
        f"    return a + b\n\n"
        f"to start application -> returns Int:\n"
        f"    let p be Pair{idx} {{ first: {f1}, second: {f2} }}\n"
        f"    return sum(p)\n"
    )


def malformed_syntax(rng: random.Random, idx: int) -> str:
    base = valid_program(rng, idx + 500)
    kind = idx % 5
    lines = base.split("\n")
    if kind == 0:
        # remove a block colon
        for i, line in enumerate(lines):
            if line.rstrip().endswith(":") and line.startswith("    if") is False:
                lines[i] = line.replace(":", "", 1)
                break
    elif kind == 1:
        # stray token at top level
        lines.insert(0, "nonsense here")
    elif kind == 2:
        # missing operand
        for i, line in enumerate(lines):
            if " be " in line:
                lines[i] = line + " +"
                break
    elif kind == 3:
        # unmatched parenthesis
        for i, line in enumerate(lines):
            if "return " in line and "(" not in line and ")" not in line:
                lines[i] = line.replace("return ", "return (", 1)
                break
    else:
        # declaration without a body
        lines = lines[:2]
    return "\n".join(lines) + ("\n" if base.endswith("\n") else "")


def lex_error(rng: random.Random, idx: int) -> str:
    kind = idx % 3
    if kind == 0:
        return "to f:\n    let a be \"never closed\n    return 0\n"
    if kind == 1:
        return "to f:\n    let a be @@@\n    return 0\n"
    return f"to f:\n    let a be 1 = {rng.randint(0, 9)}\n    return 0\n"


def token_program(rng: random.Random, idx: int) -> str:
    parts = []
    if idx % 2 == 0:
        parts.append("# header comment")
    parts.append(f"to token_{idx} with x as Int -> returns Int:")
    if idx % 3 == 0:
        parts.append("\tlet a be 1.25")
        parts.append("    let b be \"str\\\"esc\"")
    else:
        parts.append("    # inner comment")
        parts.append("    let a be x <= 3 or x >= 7")
    parts.append(f"    let c be {rng.randint(0, 99)}")
    parts.append("    return a")
    text = "\n".join(parts) + "\n"
    if idx % 4 == 0:
        text = text.replace("\n", "\r\n")
    if idx % 5 == 0:
        text = text.rstrip("\r\n")
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="target/frontend-corpus")
    ap.add_argument("--seed", type=int, default=20261104)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for p in out.glob("*.sjm"):
        p.unlink()

    files: list[dict] = []

    def emit(name: str, cls: str, text: str) -> None:
        data = text.encode("utf-8")
        (out / name).write_bytes(data)
        files.append(
            {
                "file": name,
                "class": cls,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )

    for i in range(40):
        emit(f"valid_{i:03d}.sjm", "valid", valid_program(rng, i))
    for i in range(20):
        emit(f"record_{i:03d}.sjm", "valid", record_program(rng, i))
    for i in range(20):
        emit(f"syntax_{i:03d}.sjm", "syntax", malformed_syntax(rng, i))
    for i in range(10):
        emit(f"lex_{i:03d}.sjm", "lex", lex_error(rng, i))
    for i in range(10):
        emit(f"token_{i:03d}.sjm", "token", token_program(rng, i))

    manifest = {"seed": args.seed, "count": len(files), "files": files}
    (out.parent / (out.name + "-manifest.json")).write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"generated {len(files)} files in {out}")


if __name__ == "__main__":
    main()
