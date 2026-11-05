#!/usr/bin/env python3
"""Generate the independent QA fixture corpus for the aggregate foundation.

The generator only emits Sajimora source.  It never consults any compiler and
the expected results live exclusively in oracle.py.  Regenerate with:

    python verification/aggregate/qa/tools/make_fixtures.py
"""
from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "fixtures"

APPEND_INT = """to append_int with out as List of Int, n as Int -> returns List of Int:
    if n == 0:
        return host_buf_push(out, 48)
    let mutable b be out
    let mutable x be n
    if x < 0:
        set b to host_buf_push(b, 45)
        set x to 0 - x
    let tmp be host_buf_new()
    let mutable t be tmp
    for k from 0 to 30:
        if x > 0:
            let d be x - (x / 10) * 10
            set t to host_buf_push(t, d + 48)
            set x to x / 10
    let ln be host_buf_len(t)
    let last be ln - 1
    for k from 0 to ln:
        set b to host_buf_push(b, host_buf_get(t, last - k))
    return b

"""


def path_fn(filename: str, fn: str = "path_out") -> str:
    data = list(filename.encode("ascii")) + [0]
    body = ", ".join(str(b) for b in data)
    return "to %s -> returns List of Int:\n    return List of Int [%s]\n\n" % (fn, body)


def push_int(name: str, value: str) -> str:
    return "    set out to append_int(out, %s)\n    set out to host_buf_push(out, 10)\n" % value


def wide25_record() -> str:
    lines = ["define record Wide25:"]
    lines += ["    f%d as Int" % k for k in range(25)]
    return "\n".join(lines) + "\n\n"


def wide25_literal(value: str = "i") -> str:
    return "Wide25 { " + ", ".join("f%d: %s" % (k, value) for k in range(25)) + " }"


CASES: list[tuple[str, str, str]] = []


def add(case_id: str, description: str, body: str) -> None:
    CASES.append((case_id, description, body.strip("\n") + "\n"))


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------
add("rec_empty", "empty record construction (Stage-1-only grammar)", """
define record Empty:

""" + path_fn("qa_rec_empty.bin") + """
to start application with permission to write files -> returns Int:
    let e be Empty {}
    let f be Empty {}
    let out be List of Int [69, 77, 80, 84, 89, 10]
    let w be host_write_file(path_out(), out)
    return w
""")

add("rec_one_field", "single-field record read and write", """
define record One:
    a as Int

""" + path_fn("qa_rec_one_field.bin") + """
to start application with permission to write files -> returns Int:
    let r be One { a: 42 }
    let mutable out be host_buf_new()
    set out to host_buf_push(out, r.a)
    let w be host_write_file(path_out(), out)
    return r.a + w
""")

wide_fields = ", ".join("f%d: %d" % (k, 3 * k + 1) for k in range(25))
wide_pushes = "\n".join("    set out to host_buf_push(out, r.f%d)" % k for k in range(25))
add("rec_25_fields", "25-field record, every field read", wide25_record() + path_fn("qa_rec_25_fields.bin") + """
to start application with permission to write files -> returns Int:
    let r be Wide25 { """ + wide_fields + """ }
    let mutable out be host_buf_new()
""" + wide_pushes + """
    let w be host_write_file(path_out(), out)
    return 925 + w
""")

add("rec_nested3", "three-level nested records, stepwise one-level chains", """
define record Leaf:
    v as Int

define record Mid:
    leaf as Leaf
    n as Int

define record Top:
    mid as Mid
    tag as Int

""" + path_fn("qa_rec_nested3.bin") + """
to start application with permission to write files -> returns Int:
    let l be Leaf { v: 7 }
    let m be Mid { leaf: l, n: 3 }
    let t be Top { mid: m, tag: 5 }
    let mm be t.mid
    let ll be mm.leaf
    let vv be ll.v
    let mutable out be host_buf_new()
    set out to host_buf_push(out, vv)
    set out to host_buf_push(out, mm.n)
    set out to host_buf_push(out, t.tag)
    let w be host_write_file(path_out(), out)
    return vv * 100 + mm.n * 10 + t.tag + w
""")

add("rec_nested3_chain", "three-level nested record single member chain", """
define record Leaf:
    v as Int

define record Mid:
    leaf as Leaf
    n as Int

define record Top:
    mid as Mid
    tag as Int

""" + path_fn("qa_rec_nested3_chain.bin") + """
to start application with permission to write files -> returns Int:
    let l be Leaf { v: 7 }
    let m be Mid { leaf: l, n: 3 }
    let t be Top { mid: m, tag: 5 }
    let vv be t.mid.leaf.v
    let out be List of Int [67, 72, 65, 73, 78, 10]
    let w be host_write_file(path_out(), out)
    return vv + w
""")

add("rec_construction", "record construction with out-of-order Boolean and Int fields", """
define record Mixed:
    a as Int
    b as Int
    flag as Boolean

""" + path_fn("qa_rec_construction.bin") + """
to start application with permission to write files -> returns Int:
    let m be Mixed { flag: true, b: 4, a: 3 }
    let mutable out be host_buf_new()
    set out to host_buf_push(out, m.a)
    set out to host_buf_push(out, m.b)
    if m.flag:
        set out to host_buf_push(out, 1)
    otherwise:
        set out to host_buf_push(out, 0)
    let w be host_write_file(path_out(), out)
    return m.a * 10 + m.b + w
""")

reads_defs = "define record Octet:\n" + "".join("    g%d as Int\n" % k for k in range(8)) + "\n"
reads_literal = "Octet { " + ", ".join("g%d: %d" % (k, 10 * (k + 1)) for k in range(8)) + " }"
reads_pushes = "\n".join("    set out to host_buf_push(out, r.g%d)" % k for k in range(8))
add("rec_field_reads", "read all fields of an eight-field record", reads_defs + path_fn("qa_rec_field_reads.bin") + """
to start application with permission to write files -> returns Int:
    let r be """ + reads_literal + """
    let mutable out be host_buf_new()
""" + reads_pushes + """
    let w be host_write_file(path_out(), out)
    return 360 + w
""")

add("rec_args_returns", "record parameter and record return", """
define record Pair:
    a as Int
    b as Int

""" + path_fn("qa_rec_args_returns.bin") + """
to mk with x as Int, y as Int -> returns Pair:
    let a be x * 2
    let b be y * 3
    let p be Pair { a: a, b: b }
    return p

to sump with p as Pair -> returns Int:
    return p.a + p.b

to start application with permission to write files -> returns Int:
    let p be mk(4, 5)
    let s be sump(p)
    let mutable out be host_buf_new()
    set out to host_buf_push(out, p.a)
    set out to host_buf_push(out, p.b)
    let w be host_write_file(path_out(), out)
    return s + w
""")

add("rec_whole_assign", "whole-record assignment is a handle copy", """
define record Pair:
    a as Int
    b as Int

""" + path_fn("qa_rec_whole_assign.bin") + """
to start application with permission to write files -> returns Int:
    let mutable p be Pair { a: 1, b: 2 }
    let q be p
    set p to Pair { a: 10, b: 20 }
    let s be q.a + q.b
    let mutable out be host_buf_new()
    set out to host_buf_push(out, q.a)
    set out to host_buf_push(out, q.b)
    let w be host_write_file(path_out(), out)
    return s + w
""")

# Malformed / unsupported record programs: no output is expected.
add("rec_unknown_field", "record literal with an undeclared field", """
define record P:
    a as Int

to start application -> returns Int:
    let p be P { a: 1, z: 2 }
    return p.a
""")

add("rec_missing_field", "record literal missing an initializer", """
define record P:
    a as Int
    b as Int

to start application -> returns Int:
    let p be P { a: 1 }
    return p.a
""")

add("rec_duplicate_field", "record literal with a duplicate field", """
define record P:
    a as Int

to start application -> returns Int:
    let p be P { a: 1, a: 2 }
    return p.a
""")

add("rec_wrong_type", "Int record field initialized with Boolean", """
define record P:
    a as Int

to start application -> returns Int:
    let p be P { a: true }
    return p.a
""")

add("rec_field_assign", "field assignment is not in the supported model", """
define record P:
    a as Int

to start application -> returns Int:
    let mutable p be P { a: 1 }
    set p.a to 5
    return p.a
""")

add("rec_unknown_type", "record literal of an undeclared record type", """
to start application -> returns Int:
    let p be Missing { a: 1 }
    return p.a
""")

# ---------------------------------------------------------------------------
# Lists
# ---------------------------------------------------------------------------
add("list_len0", "empty list literal", path_fn("qa_list_len0.bin") + """
to start application with permission to write files -> returns Int:
    let xs be List of Int []
    let n be host_buf_len(xs)
    let mutable out be host_buf_new()
    set out to host_buf_push(out, n)
    let w be host_write_file(path_out(), out)
    return n + w
""")

add("list_len1", "one-element list literal", path_fn("qa_list_len1.bin") + """
to start application with permission to write files -> returns Int:
    let xs be List of Int [7]
    let n be host_buf_len(xs)
    let mutable out be host_buf_new()
    set out to host_buf_push(out, n)
    set out to host_buf_push(out, xs[0])
    let w be host_write_file(path_out(), out)
    return xs[0] + w
""")

literal64 = "List of Int [" + ", ".join(str(k) for k in range(64)) + "]"
add("list_len64", "64-element list literal", APPEND_INT + path_fn("qa_list_len64.bin") + """
to start application with permission to write files -> returns Int:
    let xs be """ + literal64 + """
    let n be host_buf_len(xs)
    let mutable s be 0
    for i from 0 to n:
        set s to s + host_buf_get(xs, i)
    let mutable out be host_buf_new()
""" + push_int("out", "n") + push_int("out", "xs[0]") + push_int("out", "xs[63]") + push_int("out", "s") + """
    let w be host_write_file(path_out(), out)
    return s + w
""")

add("list_len1000", "1000-element dynamic list", APPEND_INT + path_fn("qa_list_len1000.bin") + """
to start application with permission to write files -> returns Int:
    let mutable xs be host_buf_new()
    for i from 0 to 1000:
        set xs to host_buf_push(xs, i)
    let n be host_buf_len(xs)
    let last be n - 1
    let mutable s be 0
    for i from 0 to n:
        set s to s + host_buf_get(xs, i)
    let mutable out be host_buf_new()
""" + push_int("out", "n") + push_int("out", "s") + push_int("out", "xs[0]") + push_int("out", "xs[last]") + """
    let w be host_write_file(path_out(), out)
    return s + w
""")

add("list_len100000", "100000-element dynamic list", APPEND_INT + path_fn("qa_list_len100000.bin") + """
to start application with permission to write files -> returns Int:
    let mutable xs be host_buf_new()
    for i from 0 to 100000:
        set xs to host_buf_push(xs, i)
    let n be host_buf_len(xs)
    let last be n - 1
    let sample be xs[54321]
    let mutable s be 0
    for i from 0 to n:
        set s to s + host_buf_get(xs, i)
    let mutable out be host_buf_new()
""" + push_int("out", "n") + push_int("out", "s") + push_int("out", "xs[0]") + push_int("out", "xs[last]") + push_int("out", "sample") + """
    let w be host_write_file(path_out(), out)
    return s + w
""")

add("list_growth", "capacity growth boundaries 3/4, 7/8, 63/64", APPEND_INT + path_fn("qa_list_growth.bin") + """
to start application with permission to write files -> returns Int:
    let mutable xs be host_buf_new()
    let mutable l4 be 0
    let mutable l8 be 0
    let mutable l64 be 0
    for i from 0 to 71:
        set xs to host_buf_push(xs, i)
        if i == 3:
            set l4 to host_buf_len(xs)
        if i == 7:
            set l8 to host_buf_len(xs)
        if i == 63:
            set l64 to host_buf_len(xs)
    let n be host_buf_len(xs)
    let mutable out be host_buf_new()
""" + push_int("out", "n") + push_int("out", "l4") + push_int("out", "l8") + push_int("out", "l64") + push_int("out", "xs[0]") + push_int("out", "xs[3]") + push_int("out", "xs[7]") + push_int("out", "xs[63]") + push_int("out", "xs[70]") + """
    let w be host_write_file(path_out(), out)
    return n + w
""")

add("list_alias_growth", "aliased handles observe in-place growth and mutation", APPEND_INT + path_fn("qa_list_alias_growth.bin") + """
to start application with permission to write files -> returns Int:
    let a be host_buf_new()
    let b be a
    let mutable aa be a
    for i from 0 to 100:
        set aa to host_buf_push(aa, i)
    let st be host_buf_set(b, 50, 555)
    let n be host_buf_len(a)
    let mutable out be host_buf_new()
""" + push_int("out", "n") + push_int("out", "a[0]") + push_int("out", "a[99]") + push_int("out", "b[50]") + """
    let w be host_write_file(path_out(), out)
    return n + st + w
""")

add("list_get_set", "checked get/set including safe out-of-range results", APPEND_INT + path_fn("qa_list_get_set.bin") + """
to start application with permission to write files -> returns Int:
    let xs be List of Int [10, 20, 30]
    let g0 be host_buf_get(xs, 0)
    let g2 be host_buf_get(xs, 2)
    let g_hi be host_buf_get(xs, 3)
    let g_neg be host_buf_get(xs, 0 - 1)
    let st_in be host_buf_set(xs, 1, 77)
    let v1 be host_buf_get(xs, 1)
    let st_hi be host_buf_set(xs, 3, 9)
    let st_neg be host_buf_set(xs, 0 - 1, 9)
    let mutable out be host_buf_new()
""" + push_int("out", "g0") + push_int("out", "g2") + push_int("out", "g_hi") + push_int("out", "g_neg") + push_int("out", "st_in") + push_int("out", "v1") + push_int("out", "st_hi") + push_int("out", "st_neg") + """
    let w be host_write_file(path_out(), out)
    return w
""")

add("list_raw_index_ok", "raw checked indexing in range", APPEND_INT + path_fn("qa_list_raw_index_ok.bin") + """
to start application with permission to write files -> returns Int:
    let xs be List of Int [4, 5, 6, 7]
    let i be 2
    let a be xs[0]
    let b be xs[3]
    let c be xs[i]
    let mutable out be host_buf_new()
""" + push_int("out", "a") + push_int("out", "b") + push_int("out", "c") + """
    let w be host_write_file(path_out(), out)
    return a + b + c + w
""")

add("list_raw_index_abort", "raw index at len aborts with 134", path_fn("qa_list_raw_index_abort.bin") + """
to start application with permission to write files -> returns Int:
    let xs be List of Int [4, 5, 6, 7]
    let out be List of Int [65, 66, 79, 82, 84, 10]
    let w be host_write_file(path_out(), out)
    let n be host_buf_len(xs)
    return xs[n]
""")

add("list_raw_neg_abort", "raw negative index aborts with 134", path_fn("qa_list_raw_neg_abort.bin") + """
to start application with permission to write files -> returns Int:
    let xs be List of Int [4, 5, 6, 7]
    let out be List of Int [65, 66, 79, 82, 84, 10]
    let w be host_write_file(path_out(), out)
    let neg be 0 - 1
    return xs[neg]
""")

add("list_two_interleaved", "two independent lists interleaved", APPEND_INT + path_fn("qa_list_two_interleaved.bin") + """
to start application with permission to write files -> returns Int:
    let mutable a be host_buf_new()
    let mutable b be host_buf_new()
    for i from 0 to 30:
        set a to host_buf_push(a, i * 2)
        set b to host_buf_push(b, i * 2 + 1)
    let na be host_buf_len(a)
    let nb be host_buf_len(b)
    let mutable sa be 0
    let mutable sb be 0
    for i from 0 to na:
        set sa to sa + host_buf_get(a, i)
    for i from 0 to nb:
        set sb to sb + host_buf_get(b, i)
    let mutable out be host_buf_new()
""" + push_int("out", "na") + push_int("out", "nb") + push_int("out", "sa") + push_int("out", "sb") + """
    let w be host_write_file(path_out(), out)
    return sa + sb + w
""")

add("list_in_record", "record fields hold shared list handles", """
define record Holder:
    xs as List of Int
    tag as Int

""" + APPEND_INT + path_fn("qa_list_in_record.bin") + """
to start application with permission to write files -> returns Int:
    let xs be List of Int [5, 6]
    let h be Holder { xs: xs, tag: 3 }
    let ys be h.xs
    let p be host_buf_push(ys, 7)
    let n be host_buf_len(h.xs)
    let mutable out be host_buf_new()
""" + push_int("out", "h.tag") + push_int("out", "n") + push_int("out", "h.xs[2]") + """
    let w be host_write_file(path_out(), out)
    return h.tag * 1000 + n * 100 + h.xs[2] + w
""")

add("list_arg_return", "list parameter and list return alias the same buffer", """
to addone with xs as List of Int -> returns List of Int:
    let ys be host_buf_push(xs, 99)
    return ys

""" + APPEND_INT + path_fn("qa_list_arg_return.bin") + """
to start application with permission to write files -> returns Int:
    let xs be List of Int [1, 2]
    let ys be addone(xs)
    let a be host_buf_len(xs)
    let b be host_buf_len(ys)
    let c be xs[2]
    let mutable out be host_buf_new()
""" + push_int("out", "a") + push_int("out", "b") + push_int("out", "c") + """
    let w be host_write_file(path_out(), out)
    return a * 100 + b * 10 + c + w
""")

add("list_of_record_unsupported", "List of record has no aggregate representation", """
define record P:
    a as Int

to start application -> returns Int:
    let p be P { a: 5 }
    let xs be List of P [p]
    return host_buf_len(xs)
""")

# ---------------------------------------------------------------------------
# 11 arguments
# ---------------------------------------------------------------------------
add("args11_sum", "eleven integer arguments", APPEND_INT + path_fn("qa_args11_sum.bin") + """
to f with a as Int, b as Int, c as Int, d as Int, e as Int, f0 as Int, g as Int, h as Int, i as Int, j as Int, k as Int -> returns Int:
    return a + b * 2 + c * 3 + d * 4 + e * 5 + f0 * 6 + g * 7 + h * 8 + i * 9 + j * 10 + k * 11

to start application with permission to write files -> returns Int:
    let r be f(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
    let mutable out be host_buf_new()
""" + push_int("out", "r") + """
    let w be host_write_file(path_out(), out)
    return r + w
""")

add("args11_boundary", "six versus seven parameter boundary", APPEND_INT + path_fn("qa_args11_boundary.bin") + """
to f6 with a as Int, b as Int, c as Int, d as Int, e as Int, f as Int -> returns Int:
    return a + b + c + d + e + f

to f7 with a as Int, b as Int, c as Int, d as Int, e as Int, f as Int, g as Int -> returns Int:
    return a + b + c + d + e + f + g

to start application with permission to write files -> returns Int:
    let r6 be f6(1, 2, 3, 4, 5, 6)
    let r7 be f7(1, 2, 3, 4, 5, 6, 7)
    let mutable out be host_buf_new()
""" + push_int("out", "r6") + push_int("out", "r7") + """
    let w be host_write_file(path_out(), out)
    return r6 + r7 + w
""")

add("args11_mixed", "eleven arguments carrying a record and a list handle", APPEND_INT + path_fn("qa_args11_mixed.bin") + """
define record Pair:
    a as Int
    b as Int

to mk with x as Int, y as Int -> returns Pair:
    let ax be x * 2
    let by be y * 3
    let p be Pair { a: ax, b: by }
    return p

to combine with p as Pair, xs as List of Int, a as Int, b as Int, c as Int, d as Int, e as Int, f as Int, g as Int, h as Int, i as Int -> returns Int:
    return p.a + p.b + host_buf_len(xs) + a + b + c + d + e + f + g + h + i

to start application with permission to write files -> returns Int:
    let p be mk(2, 3)
    let xs be List of Int [9, 8]
    let r be combine(p, xs, 1, 1, 1, 1, 1, 1, 1, 1, 1)
    let mutable out be host_buf_new()
""" + push_int("out", "r") + """
    let w be host_write_file(path_out(), out)
    return r + w
""")

add("args12_unsupported", "twelve arguments exceed the frozen eleven-argument ABI", """
to g with a as Int, b as Int, c as Int, d as Int, e as Int, f as Int, h as Int, i as Int, j as Int, k as Int, l as Int, m as Int -> returns Int:
    return a + b + c + d + e + f + h + i + j + k + l + m

to start application -> returns Int:
    return g(1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1)
""")

add("host_unknown_unsupported", "unknown host builtin must fail closed", """
to start application -> returns Int:
    let b be host_buf_frobnicate(1)
    return 0
""")

# ---------------------------------------------------------------------------
# Recursion and stack frames
# ---------------------------------------------------------------------------
add("recursion_deep10k", "recursion depth 10000", APPEND_INT + path_fn("qa_recursion_deep10k.bin") + """
to sumto with n as Int -> returns Int:
    if n <= 0:
        return 0
    return n + sumto(n - 1)

to start application with permission to write files -> returns Int:
    let r be sumto(10000)
    let mutable out be host_buf_new()
""" + push_int("out", "r") + """
    let w be host_write_file(path_out(), out)
    return r + w
""")

add("recursion_deep100k", "recursion depth 100000 stress probe", APPEND_INT + path_fn("qa_recursion_deep100k.bin") + """
to sumto with n as Int -> returns Int:
    if n <= 0:
        return 0
    return n + sumto(n - 1)

to start application with permission to write files -> returns Int:
    let r be sumto(100000)
    let mutable out be host_buf_new()
""" + push_int("out", "r") + """
    let w be host_write_file(path_out(), out)
    return r + w
""")

wide_calls = "\n".join("    let a%d be a%d + 1" % (k, k - 1) for k in range(1, 20))
add("large_frame", "large stack frame with twenty live locals and depth 1000", APPEND_INT + path_fn("qa_large_frame.bin") + """
to wide with n as Int -> returns Int:
    let a0 be n + 1
""" + wide_calls + """
    if n <= 0:
        return a19
    return a19 + wide(n - 1)

to start application with permission to write files -> returns Int:
    let r be wide(1000)
    let mutable out be host_buf_new()
""" + push_int("out", "r") + """
    let w be host_write_file(path_out(), out)
    return r + w
""")

# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------
add("file_write_empty", "write and read a zero-byte file", APPEND_INT + path_fn("qa_empty.bin", "path_data") + path_fn("qa_file_empty_summary.bin", "path_summary") + """
to start application with permission to read files, write files -> returns Int:
    let empty be host_buf_new()
    let w be host_write_file(path_data(), empty)
    let src be host_read_file(path_data())
    let st be host_buf_get(src, 0)
    let n be host_buf_len(src)
    let mutable out be host_buf_new()
""" + push_int("out", "w") + push_int("out", "st") + push_int("out", "n") + """
    let w2 be host_write_file(path_summary(), out)
    return w + st + w2
""")

add("file_write_large", "write and verify a 65536-byte patterned file", APPEND_INT + path_fn("qa_large.bin", "path_data") + path_fn("qa_file_large_summary.bin", "path_summary") + """
to start application with permission to read files, write files -> returns Int:
    let mutable data be host_buf_new()
    for i from 0 to 65536:
        let r be i - (i / 256) * 256
        set data to host_buf_push(data, r)
    let w be host_write_file(path_data(), data)
    let src be host_read_file(path_data())
    let st be host_buf_get(src, 0)
    let n be host_buf_len(src)
    let mutable s be 0
    for i from 1 to n:
        set s to s + host_buf_get(src, i)
    let mutable out be host_buf_new()
""" + push_int("out", "w") + push_int("out", "st") + push_int("out", "n") + push_int("out", "s") + """
    let w2 be host_write_file(path_summary(), out)
    return s + w2
""")

add("file_read_missing", "reading a missing file returns status 1", APPEND_INT + path_fn("qa_absent.bin") + path_fn("qa_file_missing_summary.bin", "path_summary") + """
to start application with permission to read files, write files -> returns Int:
    let src be host_read_file(path_out())
    let st be host_buf_get(src, 0)
    let mutable out be host_buf_new()
""" + push_int("out", "st") + """
    let w be host_write_file(path_summary(), out)
    return st + w
""")

add("file_invalid_path", "write and read through a nonexistent directory", APPEND_INT + path_fn("no_such_dir/qa.bin", "path_data") + path_fn("qa_file_invalid_summary.bin", "path_summary") + """
to start application with permission to read files, write files -> returns Int:
    let empty be host_buf_new()
    let w be host_write_file(path_data(), empty)
    let src be host_read_file(path_data())
    let st be host_buf_get(src, 0)
    let mutable out be host_buf_new()
""" + push_int("out", "w") + push_int("out", "st") + """
    let w2 be host_write_file(path_summary(), out)
    return w + st + w2
""")

add("file_roundtrip", "byte roundtrip including embedded NUL", APPEND_INT + path_fn("qa_roundtrip.bin", "path_data") + path_fn("qa_roundtrip_copy.bin", "path_copy") + path_fn("qa_file_roundtrip_summary.bin", "path_summary") + """
to start application with permission to read files, write files -> returns Int:
    let data be List of Int [0, 1, 255, 0, 65, 10, 13, 0]
    let w be host_write_file(path_data(), data)
    let src be host_read_file(path_data())
    let st be host_buf_get(src, 0)
    let n be host_buf_len(src)
    let mutable copy be host_buf_new()
    for i from 1 to n:
        set copy to host_buf_push(copy, host_buf_get(src, i))
    let w2 be host_write_file(path_copy(), copy)
    let mutable out be host_buf_new()
""" + push_int("out", "st") + push_int("out", "n") + """
    let w3 be host_write_file(path_summary(), out)
    return st + w + w2 + w3
""")

add("file_path_nul", "path list is NUL-terminated; trailing elements are ignored", APPEND_INT + path_fn("qa_nul.bin", "path_data") + path_fn("qa_file_path_nul_summary.bin", "path_summary") + """
to path_data_tail -> returns List of Int:
    return List of Int [113, 97, 95, 110, 117, 108, 46, 98, 105, 110, 0, 88, 89]

to start application with permission to read files, write files -> returns Int:
    let w be host_write_file(path_data_tail(), List of Int [65])
    let src be host_read_file(path_data())
    let st be host_buf_get(src, 0)
    let n be host_buf_len(src)
    let mutable out be host_buf_new()
""" + push_int("out", "w") + push_int("out", "st") + push_int("out", "n") + """
    let w2 be host_write_file(path_summary(), out)
    return w + st + w2
""")

# ---------------------------------------------------------------------------
# Integer boundaries
# ---------------------------------------------------------------------------
INT_MIN_DIGITS = ", ".join(str(b) for b in b"-9223372036854775808")
add("int64_boundaries", "64-bit integer boundaries written as exact decimal bytes", APPEND_INT + path_fn("qa_int64_boundaries.bin") + """
to start application with permission to write files -> returns Int:
    let mutable out be host_buf_new()
""" + push_int("out", "0") + push_int("out", "1") + push_int("out", "0 - 1") + push_int("out", "2147483647") + push_int("out", "2147483648") + push_int("out", "4294967296") + push_int("out", "4294967301") + push_int("out", "9223372036854775807") + push_int("out", "0 - 2147483648") + """
    let intmin be List of Int [""" + INT_MIN_DIGITS + """]""" + """
    let digits be host_buf_len(intmin)
    for i from 0 to digits:
        set out to host_buf_push(out, intmin[i])
    set out to host_buf_push(out, 10)
    let w be host_write_file(path_out(), out)
    return w
""")

# ---------------------------------------------------------------------------
# Positive control: a scalar program every stage can already run.  This proves
# the harness observes real PASS results instead of reporting BLOCKED for
# everything, and exercises exit-code and PE plumbing end to end.
# ---------------------------------------------------------------------------
add("control_scalar", "positive control: scalar loop through every stage", """
to start application -> returns Int:
    let mutable s be 0
    for i from 0 to 7:
        set s to s + i
    return s
""")

# ---------------------------------------------------------------------------
# Arena exhaustion
# ---------------------------------------------------------------------------
add("arena_exhaust", "allocate records until the fixed arena fails closed", wide25_record() + path_fn("qa_arena.bin") + """
to start application with permission to write files -> returns Int:
    let marker be List of Int [65, 82, 69, 78, 65, 10]
    let w be host_write_file(path_out(), marker)
    let mutable sink be 0
    for i from 0 to 2000000:
        let r be """ + wide25_literal("i") + """
        set sink to sink + r.f24
    return sink
""")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for case_id, description, body in CASES:
        header = "# QA fixture %s: %s\n# Generated by tools/make_fixtures.py; expected values live in oracle.py.\n\n" % (case_id, description)
        (OUT / (case_id + ".sjm")).write_text(header + body, encoding="utf-8", newline="\n")
    print("wrote %d fixtures to %s" % (len(CASES), OUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
