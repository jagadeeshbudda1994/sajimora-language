"""Bounded reference-library probes, not full-language or incremental parsers."""

import argparse
import contextlib
import gc
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import re
import statistics
import sys
import time
import traceback
import tracemalloc

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parent.parent
ENVIRONMENT_PATH = HERE / "environment.json"
ENVIRONMENT_TEXT = ENVIRONMENT_PATH.read_text(encoding="utf-8")
ENVIRONMENT = json.loads(ENVIRONMENT_TEXT)
DEPENDENCY_PATH = Path(ENVIRONMENT["dependency_root"]) / "python"
sys.path.insert(0, str(DEPENDENCY_PATH))

import click
import parglare
import parsimonious
import psutil
import regex
from parglare import GLRParser, Grammar as LRGrammar, LALR, Parser
from parglare.exceptions import SRConflicts, SyntaxError as LRSyntaxError
from parsimonious.exceptions import ParseError
from parsimonious.grammar import Grammar as PEGGrammar

OUTPUT = HERE / "raw" / "grammar-probes.json"
TRIALS = 5
BATCH = 100
WARMUP = 2
MEMORY_BATCH = 1  # One complete corpus, separately from timing; five samples.
CANDIDATES = ("parglare_lr", "parglare_glr", "parsimonious_peg")
GRAMMAR_OPTIONS = {
    "ignore_case": False,
    "re_flags": re.MULTILINE,
    "debug": False,
    "debug_parse": False,
    "debug_colors": False,
}
PARSER_OPTIONS = {
    "tables": LALR,
    "ws": " \t\r\n",
    "consume_input": True,
    "build_tree": True,
    "call_actions_during_tree_build": False,
    "prefer_shifts": False,
    "prefer_shifts_over_empty": False,
    "lexical_disambiguation": True,
    "error_recovery": False,
    "dynamic_filter": None,
    "custom_token_recognition": None,
    "actions": None,
    "return_position": False,
    "debug": False,
    "debug_trace": False,
    "debug_colors": False,
    "debug_layout": False,
    "force_load_table": False,
    "table_cache": False,
}

ARITHMETIC_LR = r'''
E: E "+" T | T;
T: T "*" F | F;
F: "(" E ")" | number | identifier;
terminals
number: /[0-9]+/;
identifier: /[A-Za-z_][A-Za-z0-9_]*/;
'''
ARITHMETIC_PEG = r'''
start = ws expr ws
expr = term add_tail*
add_tail = ws "+" ws term
term = factor mul_tail*
mul_tail = ws "*" ws factor
factor = number / identifier / group
group = "(" ws expr ws ")"
number = ~r"[0-9]+"
identifier = ~r"[A-Za-z_][A-Za-z0-9_]*"
ws = ~r"[ \t\r\n]*"
'''
AMBIGUOUS_LR = r'''
E: E "+" E | number;
terminals
number: /[0-9]+/;
'''
# This deliberately SELECTS a right-associated interpretation of the same
# strings. It is not an ambiguity-preserving translation of the CFG.
ORDERED_SUM_PEG = r'''
start = ws expr ws
expr = sum / number
sum = number ws "+" ws expr
number = ~r"[0-9]+"
ws = ~r"[ \t\r\n]*"
'''
CHOICE_SHORT_FIRST = 'start = ("a" / "ab") "c"\n'
CHOICE_LONG_FIRST = 'start = ("ab" / "a") "c"\n'


def number(value):
    return ("integer", value)


def name(value):
    return ("identifier", value)


def add(left, right):
    return ("+", left, right)


def multiply(left, right):
    return ("*", left, right)


# Each tree and value below is manually specified, not obtained from a parser,
# Python eval(), or a second arithmetic parser. Parentheses disappear in ASTs.
N, I, A, M = number, name, add, multiply
BINDINGS = {"x": 2, "y": 3, "z": 4, "alpha_1": 5, "_v2": 6, "a0": 7}
VALID = [
    ("0", N(0), 0),
    ("42", N(42), 42),
    ("x", I("x"), 2),
    ("alpha_1", I("alpha_1"), 5),
    ("x+y", A(I("x"), I("y")), 5),
    ("2+3*4", A(N(2), M(N(3), N(4))), 14),
    ("2*3+4", A(M(N(2), N(3)), N(4)), 10),
    ("(2+3)*4", M(A(N(2), N(3)), N(4)), 20),
    ("2*(3+4)", M(N(2), A(N(3), N(4))), 14),
    ("1+2+3+4", A(A(A(N(1), N(2)), N(3)), N(4)), 10),
    ("2*3*4", M(M(N(2), N(3)), N(4)), 24),
    ("x+y*z", A(I("x"), M(I("y"), I("z"))), 14),
    ("(x+y)*z", M(A(I("x"), I("y")), I("z")), 20),
    ("x*(y+z)", M(I("x"), A(I("y"), I("z"))), 14),
    ("((1))", N(1), 1),
    ("(((x+2)*(y+3)))", M(A(I("x"), N(2)), A(I("y"), N(3))), 24),
    ("1+(2*(3+(4*5)))", A(N(1), M(N(2), A(N(3), M(N(4), N(5))))), 47),
    ("((1+2)*(3+4))+5", A(M(A(N(1), N(2)), A(N(3), N(4))), N(5)), 26),
    ("  x + 12 * ( y + 1 )  ", A(I("x"), M(N(12), A(I("y"), N(1)))), 50),
    ("\t(alpha_1 + 10)\n* (x+3)\r\n", M(A(I("alpha_1"), N(10)), A(I("x"), N(3))), 75),
    ("0007+3*02", A(N(7), M(N(3), N(2))), 13),
    ("_v2*(x+0)+z", A(M(I("_v2"), A(I("x"), N(0))), I("z")), 16),
    ("((((((2+3))))))*4", M(A(N(2), N(3)), N(4)), 20),
    ("a0+alpha_1*(_v2+2)*(z+1)",
     A(I("a0"), M(M(I("alpha_1"), A(I("_v2"), N(2))), A(I("z"), N(1)))), 207),
]
INVALID = [
    ("", "empty input"),
    ("1+", "missing right operand"),
    ("(1+2", "unclosed parenthesis"),
    ("x**2", "doubled operator"),
    ("1 2", "adjacent integers; must not accept a prefix"),
    ("1+2)", "trailing unmatched parenthesis; must consume whole input"),
]
INPUTS = tuple(row[0] for row in VALID) + tuple(row[0] for row in INVALID)
AMBIGUITY_CASES = [
    ("1+2+3", 2, 6, A(N(1), A(N(2), N(3)))),
    ("1+2+3+4", 5, 10, A(N(1), A(N(2), A(N(3), N(4))))),
    ("1+2+3+4+5", 14, 15, A(N(1), A(N(2), A(N(3), A(N(4), N(5)))))),
]


def evaluate(ast):
    tag = ast[0]
    if tag == "integer":
        return ast[1]
    if tag == "identifier":
        return BINDINGS[ast[1]]
    left, right = evaluate(ast[1]), evaluate(ast[2])
    if tag == "+":
        return left + right
    assert tag == "*", ast
    return left * right


def lr_ast(node):
    if node.is_term():
        if node.symbol.name == "number":
            return N(int(node.value))
        assert node.symbol.name == "identifier", node.symbol.name
        return I(node.value)
    children = node.children
    if len(children) == 1:
        return lr_ast(children[0])
    assert len(children) == 3, node
    if node.symbol.name == "F":
        return lr_ast(children[1])
    op = children[1].value
    assert op in ("+", "*"), op
    return (op, lr_ast(children[0]), lr_ast(children[2]))


def peg_ast(node):
    rule, children = node.expr_name, node.children
    if rule == "number":
        return N(int(node.text))
    if rule == "identifier":
        return I(node.text)
    if rule == "start":
        return peg_ast(children[1])
    if rule == "group":
        return peg_ast(children[2])
    if rule == "factor" or (rule == "expr" and len(children) == 1):
        return peg_ast(children[0])
    if rule == "sum":
        return A(peg_ast(children[0]), peg_ast(children[4]))
    assert rule in ("expr", "term"), rule
    result = peg_ast(children[0])
    for tail in children[1].children:
        result = ("+" if rule == "expr" else "*", result, peg_ast(tail.children[3]))
    return result


def summary(values, unit):
    return {
        "unit": unit,
        "samples": values,
        "median": statistics.median(values),
        "population_variance": statistics.pvariance(values),
        "variance_unit": unit + " squared",
    }


def trial_order(names, trial):
    return list(names if trial % 2 == 0 else tuple(reversed(names)))


def error_record(error):
    return {"class": type(error).__module__ + "." + type(error).__name__,
            "message": str(error)}


def table_record(parser):
    table = parser.table
    signature = []
    for state in table.states:
        signature.append({
            "state": state.state_id,
            "actions": [
                [symbol.name, [[action.action,
                                action.state.state_id if action.state is not None else None,
                                action.prod.prod_id if action.prod is not None else None]
                               for action in actions]]
                for symbol, actions in state.actions.items()
            ],
            "gotos": [[symbol.name, target.state_id]
                      for symbol, target in state.gotos.items()],
        })
    return {"states": len(table.states), "shift_reduce_conflicts": len(table.sr_conflicts),
            "reduce_reduce_conflicts": len(table.rr_conflicts),
            "actions_and_gotos_sha256": hashlib.sha256(
                json.dumps(signature, sort_keys=True).encode("utf-8")).hexdigest()}


def dependencies():
    installed = {d.metadata["Name"].lower(): d.version
                 for d in importlib.metadata.distributions(path=[str(DEPENDENCY_PATH)])}
    expected = {"parglare": "0.22.0", "parsimonious": "0.11.0"}
    modules = {"parglare": parglare, "parsimonious": parsimonious,
               "psutil": psutil, "regex": regex, "click": click}
    records = {}
    for label, module in modules.items():
        path = Path(module.__file__).resolve()
        assert path.is_relative_to(DEPENDENCY_PATH.resolve()), (label, path)
        version = installed[label]
        if label in expected:
            assert version == expected[label], (label, version, expected[label])
        records[label] = {"version": version, "module_path": str(path)}
    return records


def source_evidence():
    specs = [
        ("parglare/parser.py", "Parser.__init__: tables=LALR selects LR_1 itemsets, not SLR's LR_0."),
        ("parglare/tables/__init__.py",
         "create_table/merge_states: LR(1) closure; merge equal LR(0) kernels when the "
         "merge check permits it (reject newly introduced reduce/reduce conflicts); "
         "propagate follow/lookahead sets to a fixed point. This is parglare's "
         "LALR-labelled construction, not a claim of IELR."),
        ("parglare/glr.py", "GLRParser describes itself as Tomita-style GLR; no RNGLR claim."),
        ("parglare/exceptions.py",
         "Observed empty-input failure: get_line_col_at_position, EOF branch, indexes "
         "lines[-1] after ''.splitlines(keepends=True) returns []. Syntax error construction "
         "therefore raises IndexError in both LR and GLR. Dependency is not patched."),
        ("parsimonious/expressions.py",
         "Expression.match creates a fresh per-call cache; match_core memoizes by "
         "expression identity and input position. Expression.parse checks full consumption."),
    ]
    return [{"path": str(DEPENDENCY_PATH / path), "finding": finding,
             "sha256": hashlib.sha256((DEPENDENCY_PATH / path).read_bytes()).hexdigest()}
            for path, finding in specs]


def arithmetic_self_tests(parsers):
    assert 20 <= len(VALID) <= 25 and len(INVALID) == 6
    assert len(set(INPUTS)) == len(INPUTS)
    assert max(map(len, INPUTS)) <= 100
    assert summary([1, 2, 3, 4, 5], "test")["population_variance"] == 2
    assert summary([1, 2, 3, 4, 5], "test")["median"] == 3
    assert trial_order(CANDIDATES, 1) == list(reversed(CANDIDATES))
    assert parsers["parglare_lr"].grammar is parsers["parglare_glr"].grammar
    assert table_record(parsers["parglare_lr"]) == table_record(parsers["parglare_glr"])
    assert not parsers["parglare_lr"].table.sr_conflicts
    assert not parsers["parglare_lr"].table.rr_conflicts
    results = {}
    for candidate, parser in parsers.items():
        rows = []
        for index, (text, expected_ast, expected_value) in enumerate(VALID):
            assert evaluate(expected_ast) == expected_value, text
            native = parser.parse(text)
            solutions = None
            if candidate == "parglare_glr":
                solutions = native.solutions
                assert solutions == 1, (text, solutions)
                ast = lr_ast(native.get_tree(0))
            elif candidate == "parglare_lr":
                ast = lr_ast(native)
            else:
                assert native.end == len(text), text
                ast = peg_ast(native)
            assert ast == expected_ast, (candidate, text, ast, expected_ast)
            actual_value = evaluate(ast)
            assert actual_value == expected_value, (candidate, text, actual_value)
            rows.append({"id": f"valid-{index + 1:02d}", "text": text, "accepted": True,
                         "ast": ast, "value": actual_value, "glr_solutions": solutions})
        error_class = ParseError if candidate == "parsimonious_peg" else LRSyntaxError
        for index, (text, reason) in enumerate(INVALID):
            try:
                parser.parse(text)
            except error_class as error:
                rows.append({"id": f"invalid-{index + 1:02d}", "text": text,
                             "accepted": False, "outcome": "SYNTAX REJECTION",
                             "expected_rejection": reason, "error": error_record(error)})
            except IndexError as error:
                # Preserve the actual library defect, not a successful rejection.
                # Anything other than this reproduced empty-input bug fails fast.
                assert candidate in CANDIDATES[:2] and text == "", (candidate, text)
                assert str(error) == "list index out of range", str(error)
                rows.append({"id": f"invalid-{index + 1:02d}", "text": text,
                             "accepted": None, "outcome": "REFERENCE TOOL CRASH",
                             "expected_rejection": reason, "error": error_record(error),
                             "traceback": traceback.format_exc(),
                             "explanation": "Empty-input syntax-error formatting indexes an empty "
                                            "lines list in parglare.exceptions.get_line_col_at_position. "
                                            "This is NOT counted as a normal syntax rejection."})
            else:
                raise AssertionError((candidate, "accepted invalid whole input", text))
        results[candidate] = rows
    return results


def integer_leaves(ast):
    if ast[0] == "integer":
        return [ast[1]]
    return integer_leaves(ast[1]) + integer_leaves(ast[2])


def ambiguity_self_tests():
    grammar = LRGrammar.from_string(AMBIGUOUS_LR, **GRAMMAR_OPTIONS)
    diagnostic = io.StringIO()
    with contextlib.redirect_stdout(diagnostic), contextlib.redirect_stderr(diagnostic):
        try:
            Parser(grammar, **PARSER_OPTIONS)
        except SRConflicts as error:
            lr_result = {
                "status": "EXPECTED CONSTRUCTION FAILURE",
                "error": error_record(error),
                "conflict_count": len(error.conflicts),
                "conflicts": [str(conflict) for conflict in error.conflicts],
                "parse_status": "NOT RUN: unresolved shift/reduce conflict",
            }
            assert len(error.conflicts) == 1
        else:
            raise AssertionError("Ambiguous LR construction silently resolved the conflict")
    lr_result["construction_diagnostic"] = diagnostic.getvalue()
    glr = GLRParser(grammar, **PARSER_OPTIONS)
    assert len(glr.table.sr_conflicts) == 1
    peg = PEGGrammar(ORDERED_SUM_PEG)
    rows = []
    for text, expected_count, expected_value, expected_peg_ast in AMBIGUITY_CASES:
        forest = glr.parse(text)
        assert forest.solutions == expected_count, (text, forest.solutions)
        trees = [lr_ast(tree) for tree in forest]
        distinct = {json.dumps(tree) for tree in trees}
        assert len(trees) == len(distinct) == expected_count
        values = [evaluate(tree) for tree in trees]
        assert values == [expected_value] * expected_count
        expected_leaves = list(range(1, text.count("+") + 2))
        assert all(integer_leaves(tree) == expected_leaves for tree in trees)
        selected = peg_ast(peg.parse(text))
        assert selected == expected_peg_ast and selected in trees
        rows.append({"text": text, "expected_catalan_count": expected_count,
                     "expected_value": expected_value, "glr_solutions": forest.solutions,
                     "glr_enumerated_distinct_trees": len(distinct), "glr_asts": trees,
                     "glr_values": values, "peg_selected_ast": selected,
                     "peg_expected_ast": expected_peg_ast,
                     "peg_value": evaluate(selected), "peg_selected_tree_count": 1})
    return {
        "status": "PASS", "lr": lr_result, "glr_table": table_record(glr), "cases": rows,
        "shared_lr_glr_grammar": True,
        "peg_interpretation": "Ordered choice selects ONE right-associated tree; "
                              "not general ambiguity support or forest enumeration.",
        "timing": "NOT EVALUATED: functional ambiguity probe only",
    }


def ordered_choice_self_tests():
    results = []
    for label, grammar_text, accepted in (
        ("short_first", CHOICE_SHORT_FIRST, False),
        ("long_first", CHOICE_LONG_FIRST, True),
    ):
        parser = PEGGrammar(grammar_text)
        try:
            node = parser.parse("abc")
        except ParseError as error:
            assert not accepted, label
            result = {"accepted": False, "error": error_record(error)}
        else:
            assert accepted and node.end == 3, label
            result = {"accepted": True, "consumed_characters": node.end}
        results.append({"order": label, "grammar": grammar_text, "text": "abc",
                        "expected_acceptance": accepted, **result})
    return {"status": "PASS", "cases": results,
            "explanation": "A successful 'a' choice is not reopened when the following "
                           "'c' fails. Reversing the choices accepts the whole input 'abc'."}


def run_batch(parser, error_class, repetitions, inputs=INPUTS):
    accepted = rejected = crashed = 0
    for _ in range(repetitions):
        for text in inputs:
            try:
                parser.parse(text)
            except error_class:
                rejected += 1
            except IndexError as error:
                if text != "" or error_class is not LRSyntaxError or str(error) != "list index out of range":
                    raise
                crashed += 1
            else:
                accepted += 1
    return accepted, rejected, crashed


def check_batch(counts, repetitions, profile):
    assert counts == tuple(count * repetitions for count in profile), (counts, profile)


def working_set(process):
    try:
        memory = process.memory_info()
    except (psutil.Error, OSError) as error:
        return {"status": "UNAVAILABLE", "error": error_record(error)}
    peak = getattr(memory, "peak_wset", None)
    return {"current_working_set_or_rss_bytes": memory.rss,
            "os_process_lifetime_peak_working_set_bytes": peak,
            "peak_status": "AVAILABLE" if peak is not None else "UNAVAILABLE",
            "peak_source": "psutil.Process.memory_info().peak_wset" if peak is not None else None}


def benchmark(parsers, arithmetic_results):
    profiles = {
        key: (len(VALID), sum(row.get("outcome") == "SYNTAX REJECTION" for row in rows),
              sum(row.get("outcome") == "REFERENCE TOOL CRASH" for row in rows))
        for key, rows in arithmetic_results.items()
    }
    observed_outcomes = {key: [] for key in CANDIDATES}
    shared_grammar = parsers["parglare_lr"].grammar
    factories = {
        "parglare_shared_grammar": lambda: LRGrammar.from_string(ARITHMETIC_LR, **GRAMMAR_OPTIONS),
        "parglare_lr_table_and_parser": lambda: Parser(shared_grammar, **PARSER_OPTIONS),
        "parglare_glr_table_and_parser": lambda: GLRParser(shared_grammar, **PARSER_OPTIONS),
        "parsimonious_grammar_and_parser": lambda: PEGGrammar(ARITHMETIC_PEG),
    }
    construction = {key: [] for key in factories}
    parse_samples = {key: [] for key in CANDIDATES}
    valid_parse_samples = {key: [] for key in CANDIDATES}
    trace_samples = {key: [] for key in CANDIDATES}
    construction_orders, parse_orders, memory_orders = [], [], []
    process = psutil.Process()
    process_memory = [{"phase": "before_benchmarks", **working_set(process)}]
    assert not tracemalloc.is_tracing()
    for trial in range(TRIALS):
        order = trial_order(tuple(factories), trial)
        construction_orders.append(order)
        for key in order:
            factory = factories[key]
            for _ in range(WARMUP):
                factory()
            gc.collect()
            start = time.perf_counter_ns()
            for _ in range(BATCH):
                factory()
            construction[key].append(time.perf_counter_ns() - start)
    valid_inputs = tuple(row[0] for row in VALID)
    for trial in range(TRIALS):
        for key in trial_order(CANDIDATES, trial):
            parser = parsers[key]
            error_class = ParseError if key == "parsimonious_peg" else LRSyntaxError
            check_batch(run_batch(parser, error_class, WARMUP, valid_inputs), WARMUP, (len(VALID), 0, 0))
            gc.collect()
            start = time.perf_counter_ns()
            counts = run_batch(parser, error_class, BATCH, valid_inputs)
            elapsed = time.perf_counter_ns() - start
            check_batch(counts, BATCH, (len(VALID), 0, 0))
            valid_parse_samples[key].append(elapsed)
    for trial in range(TRIALS):
        order = trial_order(CANDIDATES, trial)
        parse_orders.append(order)
        for key in order:
            parser = parsers[key]
            error_class = ParseError if key == "parsimonious_peg" else LRSyntaxError
            check_batch(run_batch(parser, error_class, WARMUP), WARMUP, profiles[key])
            gc.collect()
            start = time.perf_counter_ns()
            counts = run_batch(parser, error_class, BATCH)
            elapsed = time.perf_counter_ns() - start
            check_batch(counts, BATCH, profiles[key])
            observed_outcomes[key].append(dict(zip(
                ("accepted", "syntax_rejections", "reference_tool_crashes"), counts)))
            parse_samples[key].append(elapsed)
    # No tracing overlaps either of the timing phases.
    for trial in range(TRIALS):
        order = trial_order(CANDIDATES, trial)
        memory_orders.append(order)
        for key in order:
            parser = parsers[key]
            error_class = ParseError if key == "parsimonious_peg" else LRSyntaxError
            check_batch(run_batch(parser, error_class, WARMUP), WARMUP, profiles[key])
            gc.collect()
            before = working_set(process)
            tracemalloc.start(1)
            baseline, _ = tracemalloc.get_traced_memory()
            tracemalloc.reset_peak()
            try:
                counts = run_batch(parser, error_class, MEMORY_BATCH)
                current, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            check_batch(counts, MEMORY_BATCH, profiles[key])
            trace_samples[key].append({"trial": trial + 1, "baseline_bytes": baseline,
                                       "current_bytes": current, "peak_bytes": peak,
                                       "peak_above_baseline_bytes": peak - baseline})
            process_memory.append({"phase": "separate_traced_parse_memory",
                                   "candidate_active": key, "trial": trial + 1,
                                   "before": before, "after": working_set(process)})
    process_memory.append({"phase": "after_benchmarks", **working_set(process)})
    return {
        "construction_trial_orders": construction_orders,
        "parse_trial_orders": parse_orders,
        "memory_trial_orders": memory_orders,
        "construction": {
            key: {"batch_elapsed": summary(samples, "ns"),
                  "per_construction": summary([value / BATCH for value in samples], "ns")}
            for key, samples in construction.items()
        },
        "parse": {
            key: {"batch_elapsed": summary(samples, "ns"),
                  "per_corpus": summary([value / BATCH for value in samples], "ns"),
                  "per_input": summary([value / (BATCH * len(INPUTS)) for value in samples], "ns"),
                  "accepted_per_trial": profiles[key][0] * BATCH,
                  "syntax_rejections_per_trial": profiles[key][1] * BATCH,
                  "reference_tool_crashes_per_trial": profiles[key][2] * BATCH,
                  "observed_trial_outcomes": observed_outcomes[key]}
            for key, samples in parse_samples.items()
        },
        "valid_only_parse": {
            key: {"batch_elapsed": summary(samples, "ns"),
                  "per_corpus": summary([value / BATCH for value in samples], "ns"),
                  "parse_calls_per_trial": BATCH * len(VALID),
                  "all_valid_accepted": True,
                  "scope": "Identical 24 valid inputs; five trials, 100 repetitions, same native parse boundaries and alternating order; no rejected/crashed inputs. All six invalid inputs remain in the separate diagnostic lane."}
            for key, samples in valid_parse_samples.items()
        },
        "python_traced_memory_proxy": {
            key: {"peak_above_baseline": summary(
                [row["peak_above_baseline_bytes"] for row in samples], "bytes"), "trials": samples}
            for key, samples in trace_samples.items()
        },
        "shared_process_working_set_observations_not_candidate_ranking": process_memory,
    }


def main():
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("--self-test", action="store_true",
                           help="validate probes and exit without writing results")
    options = arguments.parse_args()
    if not __debug__:
        raise RuntimeError("Do not run with -O: this harness requires its assertions")
    gc.enable()
    versions = dependencies()
    shared_grammar = LRGrammar.from_string(ARITHMETIC_LR, **GRAMMAR_OPTIONS)
    parsers = {"parglare_lr": Parser(shared_grammar, **PARSER_OPTIONS),
               "parglare_glr": GLRParser(shared_grammar, **PARSER_OPTIONS),
               "parsimonious_peg": PEGGrammar(ARITHMETIC_PEG)}
    arithmetic = arithmetic_self_tests(parsers)
    ambiguity = ambiguity_self_tests()
    choice = ordered_choice_self_tests()
    tool_failures = [{"candidate": key, **row} for key, rows in arithmetic.items()
                     for row in rows if row.get("outcome") == "REFERENCE TOOL CRASH"]
    print(f"Harness checks PASS: 24 valid AST/value cases per candidate; LR conflict; "
          f"GLR 2/5/14; PEG association/choice. Reference tool failures: {len(tool_failures)} "
          f"(recorded separately from normal syntax rejection).")
    if options.self_test:
        return
    results = benchmark(parsers, arithmetic)
    # Validate both the reported schema and the reused parser instances after timing.
    post_arithmetic = arithmetic_self_tests(parsers)
    assert [[row.get("outcome") for row in rows] for rows in arithmetic.values()] == [
        [row.get("outcome") for row in rows] for rows in post_arithmetic.values()]
    for section in ("construction", "parse"):
        for row in results[section].values():
            assert len(row["batch_elapsed"]["samples"]) == TRIALS
    for row in results["python_traced_memory_proxy"].values():
        assert len(row["peak_above_baseline"]["samples"]) == TRIALS
    not_evaluated = {"status": "NOT EVALUATED",
                     "reason": "No incremental API or edit/reuse adapter is exercised; "
                               "no full reparse is called incremental.",
                     "edit_latency": "NOT EVALUATED", "subtree_reuse": "NOT EVALUATED",
                     "incremental_correctness": "NOT EVALUATED"}
    payload = {
        "schema_version": 1,
        "status": "COMPLETED WITH REFERENCE TOOL FAILURES" if tool_failures else "PASS",
        "scope": "CONTROLLED REFERENCE TOOL PROBES ONLY: tiny arithmetic, not full-language parsers",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "script": {"path": str(Path(__file__).resolve()),
                   "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "environment": {"configuration_path": str(ENVIRONMENT_PATH),
                        "configuration_text": ENVIRONMENT_TEXT,
                        "python_dependency_path": str(DEPENDENCY_PATH),
                        "versions": versions, "python": sys.version,
                        "python_executable": sys.executable, "platform": platform.platform(),
                        "processor": platform.processor(), "logical_cpus": os.cpu_count(),
                        "gc_enabled": gc.isenabled(), "gc_thresholds": gc.get_threshold()},
        "grammars": {"arithmetic_lr_and_glr": ARITHMETIC_LR,
                     "arithmetic_peg": ARITHMETIC_PEG, "ambiguous_lr_and_glr": AMBIGUOUS_LR,
                     "ordered_sum_peg": ORDERED_SUM_PEG,
                     "ordered_choice_short_first": CHOICE_SHORT_FIRST,
                     "ordered_choice_long_first": CHOICE_LONG_FIRST},
        "configurations": {
            "parglare_grammar_options": GRAMMAR_OPTIONS,
            "parglare_lr_and_glr_identical_options": PARSER_OPTIONS,
            "parglare_tables_constant": {"name": "LALR", "value": LALR},
            "same_arithmetic_grammar_instance": parsers["parglare_lr"].grammar is parsers["parglare_glr"].grammar,
            "separate_tables_equal_in_content": table_record(parsers["parglare_lr"]) == table_record(parsers["parglare_glr"]),
            "table_cache": "disabled; grammars constructed from strings, no grammar files or persisted tables",
            "parsimonious": {"constructor": "Grammar(grammar_text)", "method": "Grammar.parse(text)",
                             "start_rule": "start", "whole_input": True,
                             "packrat_cache": "fresh expression/position memoization per parse call; no edit reuse"},
            "precedence": "E -> E+T | T; T -> T*F | F. Multiplication binds tighter; "
                          "both operators associate left. PEG repetitions are folded left outside timing.",
            "lexical_language": "ASCII identifiers [A-Za-z_][A-Za-z0-9_]*; integers [0-9]+ "
                                "including leading zeroes; whitespace space/tab/CR/LF; parentheses/+/*. "
                                "No unary signs, comments, other operators, or recovery.",
            "implementation_evidence": source_evidence(),
        },
        "workload": {
            "valid_count": len(VALID), "invalid_count": len(INVALID), "total_count": len(INPUTS),
            "maximum_characters": max(map(len, INPUTS)),
            "maximum_parenthesis_depth": max(
                max([0] + [text[:i].count("(") - text[:i].count(")")
                           for i in range(1, len(text) + 1)]) for text, _, _ in VALID),
            "bindings": BINDINGS,
            "valid": [{"id": f"valid-{index + 1:02d}", "text": text,
                       "expected_ast": ast, "expected_value": value}
                      for index, (text, ast, value) in enumerate(VALID)],
            "invalid": [{"id": f"invalid-{index + 1:02d}", "text": text, "reason": reason}
                        for index, (text, reason) in enumerate(INVALID)],
            "exact_parse_batch_input_order": list(INPUTS),
        },
        "methodology": {
            "trials": TRIALS, "batch_repetitions": BATCH,
            "parse_calls_per_candidate_per_trial": BATCH * len(INPUTS),
            "warmup_before_each_sample": {"construction_calls": WARMUP, "complete_corpora": WARMUP},
            "trial_order": "Forward/reverse alternation, paired by trial. Five is odd: residual "
                           "order bias remains; this reduces but does not eliminate it.",
            "timer": "time.perf_counter_ns", "timer_resolution_seconds": time.get_clock_info("perf_counter").resolution,
            "statistics": "Arrays in trial order, median and population variance (divide by N, not N-1).",
            "parse_timing_boundary": "Warm whole-input native parse calls over identical 24 valid + 6 invalid "
                                     "texts in the same order. Includes loop/counters, tree/forest creation, "
                                     "recognition, exceptions (including library diagnostic construction), "
                                     "the recorded parglare empty-input crash path and ordinary GC. Excludes "
                                     "construction, AST conversion/evaluation, GLR tree enumeration, harness "
                                     "error serialization, I/O, process startup and allocation tracing. "
                                     "Mixed outcomes mean these are NOT equivalent successful-rejection "
                                     "costs and must not be interpreted as a speed ranking.",
            "native_results": {"parglare_lr": "concrete parse tree", "parglare_glr": "packed parse forest",
                               "parsimonious_peg": "concrete parse tree"},
            "construction_boundary": "Separate warmed batches: shared parglare grammar text compilation once "
                                     "as its own series; LR and GLR parser/table construction from the SAME "
                                     "prebuilt Grammar instance as distinct series. PEG Grammar construction "
                                     "includes expression compilation and ready-to-use parser, no LR table. "
                                     "No disk caches. Normal object teardown and GC remain included; no combined "
                                     "construction ranking and no parse calls in construction timers.",
            "memory_boundary": "Separate untimed tracemalloc phase: five samples of ONE identical full corpus "
                                "per candidate, 1-frame tracing, GC before each sample. Parsers and grammar "
                                "already exist. Reports traced peak bytes above starting traced bytes, not "
                                "total allocated bytes or allocation-event counts. C/native allocations are "
                                "incompletely covered; this is only a Python traced peak allocation proxy.",
            "memory_batch_repetitions": MEMORY_BATCH,
            "os_memory_limitations": "OS peak_wset is an available process-lifetime high-water mark, not "
                                     "resettable for each sample. ALL candidates, imports, self-tests, GC and "
                                     "tracing share this process. Current RSS/working set is only a snapshot. "
                                     "These observations are NOT a fair per-candidate RSS ranking and are not "
                                     "used to compute one. Missing OS peaks remain null, never substituted "
                                     "with sampled current RSS.",
            "external_comparison": "Do NOT compare these probe timings with the full-language "
                                   "Tree-sitter/Lezer harness: different grammars, workloads, outputs and scope.",
        },
        "self_tests": {"harness_status": "PASS", "reference_tool_status": "FAILURES RECORDED" if tool_failures else "PASS",
                       "ran_before_timing": True, "arithmetic_rechecked_after_timing": True,
                       "arithmetic_oracle_scope": "LIMITED arithmetic AST shape and evaluation against "
                                                  "24 hand-computed cases, including precedence and association; "
                                                  "NOT five-language AST correctness. Invalid input crashes "
                                                  "are explicit failed rejection checks, not syntax rejections.",
                       "arithmetic": arithmetic, "ambiguity": ambiguity, "ordered_choice": choice},
        "arithmetic_tables": {key: table_record(parsers[key]) for key in CANDIDATES[:2]},
        "incremental_parsing": {key: dict(not_evaluated) for key in CANDIDATES},
        "not_evaluated": {"five_language_ast_correctness": "NOT EVALUATED",
                          "full_language_parsing_or_suitability": "NOT EVALUATED",
                          "total_allocation_event_counts": "NOT EVALUATED",
                          "complete_native_allocation_tracking": "NOT EVALUATED",
                          "fair_per_candidate_rss_ranking": "NOT EVALUATED",
                          "error_recovery": "NOT EVALUATED",
                          "ambiguity_performance_or_scalability": "NOT EVALUATED"},
        "failures": {"unexpected_reference_tool_failures": tool_failures, "harness_failures": [],
                     "handling": "The original self-test exposed parglare's empty-input IndexError. "
                                 "It is reproduced and counted separately, without patching the library, "
                                 "dropping the text, or converting the crash to a normal rejection.",
                     "expected": [
            "PEG rejects all six invalid arithmetic inputs; LR and GLR normally reject five each.",
            "Deterministic LR construction of E -> E+E | number raises SRConflicts (one unresolved conflict).",
            "PEG ('a' / 'ab') 'c' rejects 'abc'; reversed order accepts."]},
        "measurements": results,
    }
    assert OUTPUT.parent.is_dir(), f"Output directory must already exist: {OUTPUT.parent}"
    OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}; {TRIALS} trials, {BATCH} corpus repetitions per parse trial.")
    for key in CANDIDATES:
        median = results["parse"][key]["per_input"]["median"]
        peak = results["python_traced_memory_proxy"][key]["peak_above_baseline"]["median"]
        print(f"{key}: native parse median {median / 1000:.3f} us/input; "
              f"separate Python traced peak median {peak:.0f} bytes (proxy only)")


if __name__ == "__main__":
    main()
