"""Tiny fixed-grammar reference experiment, not TypeScript or the Salsa library."""
from __future__ import annotations

import gc
import hashlib
import json
import os
import platform
import re
import statistics
import sys
import tracemalloc
from dataclasses import FrozenInstanceError, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from time import get_clock_info, perf_counter_ns
from typing import Iterator

ROOT = Path(__file__).resolve().parent
FILES = ("main.ts", "service.ts", "database.ts")
FILE_INDEX = {name: i for i, name in enumerate(FILES)}
EXPORTS = {"main.ts": "mainValue", "service.ts": "serviceValue",
           "database.ts": "databaseValue"}
MODES = ("full_recompute", "dependency_lazy", "equality_cutoff")
SCENARIOS = ("value_change", "comment_only")
BATCH_SIZE = 256
ITERATIONS = 5
MAIN = "value:main.ts"
DB_INPUT = "input:database.ts"
UNRELATED = "unrelated:constant"
UNRELATED_VALUE = 41


@dataclass(frozen=True, slots=True, eq=False)
class Green:
    kind: str
    text: str | None
    children: tuple[Green, ...]
    width: int


# Every character is retained, including unsupported characters. The semantic
# parser below rejects everything outside its deliberately tiny grammar.
TOKEN_RE = re.compile(
    r'(?P<comment>//[^\r\n]*)|(?P<newline>\r\n|[\r\n])|'
    r'(?P<space>[^\S\r\n]+)|(?P<string>"[^"\r\n]*")|'
    r'(?P<identifier>[A-Za-z_]\w*)|(?P<number>[0-9]+)|'
    r'(?P<punctuation>[{};=+])|(?P<unknown>.)'
)
TRIVIA = {"comment", "newline", "space"}


class Interner:
    """Strong, experiment-lifetime pool; complete lines are lexed on every edit."""

    def __init__(self) -> None:
        self.pool: dict[tuple, Green] = {}
        self.hits = 0
        self.misses = 0

    def intern(self, kind: str, text: str | None = None,
               children: tuple[Green, ...] = ()) -> Green:
        # Green equality/hash are identity-based; interned children make this
        # structural interning bottom-up without storing positions in greens.
        key = (kind, text, children)
        existing = self.pool.get(key)
        if existing is not None:
            self.hits += 1
            return existing
        node = Green(kind, text, children,
                     len(text) if text is not None else sum(c.width for c in children))
        self.pool[key] = node
        self.misses += 1
        return node

    def parse(self, source: str) -> Green:
        lines = []
        for line in source.splitlines(keepends=True):
            tokens = tuple(self.intern(match.lastgroup, match.group())
                           for match in TOKEN_RE.finditer(line))
            lines.append(self.intern("line", children=tokens))
        return self.intern("file", children=tuple(lines))


def reconstruct(node: Green) -> str:
    if node.text is not None:
        return node.text
    return "".join(reconstruct(child) for child in node.children)


def walk_green(node: Green) -> Iterator[Green]:
    yield node
    for child in node.children:
        yield from walk_green(child)


@dataclass(frozen=True, slots=True, eq=False)
class Red:
    green: Green
    parent: Red | None = None
    offset: int = 0

    @property
    def span(self) -> tuple[int, int]:
        return self.offset, self.offset + self.green.width

    def children(self) -> Iterator[Red]:
        offset = self.offset
        for child in self.green.children:
            yield Red(child, self, offset)
            offset += child.width

    def walk(self) -> Iterator[Red]:
        yield self
        for child in self.children():
            yield from child.walk()

    def line_column(self) -> tuple[int, int]:
        root = self
        while root.parent is not None:
            root = root.parent
        prefix = reconstruct(root.green)[:self.offset]
        return prefix.count("\n"), len(prefix) - prefix.rfind("\n") - 1


@dataclass(frozen=True, slots=True)
class Snapshot:
    roots: tuple[Green, ...]

    def root(self, filename: str) -> Green:
        return self.roots[FILE_INDEX[filename]]

    def with_database(self, database: Green) -> Snapshot:
        return Snapshot((self.roots[0], self.roots[1], database))


def initial_snapshot(pool: Interner, sources: dict[str, str]) -> Snapshot:
    return Snapshot(tuple(pool.parse(sources[name]) for name in FILES))


def build_updates(pool: Interner, initial: Snapshot,
                  database_sources: tuple[str, ...]) -> tuple[Snapshot, ...]:
    return tuple(initial.with_database(pool.parse(source)) for source in database_sources)


@dataclass(frozen=True, slots=True)
class Shape:
    export_name: str
    dependency_file: str | None
    imported_name: str | None
    number: int  # literal value, or the small constant added to an imported value


SEMANTIC_RE = re.compile(
    r'(?:import \{ ([A-Za-z_]\w*) \} from "(\./[a-z]+)" ; )?'
    r'export const ([A-Za-z_]\w*) = (?:([0-9]+)|([A-Za-z_]\w*) \+ ([0-9]+)) ;'
)


def parse_shape(root: Green) -> Shape:
    significant = " ".join(node.text for node in walk_green(root)
                           if node.text is not None and node.kind not in TRIVIA)
    match = SEMANTIC_RE.fullmatch(significant)
    if match is None:
        raise ValueError("Outside the tiny import/export numeric grammar")
    imported, module, exported, literal, operand, addend = match.groups()
    if literal is not None and imported is None:
        return Shape(exported, None, None, int(literal))
    if imported is not None and operand == imported and addend is not None:
        return Shape(exported, module[2:] + ".ts", imported, int(addend))
    raise ValueError("Only a literal or the sole imported name plus an integer is supported")


@dataclass(frozen=True, slots=True)
class QuerySpec:
    name: str
    kind: str
    dependencies: tuple[str, ...]
    filename: str | None = None


# Topological order. Input nodes are revisioned sources, not evaluated queries.
SPECS = (
    QuerySpec("shape:database.ts", "shape", (DB_INPUT,), "database.ts"),
    QuerySpec("value:database.ts", "value", ("shape:database.ts",), "database.ts"),
    QuerySpec("shape:service.ts", "shape", ("input:service.ts",), "service.ts"),
    QuerySpec("value:service.ts", "value", ("shape:service.ts", "value:database.ts"), "service.ts"),
    QuerySpec("shape:main.ts", "shape", ("input:main.ts",), "main.ts"),
    QuerySpec(MAIN, "value", ("shape:main.ts", "value:service.ts"), "main.ts"),
    QuerySpec(UNRELATED, "independent", ()),
)
SPEC_BY_NAME = {spec.name: spec for spec in SPECS}
QUERY_NAMES = tuple(SPEC_BY_NAME)


def reverse_closure(input_name: str) -> tuple[str, ...]:
    reached = {input_name}
    while True:
        additions = {spec.name for spec in SPECS
                     if any(dep in reached for dep in spec.dependencies)} - reached
        if not additions:
            return tuple(name for name in QUERY_NAMES if name in reached)
        reached.update(additions)


DB_CLOSURE = reverse_closure(DB_INPUT)


def zeros() -> dict[str, int]:
    return dict.fromkeys(QUERY_NAMES, 0)


@dataclass(slots=True)
class Metrics:
    invalidated: dict[str, int] = field(default_factory=zeros)
    evaluated: dict[str, int] = field(default_factory=zeros)
    validated_without_evaluation: dict[str, int] = field(default_factory=zeros)

    def as_dict(self) -> dict:
        return {name: {"total": sum(values.values()), "by_query": dict(values)}
                for name, values in (
                    ("invalidated", self.invalidated),
                    ("evaluated", self.evaluated),
                    ("validated_without_evaluation", self.validated_without_evaluation))}


@dataclass(frozen=True, slots=True)
class CacheEntry:
    value: Shape | int
    dependency_versions: tuple[int, ...]
    changed_at: int


class Engine:
    """Static dependency closure with optional equality-based value backdating."""

    def __init__(self, mode: str, snapshot: Snapshot, trace: bool = False) -> None:
        self.mode = mode
        self.snapshot = snapshot
        self.revision = 0
        self.input_versions = {"input:" + name: 0 for name in FILES}
        self.entries: dict[str, CacheEntry] = {}
        self.dirty = set(QUERY_NAMES)
        self.metrics = Metrics()
        self.trace = trace
        self.events: dict[str, list[str]] = {
            "invalidated": [], "evaluated": [], "validated_without_evaluation": []}

    def record(self, category: str, name: str) -> None:
        getattr(self.metrics, category)[name] += 1
        if self.trace:
            self.events[category].append(name)

    def prime_all(self) -> None:
        for name in QUERY_NAMES:
            self.get(name)
        self.metrics = Metrics()
        for events in self.events.values():
            events.clear()

    def update_database(self, snapshot: Snapshot) -> None:
        # All workloads are checked outside timing to change database only.
        self.snapshot = snapshot
        self.revision += 1
        self.input_versions[DB_INPUT] = self.revision
        if self.trace:
            for events in self.events.values():
                events.clear()
        invalidated = QUERY_NAMES if self.mode == "full_recompute" else DB_CLOSURE
        for name in invalidated:
            self.dirty.add(name)
            self.record("invalidated", name)
        if self.mode == "full_recompute":
            for name in QUERY_NAMES:
                self.get(name)

    def get(self, name: str) -> Shape | int:
        previous = self.entries.get(name)
        if previous is not None and name not in self.dirty:
            return previous.value
        spec = SPEC_BY_NAME[name]
        values = []
        versions = []
        for dependency in spec.dependencies:
            if dependency.startswith("input:"):
                values.append(self.snapshot.root(dependency[6:]))
                versions.append(self.input_versions[dependency])
            else:
                values.append(self.get(dependency))
                versions.append(self.entries[dependency].changed_at)
        versions = tuple(versions)
        if (self.mode == "equality_cutoff" and previous is not None
                and versions == previous.dependency_versions):
            self.dirty.discard(name)
            self.record("validated_without_evaluation", name)
            return previous.value
        value = self.evaluate(spec, values)
        self.record("evaluated", name)
        changed_at = self.revision
        if self.mode == "equality_cutoff" and previous is not None and value == previous.value:
            changed_at = previous.changed_at
        self.entries[name] = CacheEntry(value, versions, changed_at)
        self.dirty.discard(name)
        return value

    @staticmethod
    def evaluate(spec: QuerySpec, values: list) -> Shape | int:
        if spec.kind == "shape":
            return parse_shape(values[0])
        if spec.kind == "independent":
            return UNRELATED_VALUE
        shape = values[0]
        if shape.export_name != EXPORTS[spec.filename]:
            raise ValueError("This experiment has fixed export names")
        if shape.dependency_file is None and len(values) == 1:
            return shape.number
        if (shape.dependency_file not in EXPORTS
                or shape.imported_name != EXPORTS[shape.dependency_file]
                or spec.dependencies[1:] != ("value:" + shape.dependency_file,)):
            raise ValueError("Imports must match the fixed experiment graph")
        return values[1] + shape.number


def oracle(sources: dict[str, str], filename: str = "main.ts") -> int:
    """Independent text-only, uncached recursive evaluator; never uses green/cache."""
    source = re.sub(r"//[^\r\n]*", "", sources[filename])
    literal = re.fullmatch(r"\s*export\s+const\s+(\w+)\s*=\s*([0-9]+)\s*;\s*", source)
    if literal:
        if literal[1] != EXPORTS[filename]:
            raise ValueError("Oracle export mismatch")
        return int(literal[2])
    imported = re.fullmatch(
        r'\s*import\s*\{\s*(\w+)\s*\}\s*from\s*"\./([a-z]+)"\s*;'
        r'\s*export\s+const\s+(\w+)\s*=\s*(\w+)\s*\+\s*([0-9]+)\s*;\s*', source)
    if imported is None:
        raise ValueError("Oracle input outside fixture grammar")
    dependency = imported[2] + ".ts"
    if (imported[1] != imported[4] or imported[1] != EXPORTS[dependency]
            or imported[3] != EXPORTS[filename]):
        raise ValueError("Oracle import mismatch")
    return oracle(sources, dependency) + int(imported[5])


def workload(sources: dict[str, str], scenario: str) -> tuple[str, ...]:
    original = sources["database.ts"]
    _, body = original.split("\n", 1)
    updates = []
    for step in range(1, BATCH_SIZE + 1):
        if scenario == "value_change":
            updates.append(original.replace("= 10;", f"= {10 + step % 8};"))
        elif step % 8 == 0:
            updates.append(original)
        else:
            prefix = f"// database: comment-only revision {step} " + "x" * (step % 13) + "\n"
            if step % 3 == 0:
                prefix += "// an extra comment line moves source positions\n"
            updates.append(prefix + body)
    return tuple(updates)


def sources_at(base: dict[str, str], database: str) -> dict[str, str]:
    return {**base, "database.ts": database}


def export_red(root: Green) -> Red:
    return next(node for node in Red(root).walk() if node.green.text == "export")


def identity_reuse(before: tuple[Green, ...], after: tuple[Green, ...]) -> dict:
    old = {node for root in before for node in walk_green(root)}
    new = {node for root in after for node in walk_green(root)}
    shared = old & new
    by_layer = {layer: sum((n.kind if n.kind in {"line", "file"} else "token") == layer
                          for n in shared) for layer in ("file", "line", "token")}
    return {"old_unique": len(old), "new_unique": len(new),
            "reused_unique": len(shared), "reused_by_layer": by_layer}


def check_frozen(obj: object, attribute: str) -> None:
    try:
        setattr(obj, attribute, getattr(obj, attribute))
    except FrozenInstanceError:
        return
    raise AssertionError("Expected an immutable dataclass")


def check_snapshots(base: dict[str, str], initial: Snapshot, snapshots: tuple[Snapshot, ...],
                    texts: tuple[str, ...]) -> None:
    for snapshot, database in zip((initial,) + snapshots, (base["database.ts"],) + texts, strict=True):
        expected = sources_at(base, database)
        for name in FILES:
            root = snapshot.root(name)
            assert reconstruct(root) == expected[name]
            assert root.width == len(expected[name])
            for red in Red(root).walk():
                start, end = red.span
                assert expected[name][start:end] == reconstruct(red.green)
        assert snapshot.root("main.ts") is initial.root("main.ts")
        assert snapshot.root("service.ts") is initial.root("service.ts")


def check_trees(base: dict[str, str], initial: Snapshot, snapshots: tuple[Snapshot, ...],
                texts: tuple[str, ...], scenario: str) -> dict:
    check_snapshots(base, initial, snapshots, texts)
    old_red = export_red(initial.root("database.ts"))
    old_position = (old_red.span, old_red.line_column())
    check_frozen(initial, "roots")
    check_frozen(initial.root("database.ts"), "width")
    check_frozen(old_red.green, "text")
    check_frozen(old_red, "offset")
    reuse = []
    moved = []
    previous = initial
    previous_source = base["database.ts"]
    for index, (snapshot, source) in enumerate(zip(snapshots, texts, strict=True)):
        assert source != previous_source  # Every workload item is an actual edit.
        new_red = export_red(snapshot.root("database.ts"))
        expected_offset = source.index("export const")
        assert new_red.offset == expected_offset
        assert new_red.line_column() == (source[:expected_offset].count("\n"), 0)
        assert (old_red.span, old_red.line_column()) == old_position
        assert reconstruct(old_red.parent.green) == "export const databaseValue = 10;\n"
        if scenario == "comment_only":
            assert old_red.green is new_red.green
            assert old_red.parent.green is new_red.parent.green
            if new_red.offset != old_red.offset:
                moved.append({"update": index + 1, "old_span": old_red.span,
                              "new_span": new_red.span, "old_line_column": old_red.line_column(),
                              "new_line_column": new_red.line_column(),
                              "export_line_green_identity_reused": True})
        reuse.append({"update": index + 1,
                      "database": identity_reuse((previous.root("database.ts"),),
                                                 (snapshot.root("database.ts"),)),
                      "workspace": identity_reuse(previous.roots, snapshot.roots)})
        previous, previous_source = snapshot, source
    assert snapshots[-1].root("database.ts") is initial.root("database.ts")
    if scenario == "comment_only":
        assert moved and any(item["new_line_column"][0] != old_position[1][0] for item in moved)
    return {"lossless_all_nodes_all_snapshots": True, "old_snapshots_unchanged": True,
            "frozen_dataclasses_enforced": True, "reversion_reuses_initial_database_root": True,
            "identity_count_definition": "distinct shared object identities, not node occurrences or total allocations",
            "per_update_identity_reuse": reuse, "position_shift_evidence": moved,
            "database_reused_unique_range": [min(row["database"]["reused_unique"] for row in reuse),
                                              max(row["database"]["reused_unique"] for row in reuse)]}


def expected_metrics(mode: str, scenario: str, updates: int) -> dict:
    result = Metrics()
    invalidated = QUERY_NAMES if mode == "full_recompute" else DB_CLOSURE
    evaluated = invalidated
    skipped = ()
    if mode == "equality_cutoff" and scenario == "comment_only":
        evaluated = ("shape:database.ts",)
        skipped = tuple(name for name in DB_CLOSURE if name not in evaluated)
    for name in invalidated:
        result.invalidated[name] = updates
    for name in evaluated:
        result.evaluated[name] = updates
    for name in skipped:
        result.validated_without_evaluation[name] = updates
    return result.as_dict()


def check_queries(base: dict[str, str], initial: Snapshot, snapshots: tuple[Snapshot, ...],
                  texts: tuple[str, ...], scenario: str, mode: str) -> dict:
    engine = Engine(mode, initial, trace=True)
    engine.prime_all()
    steps = []
    for index, (snapshot, source) in enumerate(zip(snapshots, texts, strict=True), 1):
        engine.update_database(snapshot)
        before_demand = sum(engine.metrics.evaluated.values())
        answer = engine.get(MAIN)
        expected_sources = sources_at(base, source)
        answers = {name: engine.get("value:" + name) for name in FILES}
        expected = {name: oracle(expected_sources, name) for name in FILES}
        assert answers == expected and answer == expected["main.ts"]
        assert engine.get(UNRELATED) == UNRELATED_VALUE
        metrics = engine.metrics.as_dict()
        assert metrics == expected_metrics(mode, scenario, index)
        expected_step = expected_metrics(mode, scenario, 1)
        for category, events in engine.events.items():
            assert len(events) == len(set(events))
            assert set(events) == {name for name, count in expected_step[category]["by_query"].items() if count}
        steps.append({"update": index, "answers": answers, "oracle_answers": expected,
                      "matches_oracle": True,
                      "evaluations_on_main_demand": sum(engine.metrics.evaluated.values()) - before_demand,
                      **{key: list(value) for key, value in engine.events.items()}})
    assert engine.get(MAIN) == oracle(base)
    check_snapshots(base, initial, snapshots, texts)
    return {"all_cached_numeric_answers_match_independent_text_oracle": True,
            "reversion_passed": True, "counts": engine.metrics.as_dict(), "steps": steps}


def check_cold_warm_and_stale(base: dict[str, str], initial: Snapshot,
                              changed: Snapshot, commented: Snapshot) -> dict:
    cold_warm = {}
    for mode in MODES:
        engine = Engine(mode, initial)
        assert engine.get(MAIN) == oracle(base)
        assert sum(engine.metrics.evaluated.values()) == 6
        assert UNRELATED not in engine.entries
        before = dict(engine.metrics.evaluated)
        assert engine.get(MAIN) == oracle(base)
        assert engine.metrics.evaluated == before
        cold_warm[mode] = {"cold_main_evaluated": 6, "warm_main_evaluated": 0,
                           "unrelated_still_cold_after_main": True}
        assert engine.get(UNRELATED) == UNRELATED_VALUE
        assert engine.metrics.evaluated[UNRELATED] == 1
        assert engine.get(UNRELATED) == UNRELATED_VALUE
        assert engine.metrics.evaluated[UNRELATED] == 1
        cold_warm[mode].update(cold_unrelated_evaluated=1, warm_unrelated_evaluated=0)

    demand = {}
    for mode in MODES:
        engine = Engine(mode, initial)
        engine.get(MAIN)  # Independent query intentionally remains cold.
        engine.metrics = Metrics()
        engine.update_database(changed)
        engine.update_database(commented)  # Two edits, no intervening demand.
        evaluations_before = sum(engine.metrics.evaluated.values())
        assert evaluations_before == (14 if mode == "full_recompute" else 0)
        assert (UNRELATED in engine.entries) == (mode == "full_recompute")
        assert engine.get(MAIN) == oracle(base)
        delta = sum(engine.metrics.evaluated.values()) - evaluations_before
        assert delta == {"full_recompute": 0, "dependency_lazy": 4, "equality_cutoff": 1}[mode]
        demand[mode] = {"updates_without_demand": 2, "evaluated_before_demand": evaluations_before,
                        "evaluated_on_final_main_demand": delta,
                        "independent_query_evaluated": engine.metrics.evaluated[UNRELATED],
                        "counts": engine.metrics.as_dict()}

    broken = Engine("dependency_lazy", initial)
    stale_answer = broken.get(MAIN)
    broken.snapshot = changed
    broken.revision += 1
    broken.input_versions[DB_INPUT] = broken.revision
    # Deliberate negative control: omit dirty marking, leaving a stale cache.
    changed_sources = {name: reconstruct(changed.root(name)) for name in FILES}
    correct = oracle(changed_sources)
    assert correct != stale_answer
    caught = False
    try:
        assert broken.get(MAIN) == correct, "stale-cache negative control"
    except AssertionError:
        caught = True
    assert caught, "The correctness assertion must reject a stale answer"
    return {"cold_warm": cold_warm, "demand_driven": demand,
            "stale_cache_negative_control": {"detected": caught, "stale_answer": stale_answer,
                                             "uncached_oracle_answer": correct}}


def summarize_ns(values: list[int]) -> dict:
    return {"raw_ns": values, "median_ns": statistics.median(values),
            "population_variance_ns2": statistics.pvariance(values),
            "median_ms": statistics.median(values) / 1_000_000,
            "population_variance_ms2": statistics.pvariance(values) / 1_000_000_000_000}


def allocation_sample(operation) -> tuple[dict, object]:
    # No timing is performed with tracing enabled. This is not an allocator-event
    # counter, native memory measurement, RSS, or total allocation measurement.
    gc.collect()
    tracemalloc.start(1)
    baseline, _ = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    try:
        result = operation()
        current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {"baseline_bytes": baseline, "current_bytes": current, "peak_bytes": peak,
            "net_current_bytes": current - baseline, "peak_above_baseline_bytes": peak - baseline}, result


def run_batch(engine: Engine, snapshots: tuple[Snapshot, ...]) -> int:
    # No oracle, assertions, interning, reconstruction, trace lists or disk I/O.
    checksum = 0
    for snapshot in snapshots:
        engine.update_database(snapshot)
        checksum += engine.get(MAIN)
    return checksum


def benchmark_queries(initial: Snapshot, snapshots: tuple[Snapshot, ...],
                      expected_checksum: int, scenario: str) -> dict:
    raw = {mode: [] for mode in MODES}
    checksums = {mode: [] for mode in MODES}
    orders = []
    for iteration in range(ITERATIONS):
        order = MODES[iteration % len(MODES):] + MODES[:iteration % len(MODES)]
        orders.append(list(order))
        for mode in order:
            engine = Engine(mode, initial)
            engine.prime_all()  # Identical fully warm baseline, outside timing.
            gc.collect()
            assert not tracemalloc.is_tracing()
            start = perf_counter_ns()
            checksum = run_batch(engine, snapshots)
            elapsed = perf_counter_ns() - start
            assert checksum == expected_checksum
            assert engine.metrics.as_dict() == expected_metrics(mode, scenario, BATCH_SIZE)
            raw[mode].append(elapsed)
            checksums[mode].append(checksum)
    results = {}
    for mode in MODES:
        samples = []
        for _ in range(ITERATIONS):
            engine = Engine(mode, initial)
            engine.prime_all()
            sample, checksum = allocation_sample(lambda: run_batch(engine, snapshots))
            assert checksum == expected_checksum
            assert engine.metrics.as_dict() == expected_metrics(mode, scenario, BATCH_SIZE)
            samples.append(sample)
        results[mode] = {"timing": summarize_ns(raw[mode]),
                         "batch_checksums": checksums[mode],
                         "counts_per_batch": expected_metrics(mode, scenario, BATCH_SIZE),
                         "python_traced_allocation_proxy": {
                             "separate_untimed_runs": samples,
                             "scope": "query updates and main demand; prebuilt trees and initial warm cache excluded",
                             "total_allocation_count": "NOT EVALUATED"}}
    return {"iteration_mode_orders": orders, "modes": results}


def benchmark_trees(base: dict[str, str], texts: tuple[str, ...]) -> dict:
    timings = []
    interning_counters = []
    for _ in range(ITERATIONS):
        pool = Interner()
        initial = initial_snapshot(pool, base)
        hits, misses = pool.hits, pool.misses
        gc.collect()
        assert not tracemalloc.is_tracing()
        start = perf_counter_ns()
        snapshots = build_updates(pool, initial, texts)
        elapsed = perf_counter_ns() - start
        timings.append(elapsed)
        assert tuple(reconstruct(s.root("database.ts")) for s in snapshots) == texts
        interning_counters.append({"intern_hits": pool.hits - hits, "new_green_nodes": pool.misses - misses})
    samples = []
    for _ in range(ITERATIONS):
        pool = Interner()
        initial = initial_snapshot(pool, base)
        sample, snapshots = allocation_sample(lambda: build_updates(pool, initial, texts))
        assert tuple(reconstruct(s.root("database.ts")) for s in snapshots) == texts
        samples.append(sample)
    return {"timing": summarize_ns(timings), "per_iteration_interning_counters": interning_counters,
            "scope": "whole-database line/token lexing, interning, and persistent snapshot creation; baseline and text generation excluded",
            "python_traced_allocation_proxy": {
                "separate_untimed_runs": samples,
                "scope": "update trees, snapshots and interner growth retained; baseline and prepared strings excluded",
                "total_allocation_count": "NOT EVALUATED"}}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def environment() -> dict:
    clock = get_clock_info("perf_counter")
    return {"python_version": platform.python_version(), "python_full_version": sys.version,
            "python_executable": sys.executable, "implementation": platform.python_implementation(),
            "python_compiler": platform.python_compiler(), "platform": platform.platform(),
            "machine": platform.machine(), "logical_cpu_count": os.cpu_count(),
            "python_hash_seed": os.environ.get("PYTHONHASHSEED", "not set"),
            "gc_enabled": gc.isenabled(), "gc_thresholds": gc.get_threshold(),
            "timer": "time.perf_counter_ns", "clock_implementation": clock.implementation,
            "clock_resolution_seconds": clock.resolution, "clock_monotonic": clock.monotonic,
            "allocation_instrument": "tracemalloc (Python-traced allocation proxy only)",
            "tracemalloc_traceback_limit": 1, "total_allocation_count": "NOT EVALUATED"}


def main() -> None:
    if not __debug__:
        raise RuntimeError("Assertions are mandatory; do not run with -O")
    fixture_dir = ROOT / "semantic-fixtures"
    base = {name: (fixture_dir / name).read_bytes().decode("utf-8") for name in FILES}
    assert BATCH_SIZE >= 200 and ITERATIONS == 5
    assert oracle(base) == 15
    assert set(DB_CLOSURE) == {"shape:database.ts", "value:database.ts", "value:service.ts", MAIN}
    known = {"input:" + name for name in FILES}
    for spec in SPECS:
        assert set(spec.dependencies) <= known
        known.add(spec.name)
    assert SPEC_BY_NAME[UNRELATED].dependencies == ()
    report = {
        "schema_version": 1, "prototype_version": "tiny-semantic-reference-1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": environment(),
        "config": {
            "iterations_per_mode_per_scenario": ITERATIONS, "updates_per_batch": BATCH_SIZE,
            "scenarios": list(SCENARIOS), "modes": list(MODES),
            "demand_per_update": [MAIN], "warmup": "prime all seven queries identically, then reset counters",
            "only_edited_file": "database.ts", "fixture_files": list(FILES),
            "value_workload": "11,12,13,14,15,16,17,10 repeated 32 times",
            "comment_workload": "vary prefix length; insert extra comment line every third non-reversion update; restore baseline every eighth",
            "same_workload": "the exact same prebuilt snapshot tuple is used by every query mode and iteration",
            "timer_boundary": "database revision install, invalidation, query validation/evaluation, counters and checksum only",
            "excluded_from_query_timing": ["fixture I/O", "text generation", "tree lexing/interning",
                                           "initial cache priming", "gc.collect", "correctness assertions",
                                           "oracle", "per-step trace lists", "tracemalloc", "JSON serialization"],
            "full_recompute_policy": "invalidate and eagerly recompute all seven declared queries per update, including unrelated",
            "dependency_lazy_policy": "invalidate database reverse closure; evaluate dirty queries only on demand",
            "equality_cutoff_policy": "same conservative dirty closure; unchanged dependency versions skip query bodies; equal outputs retain changed_at",
            "invalidated_count_definition": "unique graph queries marked dirty per update, including already-dirty/cold queries; summed across updates",
            "evaluated_count_definition": "query body executions, including shape parsing; input reads, cache hits and equality validation are not executions",
            "validation_count_definition": "dirty cached query cleared without executing its body because dependency changed_at values match",
            "population_variance": "statistics.pvariance over five batch durations; not sample variance",
            "allocation_measurement": "five additional untimed tracemalloc runs per mode/scenario and tree phase",
            "total_allocation_count": "NOT EVALUATED",
        },
        "query_graph": {
            "input_nodes": ["input:" + name for name in FILES],
            "queries": [{"id": spec.name, "kind": spec.kind, "dependencies": list(spec.dependencies)} for spec in SPECS],
            "database_reverse_dependency_closure": list(DB_CLOSURE),
            "independent_query": {"id": UNRELATED, "value": UNRELATED_VALUE,
                                  "purpose": "synthetic constant, no fourth file; remains unevaluated in cold lazy demand tests"},
        },
        "source_provenance": {"script_path": str(Path(__file__).resolve()),
                              "script_sha256": sha256(Path(__file__).read_bytes()),
                              "fixtures": {name: {"path": str(fixture_dir / name), "source": source,
                                                  "sha256": sha256(source.encode("utf-8"))}
                                           for name, source in base.items()}},
        "limitations": [
            "Reference prototype only: not a full TypeScript parser, compiler, typechecker, resolver or semantic engine.",
            "Grammar accepts one decimal integer export or one imported numeric export plus an integer, with whitespace and // comments.",
            "Static acyclic graph and fixed imports/exports; only database is updated. No dynamic dependency discovery or cycles.",
            "Equality cutoff mimics a Salsa-style mechanism; it does not use Salsa or reproduce its complete algorithm.",
            "Comment-only equality is tested; function-body-only edits are not supported or measured.",
            "Whole database text is re-lexed and interned per update; persistent reuse is structural sharing, not incremental parsing.",
            "The strong interner retains all unique nodes for the batch; no eviction or long-running memory bound is demonstrated.",
            "Red offsets/columns count Python Unicode code points, not bytes or TypeScript UTF-16 positions; fixtures use ASCII/LF.",
            "Tiny three-file synthetic workload, instrumented counters, and five local samples cannot establish production scalability or universal speedups.",
            "Full recomputation intentionally evaluates all declared queries, including unrelated, unlike the demand-only modes.",
            "tracemalloc reports Python-traced current/peak live bytes only, not native/RSS memory, allocation traffic or total allocation counts.",
        ],
        "scenarios": {},
    }
    prepared = {}
    for scenario in SCENARIOS:
        texts = workload(base, scenario)
        pool = Interner()
        initial = initial_snapshot(pool, base)
        snapshots = build_updates(pool, initial, texts)
        expected_answers = [oracle(sources_at(base, text)) for text in texts]
        expected_numeric = [15 + step % 8 if scenario == "value_change" else 15
                            for step in range(1, BATCH_SIZE + 1)]
        assert expected_answers == expected_numeric
        trees = check_trees(base, initial, snapshots, texts, scenario)
        queries = {mode: check_queries(base, initial, snapshots, texts, scenario, mode) for mode in MODES}
        prepared[scenario] = (initial, snapshots, texts, sum(expected_answers))
        report["scenarios"][scenario] = {
            "database_sources": list(texts),
            "workload_sha256": sha256(json.dumps(texts, ensure_ascii=True).encode("utf-8")),
            "expected_main_answers": expected_answers, "expected_batch_checksum": sum(expected_answers),
            "trees": trees, "query_correctness": queries,
        }
    # Use one interner for the cross-scenario cold/demand assertions as well.
    pool = Interner()
    initial = initial_snapshot(pool, base)
    changed = initial.with_database(pool.parse(prepared["value_change"][2][0]))
    commented = initial.with_database(pool.parse(prepared["comment_only"][2][0]))
    report["executable_assertions"] = check_cold_warm_and_stale(base, initial, changed, commented)
    for scenario in SCENARIOS:
        initial, snapshots, texts, expected_checksum = prepared[scenario]
        report["scenarios"][scenario]["query_benchmark"] = benchmark_queries(
            initial, snapshots, expected_checksum, scenario)
        report["scenarios"][scenario]["tree_interning_benchmark"] = benchmark_trees(base, texts)
        # Re-check retained historical snapshots after all query and timing runs.
        check_snapshots(base, initial, snapshots, texts)
    for name, source in base.items():
        assert (fixture_dir / name).read_bytes() == source.encode("utf-8")
    report["all_assertions_passed"] = True
    output = ROOT / "raw" / "semantic.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"PASS: Python {platform.python_version()}; {ITERATIONS} iterations x {BATCH_SIZE} updates per mode/scenario.")
    print("Query timing excludes correctness checks, tree interning and allocation tracing.")
    print("Scenario / mode: median ms; population variance ms^2; invalidated/evaluated per batch")
    for scenario in SCENARIOS:
        result = report["scenarios"][scenario]
        for mode in MODES:
            measurement = result["query_benchmark"]["modes"][mode]
            timing, counts = measurement["timing"], measurement["counts_per_batch"]
            print(f"{scenario} / {mode}: {timing['median_ms']:.4f}; "
                  f"{timing['population_variance_ms2']:.6f}; "
                  f"{counts['invalidated']['total']}/{counts['evaluated']['total']}")
        tree = result["tree_interning_benchmark"]["timing"]
        print(f"  Tree lexing/interning separately: median {tree['median_ms']:.4f} ms; "
              f"population variance {tree['population_variance_ms2']:.6f} ms^2.")
        print(f"  Adjacent database snapshots share {result['trees']['database_reused_unique_range']} unique green nodes (min/max).")
    print("Assertions passed: independent uncached oracle, stale-cache negative control, reversion,")
    print("cold/warm queries, undemanded laziness, immutable historical snapshots, lossless trees, moved red positions.")
    print("Memory: tracemalloc Python-traced allocation proxy only; total allocation count NOT EVALUATED.")
    print("Limitations: fixed tiny numeric grammar/graph, not full TypeScript, not real Salsa; whole-file lexing and strong interning.")
    print(f"Raw arrays, per-query traces, sources, environment and configuration: {output}")


if __name__ == "__main__":
    main()
