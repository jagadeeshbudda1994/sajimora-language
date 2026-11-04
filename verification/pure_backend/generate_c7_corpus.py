#!/usr/bin/env python3
"""Generate 100 straight-line integer programs for the Component 7 integration.

Supported subset: integer arithmetic, variables, assignments, functions, calls,
and returns. Expected values are computed independently in Python.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path


def program_one(rng, idx):
    c1, c2, c3, c5, d1 = (
        rng.randint(1, 9),
        rng.randint(1, 9),
        rng.randint(1, 9),
        rng.randint(1, 9),
        rng.randint(1, 6),
    )
    text = (
        "to start application -> returns Int:\n"
        f"    let a be ({c1} + {c2})\n"
        f"    let b be (a * {c3})\n"
        f"    let mutable c be (a + b)\n"
        f"    set c to (c + (b / {d1}))\n"
        f"    return (c + {c5})\n"
    )
    a = c1 + c2
    b = a * c3
    c = a + b
    c = c + (b // d1)
    return text, c + c5


def program_two(rng, idx):
    c1, c2, c5, c6 = (rng.randint(1, 9) for _ in range(4))
    x, y = rng.randint(1, 9), rng.randint(1, 9)
    text = (
        f"to helper_{idx} with x as Int, y as Int -> returns Int:\n"
        f"    let z be (x + y)\n"
        f"    let w be (z * {c1})\n"
        f"    return (w / {c2})\n"
        "\n"
        "to start application -> returns Int:\n"
        f"    let a be helper_{idx}({x}, {y})\n"
        f"    let b be (a / {c5})\n"
        f"    let mutable c be (b + {c6})\n"
        "    set c to (c + a)\n"
        "    return c\n"
    )
    z = x + y
    w = z * c1
    a = w // c2
    b = a // c5
    c = b + c6
    c = c + a
    return text, c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="target/c7-corpus")
    ap.add_argument("--seed", type=int, default=20261105)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for p in out.glob("*.sjm"):
        p.unlink()
    entries = []
    for i in range(50):
        text, expected = program_one(rng, i)
        name = f"one_{i:03d}.sjm"
        (out / name).write_text(text)
        entries.append({"file": name, "expected": expected, "sha256": hashlib.sha256(text.encode()).hexdigest()})
    for i in range(50):
        text, expected = program_two(rng, i)
        name = f"two_{i:03d}.sjm"
        (out / name).write_text(text)
        entries.append({"file": name, "expected": expected, "sha256": hashlib.sha256(text.encode()).hexdigest()})
    (out.parent / (out.name + "-manifest.json")).write_text(
        json.dumps({"seed": args.seed, "count": len(entries), "files": entries}, indent=2)
    )
    print(f"generated {len(entries)} programs in {out}")


if __name__ == "__main__":
    main()
