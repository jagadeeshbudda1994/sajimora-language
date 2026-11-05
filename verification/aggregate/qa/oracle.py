#!/usr/bin/env python3
"""Independent Python oracle for the aggregate-foundation acceptance suite.

Every expected exit value and every expected output byte sequence is computed
here in pure Python from the frozen contracts and from the fixture algorithm.
This module never imports, executes or parses any Sajimora compiler, interpreter
or artifact, so an agreement between all compilers and this oracle is evidence
and not a self-fulfilling comparison.

Vocabulary used by the harness
------------------------------
expected_exit:
    int                  program returns this value and terminates normally
    "abort:134"          program must fail closed through the raw-index/arena
                         abort convention (exit code 134)
    "reject"             the source must be rejected before an artifact exists
stage0 / c7 / native:
    "match"              run and byte-compare against the oracle
    "abort"              require the fail-closed abort above
    "reject"             require rejection and no artifact
    "grammar_gap"        Stage 0 cannot express the feature; a Stage 0 reject is
                         expected and recorded as a documented reference gap
    "observe"            record the observed Stage 0 behaviour; the authoritative
                         gate is the frozen Stage 1 contract
    "skip"               deliberately not executed (exact reason required)
    "stress"             run when requested; a correct value or a clean
                         fail-closed abort is acceptable, silent corruption is not
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Case:
    id: str
    category: str
    description: str
    expected_exit: int | str
    expected_files: dict[str, bytes] = field(default_factory=dict)
    stage0: str = "match"
    c7: str = "match"
    native: str = "match"
    stress: bool = False
    io: bool = False
    needs_read: bool = False
    needs_write: bool = False
    notes: str = ""
    skip_reason: str = ""


def lines(*values: int) -> bytes:
    return ("".join("%d\n" % v for v in values)).encode("ascii")


LARGE_FILE = bytes(i % 256 for i in range(65536))
LARGE_SUM = sum(LARGE_FILE)
INT64_TEXT = (
    "0\n"
    "1\n"
    "-1\n"
    "2147483647\n"
    "2147483648\n"
    "4294967296\n"
    "4294967301\n"
    "9223372036854775807\n"
    "-2147483648\n"
    "-9223372036854775808\n"
).encode("ascii")


def _case(*args, **kwargs) -> Case:
    return Case(*args, **kwargs)


CASES: list[Case] = [
    # ------------------------------------------------------------------
    # Records
    # ------------------------------------------------------------------
    _case(
        "rec_empty", "records", "empty record construction",
        expected_exit=0,
        expected_files={"qa_rec_empty.bin": b"EMPTY\n"},
        stage0="grammar_gap",
        notes="Stage 0 grammar requires at least one field; Stage-1-only capability.",
        skip_reason="Stage 0 parser rejects an empty record declaration (expected Indent/field).",
    ),
    _case(
        "rec_one_field", "records", "single-field record",
        expected_exit=42,
        expected_files={"qa_rec_one_field.bin": bytes([42])},
    ),
    _case(
        "rec_25_fields", "records", "25-field record, every field read",
        expected_exit=sum(3 * k + 1 for k in range(25)),
        expected_files={"qa_rec_25_fields.bin": bytes(3 * k + 1 for k in range(25))},
    ),
    _case(
        "rec_nested3", "records", "three-level nested records, stepwise chains",
        expected_exit=735,
        expected_files={"qa_rec_nested3.bin": bytes([7, 3, 5])},
    ),
    _case(
        "rec_nested3_chain", "records", "three-level single member chain",
        expected_exit=7,
        expected_files={"qa_rec_nested3_chain.bin": b"CHAIN\n"},
        stage0="grammar_gap",
        notes="Stage 0 lowers only one field access; t.mid.leaf.v becomes an unknown variable.",
        skip_reason="Stage 0 cannot compile a multi-level member chain (lowering limitation).",
    ),
    _case(
        "rec_construction", "records", "out-of-order Boolean and Int fields",
        expected_exit=34,
        expected_files={"qa_rec_construction.bin": bytes([3, 4, 1])},
    ),
    _case(
        "rec_field_reads", "records", "read all eight fields",
        expected_exit=sum(10 * (k + 1) for k in range(8)),
        expected_files={"qa_rec_field_reads.bin": bytes(10 * (k + 1) for k in range(8))},
    ),
    _case(
        "rec_args_returns", "records", "record parameter and record return",
        expected_exit=23,
        expected_files={"qa_rec_args_returns.bin": bytes([8, 15])},
    ),
    _case(
        "rec_whole_assign", "records", "whole-record assignment is a handle copy",
        expected_exit=3,
        expected_files={"qa_rec_whole_assign.bin": bytes([1, 2])},
    ),
    _case(
        "rec_unknown_field", "malformed-records", "undeclared record field",
        expected_exit="reject",
        stage0="observe",
        notes="Stage 0 accepts undeclared fields; the frozen design requires a checker reject.",
    ),
    _case(
        "rec_missing_field", "malformed-records", "missing field initializer",
        expected_exit="reject",
        stage0="observe",
        notes="Stage 0 accepts a missing initializer; the frozen design requires a checker reject.",
    ),
    _case(
        "rec_duplicate_field", "malformed-records", "duplicate field initializer",
        expected_exit="reject",
        stage0="observe",
        notes="Stage 0 accepts duplicate fields; the frozen design requires a checker reject.",
    ),
    _case(
        "rec_wrong_type", "malformed-records", "Boolean into Int field",
        expected_exit="reject",
        stage0="observe",
        notes="Stage 0 does not type-check record field initializers.",
    ),
    _case(
        "rec_field_assign", "malformed-records", "field assignment rejected",
        expected_exit="reject",
        stage0="reject",
    ),
    _case(
        "rec_unknown_type", "malformed-records", "undeclared record type",
        expected_exit="reject",
        stage0="observe",
        notes="Stage 0 accepts an undeclared record type as a value.",
    ),
    # ------------------------------------------------------------------
    # Lists
    # ------------------------------------------------------------------
    _case(
        "list_len0", "lists", "empty list literal",
        expected_exit=0,
        expected_files={"qa_list_len0.bin": bytes([0])},
    ),
    _case(
        "list_len1", "lists", "one-element list literal",
        expected_exit=7,
        expected_files={"qa_list_len1.bin": bytes([1, 7])},
    ),
    _case(
        "list_len64", "lists", "64-element list literal",
        expected_exit=sum(range(64)),
        expected_files={"qa_list_len64.bin": lines(64, 0, 63, sum(range(64)))},
    ),
    _case(
        "list_len1000", "lists", "1000-element dynamic list",
        expected_exit=sum(range(1000)),
        expected_files={"qa_list_len1000.bin": lines(1000, sum(range(1000)), 0, 999)},
    ),
    _case(
        "list_len100000", "lists", "100000-element dynamic list",
        expected_exit=sum(range(100000)),
        expected_files={"qa_list_len100000.bin": lines(100000, sum(range(100000)), 0, 99999, 54321)},
    ),
    _case(
        "list_growth", "lists", "growth boundaries 3/4, 7/8, 63/64",
        expected_exit=71,
        expected_files={"qa_list_growth.bin": lines(71, 4, 8, 64, 0, 3, 7, 63, 70)},
    ),
    _case(
        "list_alias_growth", "lists", "aliased handles observe growth and set",
        expected_exit=100,
        expected_files={"qa_list_alias_growth.bin": lines(100, 0, 99, 555)},
    ),
    _case(
        "list_get_set", "lists", "checked get/set and safe bounds",
        expected_exit=0,
        expected_files={"qa_list_get_set.bin": lines(10, 30, 0, 0, 0, 77, 1, 1)},
    ),
    _case(
        "list_raw_index_ok", "lists", "raw indexing in range",
        expected_exit=17,
        expected_files={"qa_list_raw_index_ok.bin": lines(4, 7, 6)},
    ),
    _case(
        "list_raw_index_abort", "lists", "raw index at len aborts",
        expected_exit="abort:134",
        expected_files={"qa_list_raw_index_abort.bin": b"ABORT\n"},
        stage0="abort", c7="abort", native="abort",
    ),
    _case(
        "list_raw_neg_abort", "lists", "raw negative index aborts",
        expected_exit="abort:134",
        expected_files={"qa_list_raw_neg_abort.bin": b"ABORT\n"},
        stage0="abort", c7="abort", native="abort",
    ),
    _case(
        "list_two_interleaved", "lists", "two independent interleaved lists",
        expected_exit=sum(2 * i for i in range(30)) + sum(2 * i + 1 for i in range(30)),
        expected_files={"qa_list_two_interleaved.bin": lines(
            30, 30, sum(2 * i for i in range(30)), sum(2 * i + 1 for i in range(30)))},
    ),
    _case(
        "list_in_record", "lists", "record fields share list handles",
        expected_exit=3307,
        expected_files={"qa_list_in_record.bin": lines(3, 3, 7)},
    ),
    _case(
        "list_arg_return", "lists", "list parameter and return alias",
        expected_exit=429,
        expected_files={"qa_list_arg_return.bin": lines(3, 3, 99)},
    ),
    _case(
        "list_of_record_unsupported", "unsupported", "List of record is not representable",
        expected_exit="reject",
        stage0="observe",
        notes="Stage 0 accepts List of record; the frozen List ABI is List of Int only.",
    ),
    # ------------------------------------------------------------------
    # Eleven arguments
    # ------------------------------------------------------------------
    _case(
        "args11_sum", "arguments", "eleven integer arguments",
        expected_exit=sum(i * i for i in range(1, 12)),
        expected_files={"qa_args11_sum.bin": lines(sum(i * i for i in range(1, 12)))},
    ),
    _case(
        "args11_boundary", "arguments", "six versus seven parameter boundary",
        expected_exit=sum(range(1, 7)) + sum(range(1, 8)),
        expected_files={"qa_args11_boundary.bin": lines(sum(range(1, 7)), sum(range(1, 8)))},
    ),
    _case(
        "args11_mixed", "arguments", "record and list handles in eleven arguments",
        expected_exit=(2 * 2) + (3 * 3) + 2 + 9,
        expected_files={"qa_args11_mixed.bin": lines((2 * 2) + (3 * 3) + 2 + 9)},
    ),
    _case(
        "args12_unsupported", "unsupported", "twelve arguments exceed the ABI",
        expected_exit="reject",
        stage0="observe",
        notes="Stage 0 supports twelve parameters; the frozen Stage 1 ABI caps at eleven and must fail closed.",
    ),
    _case(
        "host_unknown_unsupported", "unsupported", "unknown host builtin",
        expected_exit="reject",
        stage0="reject",
    ),
    # ------------------------------------------------------------------
    # Recursion and frames
    # ------------------------------------------------------------------
    _case(
        "recursion_deep10k", "recursion", "recursion depth 10000",
        expected_exit=sum(range(10001)),
        expected_files={"qa_recursion_deep10k.bin": lines(sum(range(10001)))},
    ),
    _case(
        "recursion_deep100k", "recursion", "recursion depth 100000 stress probe",
        expected_exit=sum(range(100001)),
        expected_files={"qa_recursion_deep100k.bin": lines(sum(range(100001)))},
        stage0="skip", c7="stress", native="stress", stress=True,
        notes="A correct value or a clean fail-closed abort is acceptable; silent corruption is not.",
        skip_reason="Stage 0 JIT overflows the host stack at depth 100000 (observed).",
    ),
    _case(
        "large_frame", "recursion", "twenty live locals, depth 1000",
        expected_exit=20 + sum(n + 20 for n in range(1, 1001)),
        expected_files={"qa_large_frame.bin": lines(20 + sum(n + 20 for n in range(1, 1001)))},
    ),
    # ------------------------------------------------------------------
    # Files
    # ------------------------------------------------------------------
    _case(
        "file_write_empty", "files", "zero-byte file write and read",
        expected_exit=0,
        expected_files={
            "qa_empty.bin": b"",
            "qa_file_empty_summary.bin": lines(0, 0, 1),
        },
        io=True, needs_read=True, needs_write=True,
    ),
    _case(
        "file_write_large", "files", "65536-byte patterned file roundtrip",
        expected_exit=LARGE_SUM,
        expected_files={
            "qa_large.bin": LARGE_FILE,
            "qa_file_large_summary.bin": lines(0, 0, 65537, LARGE_SUM),
        },
        io=True, needs_read=True, needs_write=True,
    ),
    _case(
        "file_read_missing", "files", "missing file returns status 1",
        expected_exit=1,
        expected_files={"qa_file_missing_summary.bin": lines(1)},
        io=True, needs_read=True, needs_write=True,
    ),
    _case(
        "file_invalid_path", "files", "nonexistent directory returns status 1",
        expected_exit=2,
        expected_files={"qa_file_invalid_summary.bin": lines(1, 1)},
        io=True, needs_read=True, needs_write=True,
    ),
    _case(
        "file_roundtrip", "files", "byte roundtrip including embedded NUL",
        expected_exit=0,
        expected_files={
            "qa_roundtrip.bin": bytes([0, 1, 255, 0, 65, 10, 13, 0]),
            "qa_roundtrip_copy.bin": bytes([0, 1, 255, 0, 65, 10, 13, 0]),
            "qa_file_roundtrip_summary.bin": lines(0, 9),
        },
        io=True, needs_read=True, needs_write=True,
    ),
    _case(
        "file_path_nul", "files", "NUL-terminated path ignores trailing elements",
        expected_exit=0,
        expected_files={
            "qa_nul.bin": b"A",
            "qa_file_path_nul_summary.bin": lines(0, 0, 2),
        },
        io=True, needs_read=True, needs_write=True,
    ),
    # ------------------------------------------------------------------
    # Integer boundaries
    # ------------------------------------------------------------------
    _case(
        "int64_boundaries", "integers", "64-bit boundary values as decimal bytes",
        expected_exit=0,
        expected_files={"qa_int64_boundaries.bin": INT64_TEXT},
    ),
    # ------------------------------------------------------------------
    # Positive control
    # ------------------------------------------------------------------
    _case(
        "control_scalar", "control", "scalar loop must PASS every stage",
        expected_exit=21,
        expected_files={},
    ),
    # ------------------------------------------------------------------
    # Arena exhaustion
    # ------------------------------------------------------------------
    _case(
        "arena_exhaust", "arena", "record allocation exhausts the fixed arena",
        expected_exit="abort:134",
        expected_files={"qa_arena.bin": b"ARENA\n"},
        stage0="skip", c7="skip", native="abort",
        skip_reason="Stage 0 uses HeapAlloc and has no fixed arena; the interpreter stress run is optional.",
        notes="The frozen ABI does not publish a numeric arena size; the fixture allocates 2,000,000 200-byte records (400 MB).",
    ),
]


CASES_BY_ID = {case.id: case for case in CASES}


def validate_oracle() -> list[str]:
    """Structural self-check; fails closed on duplicate or missing metadata."""
    problems: list[str] = []
    seen: set[str] = set()
    for case in CASES:
        if case.id in seen:
            problems.append("duplicate case id: %s" % case.id)
        seen.add(case.id)
        for mode in (case.stage0, case.c7, case.native):
            if mode not in {"match", "abort", "reject", "grammar_gap", "observe", "skip", "stress"}:
                problems.append("%s: invalid mode %r" % (case.id, mode))
        if case.expected_exit == "reject" and case.expected_files:
            problems.append("%s: reject case declares output files" % case.id)
        if case.expected_exit == "abort:134" and not case.expected_files:
            problems.append("%s: abort case must declare a pre-abort marker file" % case.id)
        if case.stage0 == "skip" and not case.skip_reason:
            problems.append("%s: skip without reason" % case.id)
    return problems


if __name__ == "__main__":
    issues = validate_oracle()
    if issues:
        print("ORACLE INVALID")
        for issue in issues:
            print(" -", issue)
        raise SystemExit(1)
    print("oracle cases:", len(CASES))
    for category in sorted({c.category for c in CASES}):
        print("  %-18s %d" % (category, sum(1 for c in CASES if c.category == category)))
