#!/usr/bin/env python3
"""Generate a 230-program differential corpus for the Component 7 backend.

Every valid program uses only the currently supported core: Int constants,
variables, assignment, functions, calls, recursion, conditionals, for-range
loops, break/continue and returns. Expressions are fully parenthesized so the
Stage 0 host compiler's chained-subtraction associativity defect cannot
affect the reference. Expected values are computed here, independently of
both compilers.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path


def trunc_div(a: int, b: int) -> int:
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def emit(path: Path, name: str, category: str, source: str, expected: int | None,
         malformed: bool = False, entries: list | None = None) -> None:
    path.write_text(source, encoding="utf-8")
    entries.append({
        "file": name,
        "category": category,
        "malformed": malformed,
        "expected": expected,
        "sha256": hashlib.sha256(source.encode()).hexdigest(),
    })


def gen_arith(rng, entries, out, idx):
    a, b, c, d, e = (rng.randint(1, 20) for _ in range(5))
    src = f"""to start application -> returns Int:
    let a be {a}
    let b be {b}
    let c be ((a + b) * {c})
    let d be (c - {d})
    return (d + {e})
"""
    emit(out / f"arith_{idx:03d}.sjm", f"arith_{idx:03d}.sjm", "arithmetic", src,
         ((a + b) * c - d) + e, entries=entries)


def gen_if(rng, entries, out, idx):
    x = rng.randint(0, 30)
    t = rng.randint(0, 30)
    p = rng.randint(1, 99)
    q = rng.randint(100, 199)
    r = rng.randint(200, 299)
    op = rng.choice([">", "<", "==", "!=", ">=", "<="])
    nested = idx % 2 == 0
    if nested:
        u = rng.randint(0, 30)
        src = f"""to start application -> returns Int:
    let x be {x}
    if (x {op} {t}):
        if ((x + 1) > {u}):
            return {p}
        otherwise:
            return {q}
    otherwise:
        return {r}
"""
        cmp1 = eval(f"{x} {op} {t}")
        expected = (p if (x + 1) > u else q) if cmp1 else r
    else:
        src = f"""to start application -> returns Int:
    let x be {x}
    if (x {op} {t}):
        return {p}
    otherwise:
        return {q}
"""
        expected = p if eval(f"{x} {op} {t}") else q
    emit(out / f"if_{idx:03d}.sjm", f"if_{idx:03d}.sjm", "conditional", src,
         expected, entries=entries)


def gen_loop(rng, entries, out, idx):
    a = rng.randint(0, 5)
    n = rng.randint(0, 12)
    b = a + n
    m = rng.randint(1, 7)
    k = rng.randint(0, 9)
    s0 = rng.randint(0, 20)
    src = f"""to start application -> returns Int:
    let mutable s be {s0}
    for i from {a} to {b}:
        set s to (s + ((i * {m}) + {k}))
    return s
"""
    expected = s0 + sum(i * m + k for i in range(a, b))
    emit(out / f"loop_{idx:03d}.sjm", f"loop_{idx:03d}.sjm", "loop", src,
         expected, entries=entries)


def gen_nested_loop(rng, entries, out, idx):
    a1, n1 = rng.randint(0, 3), rng.randint(0, 5)
    b1 = a1 + n1
    a2, n2 = rng.randint(0, 3), rng.randint(0, 5)
    b2 = a2 + n2
    k = rng.randint(0, 9)
    src = f"""to start application -> returns Int:
    let mutable s be 0
    for i from {a1} to {b1}:
        for j from {a2} to {b2}:
            set s to (s + ((i * j) + {k}))
    return s
"""
    expected = sum((i * j + k) for i in range(a1, b1) for j in range(a2, b2))
    emit(out / f"nested_{idx:03d}.sjm", f"nested_{idx:03d}.sjm", "nested_loop", src,
         expected, entries=entries)


def gen_break_continue(rng, entries, out, idx):
    n = rng.randint(5, 15)
    skip = rng.randint(1, n - 2)
    stop = rng.randint(skip + 1, n)
    src = f"""to start application -> returns Int:
    let mutable s be 0
    for i from 0 to {n}:
        if (i == {skip}):
            continue
        if (i == {stop}):
            break
        set s to (s + i)
    return s
"""
    expected = 0
    for i in range(0, n):
        if i == skip:
            continue
        if i == stop:
            break
        expected += i
    emit(out / f"bc_{idx:03d}.sjm", f"bc_{idx:03d}.sjm", "break_continue", src,
         expected, entries=entries)


def gen_functions(rng, entries, out, idx):
    count = rng.randint(2, 5)
    consts = [(rng.randint(1, 9), rng.randint(0, 9)) for _ in range(count)]
    lines = []
    for i, (mul, add) in enumerate(consts):
        lines.append(f"to f{i} with x as Int -> returns Int:")
        if i == 0:
            lines.append(f"    return ((x * {mul}) + {add})")
        else:
            lines.append(f"    return f{i-1}((x + {mul})) - {add}")
        lines.append("")
    start = rng.randint(0, 9)
    lines.append("to start application -> returns Int:")
    lines.append(f"    return f{count-1}({start})")
    src = "\n".join(lines) + "\n"
    funcs = []
    for mul, add in consts:
        if not funcs:
            funcs.append(lambda x, m=mul, a=add: x * m + a)
        else:
            prev = funcs[-1]
            funcs.append(lambda x, m=mul, a=add, p=prev: p(x + m) - a)
    emit(out / f"funcs_{idx:03d}.sjm", f"funcs_{idx:03d}.sjm", "functions", src,
         funcs[-1](start), entries=entries)


def gen_recursion(rng, entries, out, idx):
    kind = idx % 5
    if kind == 0:
        n = rng.randint(0, 12)
        src = f"""to fib with n as Int -> returns Int:
    if (n < 2):
        return n
    otherwise:
        let a be fib((n - 1))
        let b be fib((n - 2))
        return (a + b)

to start application -> returns Int:
    return fib({n})
"""
        a, b = 0, 1
        for _ in range(n):
            a, b = b, a + b
        expected = a
    elif kind == 1:
        n = rng.randint(0, 9)
        src = f"""to fact with n as Int -> returns Int:
    if (n < 2):
        return 1
    otherwise:
        return (n * fact((n - 1)))

to start application -> returns Int:
    return fact({n})
"""
        expected = 1
        for i in range(2, n + 1):
            expected *= i
    elif kind == 2:
        n = rng.randint(1, 30)
        src = f"""to total with n as Int -> returns Int:
    if (n == 0):
        return 0
    otherwise:
        return (n + total((n - 1)))

to start application -> returns Int:
    return total({n})
"""
        expected = n * (n + 1) // 2
    elif kind == 3:
        a = rng.randint(1, 200)
        b = rng.randint(1, 200)
        src = f"""to gcd with a as Int, b as Int -> returns Int:
    if (b == 0):
        return a
    otherwise:
        return gcd(b, (a - ((a / b) * b)))

to start application -> returns Int:
    return gcd({a}, {b})
"""
        x, y = a, b
        while y:
            x, y = y, x % y
        expected = x
    else:
        base = rng.randint(1, 5)
        exp = rng.randint(0, 6)
        src = f"""to power with a as Int, b as Int -> returns Int:
    if (b == 0):
        return 1
    otherwise:
        return (a * power(a, (b - 1)))

to start application -> returns Int:
    return power({base}, {exp})
"""
        expected = base ** exp
    emit(out / f"rec_{idx:03d}.sjm", f"rec_{idx:03d}.sjm", "recursion", src,
         expected, entries=entries)


def gen_pressure(rng, entries, out, idx):
    count = rng.randint(10, 18)
    values = [rng.randint(1, 50) for _ in range(count)]
    lines = ["to start application -> returns Int:"]
    for i, v in enumerate(values):
        lines.append(f"    let v{i} be {v}")
    def tree(indices):
        if len(indices) == 1:
            return f"v{indices[0]}"
        mid = len(indices) // 2
        return f"({tree(indices[:mid])} + {tree(indices[mid:])})"
    lines.append(f"    return {tree(list(range(count)))}")
    src = "\n".join(lines) + "\n"
    emit(out / f"press_{idx:03d}.sjm", f"press_{idx:03d}.sjm", "pressure", src,
         sum(values), entries=entries)


def gen_pressure_call(rng, entries, out, idx):
    count = rng.randint(8, 14)
    values = [rng.randint(1, 30) for _ in range(count)]
    k = rng.randint(1, 9)
    lines = [f"to helper with x as Int -> returns Int:", f"    return (x + {k})", "",
             "to start application -> returns Int:"]
    for i, v in enumerate(values):
        lines.append(f"    let v{i} be {v}")
    lines.append(f"    let h be helper(v0)")
    def tree(indices):
        if len(indices) == 1:
            return f"v{indices[0]}"
        mid = len(indices) // 2
        return f"({tree(indices[:mid])} + {tree(indices[mid:])})"
    lines.append(f"    return ({tree(list(range(count)))} + h)")
    src = "\n".join(lines) + "\n"
    emit(out / f"pressc_{idx:03d}.sjm", f"pressc_{idx:03d}.sjm", "pressure_call",
         src, sum(values) + values[0] + k, entries=entries)


def gen_edge(rng, entries, out, idx):
    kind = idx % 6
    if kind == 0:
        a, b, c, d = rng.randint(1, 50), rng.randint(1, 9), rng.randint(1, 50), rng.randint(1, 9)
        src = f"""to start application -> returns Int:
    return (({a} / {b}) + ({c} / {d}))
"""
        expected = trunc_div(a, b) + trunc_div(c, d)
    elif kind == 1:
        a, b, c = rng.randint(0, 30), rng.randint(0, 30), rng.randint(0, 30)
        src = f"""to start application -> returns Int:
    let x be {a}
    let y be {b}
    let z be {c}
    return (((x - y) * z) + (y - z))
"""
        expected = ((a - b) * c) + (b - c)
    elif kind == 2:
        a = rng.randint(1000, 999999)
        b = rng.randint(2, 9)
        src = f"""to start application -> returns Int:
    let big be {a}
    return ((big * {b}) + (big / {b}))
"""
        expected = a * b + trunc_div(a, b)
    elif kind == 3:
        src = f"""to start application -> returns Int:
    let mutable s be 5
    for i from 3 to 3:
        set s to (s + 100)
    return s
"""
        expected = 5
    elif kind == 4:
        n = rng.randint(2, 8)
        src = f"""to start application -> returns Int:
    let mutable x be 1
    for i from 0 to {n}:
        set x to (x * 2)
    return x
"""
        expected = 2 ** n
    else:
        x = rng.randint(0, 20)
        t = rng.randint(0, 20)
        src = f"""to start application -> returns Int:
    let mutable s be 0
    for i from 0 to 5:
        if ((i + {x}) > {t}):
            set s to (s + i)
        otherwise:
            set s to (s + 1)
    return s
"""
        expected = sum(i if (i + x) > t else 1 for i in range(5))
    emit(out / f"edge_{idx:03d}.sjm", f"edge_{idx:03d}.sjm", "edge", src,
         expected, entries=entries)


MALFORMED = [
    ("bad_missing_colon.sjm", "to start application -> returns Int:\n    if (1 > 0)\n        return 1\n    return 0\n"),
    ("bad_missing_expr.sjm", "to start application -> returns Int:\n    let a be\n    return a\n"),
    ("bad_unclosed_paren.sjm", "to start application -> returns Int:\n    let a be (1 + 2\n    return a\n"),
    ("bad_operator.sjm", "to start application -> returns Int:\n    return (1 + )\n"),
    ("bad_function.sjm", "to start application -> returns Int:\n    return unknown(1)\n"),
    ("bad_return_type.sjm", "to start application -> returns Int:\n    return \"text\"\n"),
    ("bad_undefined.sjm", "to start application -> returns Int:\n    return missing\n"),
    ("bad_arg_count.sjm", "to f with a as Int -> returns Int:\n    return a\n\nto start application -> returns Int:\n    return f(1, 2)\n"),
    ("bad_immutable.sjm", "to start application -> returns Int:\n    let a be 1\n    set a to 2\n    return a\n"),
    ("bad_break.sjm", "to start application -> returns Int:\n    break\n    return 0\n"),
    ("bad_continue.sjm", "to start application -> returns Int:\n    continue\n    return 0\n"),
    ("bad_dup_fun.sjm", "to f -> returns Int:\n    return 1\n\nto f -> returns Int:\n    return 2\n\nto start application -> returns Int:\n    return f()\n"),
    ("bad_else.sjm", "to start application -> returns Int:\n    if (1 > 0):\n        return 1\n    else:\n        return 0\n"),
    ("bad_while.sjm", "to start application -> returns Int:\n    while (1 > 0):\n        return 1\n    return 0\n"),
    ("bad_nested.sjm", "to start application -> returns Int:\n    for i from 0 to 3:\n        for j from 0 to 3:\n    return 0\n"),
    ("bad_text_var.sjm", "to start application -> returns Int:\n    let s be \"x\"\n    return (s + 1)\n"),
    ("bad_record.sjm", "define record P:\n    x as Int\n\nto start application -> returns Int:\n    let p be P { x: 1 }\n    return p.y\n"),
    ("bad_list_op.sjm", "to start application -> returns Int:\n    let xs be List of Int [1, 2]\n    return (xs + 1)\n"),
    ("bad_float.sjm", "to start application -> returns Int:\n    let x be 1.5\n    return x\n"),
    ("bad_arity_fn.sjm", "to f with a as Int, b as Int -> returns Int:\n    return (a + b)\n\nto start application -> returns Int:\n    return f(1)\n"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="target/backend-corpus")
    ap.add_argument("--seed", type=int, default=20261106)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for p in out.glob("*.sjm"):
        p.unlink()
    entries: list = []
    for i in range(30):
        gen_arith(rng, entries, out, i)
    for i in range(30):
        gen_if(rng, entries, out, i)
    for i in range(20):
        gen_loop(rng, entries, out, i)
    for i in range(10):
        gen_nested_loop(rng, entries, out, i)
    for i in range(10):
        gen_break_continue(rng, entries, out, i)
    for i in range(30):
        gen_functions(rng, entries, out, i)
    for i in range(25):
        gen_recursion(rng, entries, out, i)
    for i in range(20):
        gen_pressure(rng, entries, out, i)
    for i in range(10):
        gen_pressure_call(rng, entries, out, i)
    for i in range(20):
        gen_edge(rng, entries, out, i)
    for name, src in MALFORMED:
        emit(out / name, name, "malformed", src, None, malformed=True, entries=entries)
    (out.parent / (out.name + "-manifest.json")).write_text(
        json.dumps({"seed": args.seed, "count": len(entries), "files": entries}, indent=2),
        encoding="utf-8",
    )
    valid = sum(1 for e in entries if not e["malformed"])
    print(f"generated {len(entries)} programs ({valid} valid, {len(MALFORMED)} malformed) in {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
