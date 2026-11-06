#!/usr/bin/env python3
"""Generate hand-authored syntax fixtures with sequential codepoint-indexed edits."""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from textwrap import dedent, indent
from typing import Optional, Tuple


ROOT = Path(__file__).resolve().parent
LANGUAGES = ("typescript", "java", "python", "rust", "cpp")
EDIT_KINDS = (
    "token", "expression", "insert_function", "delete_function", "import",
    "introduce_error", "repair_error",
)
MAX_BYTES = 2048


def text(value: str) -> str:
    return dedent(value).strip("\n") + "\n"


@dataclass(frozen=True)
class Sample:
    name: str
    code: str
    features: Tuple[str, ...]
    error_kind: Optional[str] = None
    ambiguity: bool = False
    crlf: bool = False


def sample(name, code, *features, ambiguity=False, crlf=False):
    return Sample(name, text(code), features, ambiguity=ambiguity, crlf=crlf)


def error(name, code, error_kind, *features):
    return Sample(name, text(code), features, error_kind=error_kind)


SAMPLES = {
    "typescript": (
        sample("variable_declarations", """
            const limit: number = 3;
            let total = 0;
            let label: string;
        """, "variable_declarations", "type_annotations"),
        sample("function_parameters", """
            function combine(left: number, right = 2, ...rest: number[]): number {
                return left + right + rest.length;
            }
        """, "parameters", "default_parameters", "rest_parameters"),
        sample("generic_class", """
            class Box<T> {
                constructor(public value: T) {}
                get(): T { return this.value; }
            }
        """, "classes", "generics", "parameter_properties"),
        sample("import_export", """
            import type { External } from "fixture_types";
            export { helper };
            export const enabled = true;
        """, "imports", "exports", "type_only_import"),
        sample("nested_expressions", """
            const result = (true ? (2 + 3) * 4 : 5) + Math.max(6, 7);
        """, "nested_expressions", "conditional_expression", "calls"),
        sample("conditionals_loops", """
            function count(items: number[]): number {
                let total = 0;
                for (const item of items) {
                    if (item > 0) { total += item; } else { continue; }
                }
                while (total < 3) { total++; }
                return total;
            }
        """, "control_flow", "for_of", "while"),
        sample("interface_union", """
            interface Named { name: string; readonly id?: number; }
            type Outcome = Named | null;
        """, "interfaces", "union_types", "optional_members"),
        sample("generic_function", """
            function first<T extends { id: number }>(items: T[]): T | undefined {
                return items[0];
            }
        """, "generics", "generic_constraints", "indexed_expression"),
        sample("generic_arrow", """
            const identity = <T>(value: T): T => value;
            const comparison = 1 < 2 && 3 > 2;
        """, "generics", "arrow_function", "angle_bracket_disambiguation", "comparison_operators",
               ambiguity=True),
        sample("destructuring", """
            const { name: alias = "guest", ...other } = { name: "Ada", age: 3 };
            const [firstValue, ...remaining] = [1, 2, 3];
        """, "destructuring", "rest_pattern", "object_literal"),
        sample("async_await", """
            async function fetchValue(load: () => Promise<number>): Promise<number> {
                const result = await load();
                return result;
            }
        """, "async_await", "function_types", "generics"),
        sample("try_catch_finally", """
            function guarded(): number {
                try { throw new Error("failure"); }
                catch (error) { return 0; }
                finally { void 0; }
            }
        """, "control_flow", "exceptions", "finally"),
        sample("mapped_conditional_types", """
            type OptionalValues<T> = { [K in keyof T]?: T[K] };
            type Unpacked<T> = T extends Array<infer U> ? U : T;
        """, "generics", "mapped_types", "conditional_types", "infer"),
        sample("optional_chaining", """
            const nested = { child: { value: 4 } };
            const chosen = nested?.child?.value ?? 0;
        """, "optional_chaining", "nullish_coalescing", "nested_expressions"),
        sample("switch_statement", """
            function describe(value: number): string {
                switch (value) {
                    case 0: return "zero";
                    default: return "other";
                }
            }
        """, "control_flow", "switch"),
        sample("template_literal", """
            const person = "Ada";
            const greeting = `Hello ${person.toUpperCase()}, ${1 + 2}`;
        """, "template_literal", "interpolation", "nested_expressions"),
        sample("unicode_crlf_comments", """
            /** Return a length: café, λ, 東京. */
            function documented(value: string): number {
                // Unicode stays in comments: naïve résumé.
                return value.length;
            }
        """, "comments", "documentation", "unicode", "crlf", crlf=True),
        sample("optional_semicolons", """
            const withoutSemicolon = 3
            function noTerminator() {
                return withoutSemicolon
            }
        """, "semicolon_optional", "automatic_semicolon_insertion"),
        error("unclosed_bracket", """
            function brokenBracket() {
                const values = [1, 2;
            }
        """, "unclosed_bracket", "array_literal"),
        error("missing_parameter", """
            function brokenParameter(first: number, , second: number) {}
        """, "missing_parameter", "parameters"),
        error("invalid_expression", """
            const brokenExpression = 1 + ;
        """, "invalid_expression", "binary_expression"),
        error("incomplete_class", """
            class Broken extends {}
        """, "incomplete_class", "classes", "missing_base_type"),
        error("incomplete_generic", """
            type Broken = Array<number;
        """, "incomplete_generic", "generics", "missing_generic_closer"),
        error("unexpected_token", """
            function brokenToken() { const value = @ 1; }
        """, "unexpected_token", "invalid_operand_token"),
        error("malformed_control_flow", """
            function brokenIf(flag: boolean) {
                if flag { return 1; }
                return 0;
            }
        """, "malformed_control_flow", "control_flow", "missing_condition_parentheses"),
    ),
    "java": (
        sample("variable_declarations", """
            static final int LIMIT = 3;
            int count = 0;
            String label;
        """, "variable_declarations", "fields", "modifiers"),
        sample("function_parameters", """
            static int sum(int first, int... rest) {
                int total = first;
                for (int item : rest) { total += item; }
                return total;
            }
        """, "parameters", "varargs", "enhanced_for"),
        sample("class_inheritance", """
            static class Base { int value; }
            static class Child extends Base implements Runnable {
                @Override public void run() { value++; }
            }
        """, "classes", "inheritance", "annotations"),
        sample("imported_nested_generics", """
            List<String> names;
            java.util.Map<String, List<Integer>> grouped;
        """, "imports", "generics", "nested_type_arguments", "qualified_types",
               ambiguity=True),
        sample("nested_expressions", """
            static int nested(boolean flag) {
                int[] values = {1, 2, 3};
                return (flag ? values[1] : 4) + (int) ((2 + 3) * 4);
            }
        """, "nested_expressions", "casts", "conditional_expression"),
        sample("conditionals_loops", """
            static int countUp() {
                int total = 0;
                for (int i = 0; i < 4; i++) {
                    if (i == 2) { continue; }
                    total += i;
                }
                while (total < 8) { total++; }
                do { total--; } while (total > 8);
                return total;
            }
        """, "control_flow", "for", "while", "do_while"),
        sample("generic_method", """
            static <T extends Comparable<T>> T greater(T left, T right) {
                return left.compareTo(right) >= 0 ? left : right;
            }
        """, "generics", "generic_bounds", "methods"),
        sample("interface_default_method", """
            interface Named {
                String name();
                default boolean ready() { return true; }
            }
        """, "interfaces", "default_methods"),
        sample("enum_constructor", """
            enum State {
                READY(1), DONE(2);
                final int code;
                State(int code) { this.code = code; }
            }
        """, "enums", "constructors"),
        sample("lambda_expression", """
            java.util.function.IntUnaryOperator twice = (int value) -> value * 2;
        """, "lambda", "parameters", "parenthesized_disambiguation", ambiguity=True),
        sample("method_reference", """
            java.util.function.Function<String, Integer> measure = String::length;
        """, "method_reference", "generics"),
        sample("anonymous_class", """
            Runnable task = new Runnable() {
                @Override public void run() { int value = 1; }
            };
        """, "classes", "anonymous_class", "annotations"),
        sample("try_with_resources", """
            static int read(java.io.InputStream input) throws java.io.IOException {
                try (java.io.InputStream stream = input) { return stream.read(); }
                catch (java.io.IOException error) { throw error; }
                finally { int done = 1; }
            }
        """, "control_flow", "exceptions", "try_with_resources", "finally"),
        sample("wildcard_generics", """
            static void copy(List<? extends Number> source, List<? super Integer> sink) {
                sink.add(source.size());
            }
        """, "generics", "wildcard_bounds", "parameters"),
        sample("switch_statement", """
            static int code(int value) {
                switch (value) {
                    case 0: return 1;
                    case 1: break;
                    default: return 2;
                }
                return 0;
            }
        """, "control_flow", "switch"),
        sample("arrays_initializers", """
            int[] values = {1, 2, 3};
            int[][] matrix = new int[][] {{1, 2}, {3, 4}};
            { values[0] = matrix[0][1]; }
        """, "arrays", "instance_initializer", "nested_expressions"),
        sample("unicode_crlf_comments", """
            /** Return a length: café, λ, 東京. */
            static int documented(String value) {
                // Unicode stays in comments: naïve résumé.
                return value.length();
            }
        """, "comments", "documentation", "unicode", "crlf", crlf=True),
        sample("synchronized_labeled_loop", """
            static void locked(Object lock) {
                synchronized (lock) {
                    outer: for (int i = 0; i < 2; i++) {
                        for (int j = 0; j < 2; j++) {
                            if (i == j) { break outer; }
                        }
                    }
                }
            }
        """, "control_flow", "synchronized", "labels"),
        error("missing_semicolon", """
            int broken = 1
        """, "missing_semicolon", "required_semicolon", "fields"),
        error("unclosed_bracket", """
            static int brokenBracket() {
                int[] values = {1, 2};
                return values[0;
            }
        """, "unclosed_bracket", "array_access"),
        error("missing_parameter", """
            static void brokenParameter(int) {}
        """, "missing_parameter", "parameters", "missing_parameter_name"),
        error("invalid_expression", """
            int brokenExpression = 1 + ;
        """, "invalid_expression", "binary_expression"),
        error("incomplete_class", """
            static class Broken extends {}
        """, "incomplete_class", "classes", "missing_base_type"),
        error("incomplete_generic", """
            List<String brokenGeneric;
        """, "incomplete_generic", "generics", "missing_generic_closer"),
        error("unexpected_token", """
            static void brokenToken() { int value = @ 1; }
        """, "unexpected_token", "invalid_operand_token"),
    ),
    "python": (
        sample("variable_declarations", """
            count: int = 3
            name = "Ada"
            left, right = (1, 2)
        """, "variable_declarations", "type_annotations", "tuple_unpacking"),
        sample("function_parameters", """
            def combine(left: int, /, right: int = 2, *rest: int,
                        scale: int = 1, **options: int) -> int:
                return (left + right + sum(rest)) * scale
        """, "parameters", "positional_only", "keyword_only", "variadic_parameters"),
        sample("class_methods", """
            class Counter:
                def __init__(self, value: int = 0):
                    self.value = value

                @property
                def doubled(self) -> int:
                    return self.value * 2
        """, "classes", "methods", "decorators"),
        sample("imports_exports", """
            from math import sqrt as root
            __all__ = ["root", "exposed"]

            def exposed(value: float) -> float:
                return root(value)
        """, "imports", "import_alias", "export_list"),
        sample("nested_expressions", """
            result = ((2 + 3) ** 2 if True else 4) + max(6, 7)
        """, "nested_expressions", "conditional_expression", "calls"),
        sample("conditionals_loops", """
            def count_up(values):
                total = 0
                for value in values:
                    if value < 0:
                        continue
                    total += value
                else:
                    total += 1
                while total < 4:
                    total += 1
                return total
        """, "control_flow", "for_else", "while", "indentation_sensitive", ambiguity=True),
        sample("typing_generics", """
            from typing import Generic, TypeVar
            T = TypeVar("T")

            class Box(Generic[T]):
                def __init__(self, value: T):
                    self.value = value

                def get(self) -> T:
                    return self.value
        """, "classes", "generics", "typing_generic", "type_annotations"),
        sample("typing_callable", """
            from typing import Callable, Dict, List, Optional
            Handler = Callable[[int], Optional[str]]

            def group(values: List[int]) -> Dict[str, List[int]]:
                return {"items": values}
        """, "generics", "typing_callable", "nested_type_arguments"),
        sample("comprehensions", """
            squares = [value * value for value in range(6) if value % 2 == 0]
            lookup = {key: key + 1 for key in range(3)}
            unique = {value for value in squares}
        """, "comprehensions", "dict_comprehension", "set_comprehension"),
        sample("lambda_expression", """
            key = lambda pair: (pair[1], pair[0])
            ordered = sorted([(2, 1), (1, 2)], key=key)
        """, "lambda", "tuple_expression", "keyword_arguments"),
        sample("generator_yield", """
            def flatten(groups):
                for group in groups:
                    yield from group
                yield 0
        """, "generators", "yield_from", "control_flow"),
        sample("async_await", """
            async def fetch_value(load):
                value = await load()
                return value
        """, "async_await", "parameters"),
        sample("decorated_function", """
            def passthrough(function):
                return function

            @passthrough
            def decorated(value: int) -> int:
                return value + 1
        """, "decorators", "type_annotations"),
        sample("try_with_finally", """
            def read_text(path):
                try:
                    with open(path, encoding="utf-8") as stream:
                        return stream.read()
                except OSError as error:
                    return str(error)
                finally:
                    finished = True
        """, "control_flow", "exceptions", "context_manager", "finally"),
        sample("unpacking_slices", """
            first, *middle, last = [1, 2, 3, 4]
            reversed_middle = middle[::-1]
            merged = {**{"first": first}, "last": last}
        """, "starred_unpacking", "slices", "dict_unpacking"),
        sample("generator_expression", """
            total = sum(value for value in range(4))
            pairs = ((left, right) for left in range(2) for right in range(2))
        """, "generators", "generator_expression", "parenthesized_disambiguation",
               ambiguity=True),
        sample("unicode_crlf_comments", '''
            def documented(value: str) -> int:
                """Return a length: café, λ, 東京."""
                # Unicode stays in comments: naïve résumé.
                return len(value)
        ''', "comments", "documentation", "unicode", "crlf", crlf=True),
        sample("semicolons_not_required", """
            count_without_semicolon = 3

            def no_terminator():
                local = count_without_semicolon + 1
                return local
        """, "semicolon_not_required", "newline_terminated_statements"),
        error("unclosed_bracket", """
            def broken_bracket():
                values = [1, 2
                return values
        """, "unclosed_bracket", "list_literal"),
        error("missing_parameter", """
            def broken_parameter(first, , second):
                pass
        """, "missing_parameter", "parameters"),
        error("invalid_expression", """
            def broken_expression():
                value = 1 +
                return value
        """, "invalid_expression", "binary_expression"),
        error("incomplete_class", """
            class Broken:
                # The required suite is intentionally absent.
        """, "incomplete_class", "classes", "missing_suite"),
        error("incomplete_generic", """
            from typing import Generic, TypeVar
            T = TypeVar("T")

            class Broken(Generic[T):
                pass
        """, "incomplete_generic", "generics", "typing_generic", "missing_generic_closer"),
        error("unexpected_token", """
            def broken_token():
                value = @ 1
                return value
        """, "unexpected_token", "invalid_operand_token"),
        error("malformed_control_flow", """
            def broken_if(value):
                if value
                    return 1
                return 0
        """, "malformed_control_flow", "control_flow", "missing_colon"),
    ),
    "rust": (
        sample("variable_declarations", """
            const LIMIT: i32 = 3;
            static ACTIVE: bool = true;
            fn local_bindings() {
                let mut value = 1;
                value += 2;
            }
        """, "variable_declarations", "mutable_binding", "const_static"),
        sample("function_parameters", """
            fn add(left: i32, right: i32) -> i32 {
                left + right
            }
        """, "parameters", "tail_expression"),
        sample("struct_impl", """
            struct Point { x: i32, y: i32 }
            impl Point {
                fn sum(&self) -> i32 { self.x + self.y }
            }
        """, "structs", "impl", "methods"),
        sample("imports_exports", """
            pub use std::collections::HashMap;
            pub fn exposed() -> i32 { 1 }
        """, "imports", "exports", "visibility", "reexport"),
        sample("nested_expressions", """
            fn nested(flag: bool) -> i32 {
                (if flag { 2 + 3 } else { 4 }) * (6 - 1)
            }
        """, "nested_expressions", "if_expression"),
        sample("conditionals_loops", """
            fn count_up() -> i32 {
                let mut total = 0;
                for value in 0..4 {
                    if value == 2 { continue; }
                    total += value;
                }
                while total < 8 { total += 1; }
                loop { if total > 0 { break; } }
                total
            }
        """, "control_flow", "for", "while", "loop"),
        sample("generic_where_clause", """
            fn identity<T>(value: T) -> T where T: Clone {
                value.clone()
            }
        """, "generics", "where_clause", "trait_bounds"),
        sample("enum_match", """
            enum Value { Empty, Number(i32), Pair { left: i32, right: i32 } }
            fn unwrap(value: Value) -> i32 {
                match value {
                    Value::Empty => 0,
                    Value::Number(number) if number > 0 => number,
                    Value::Number(_) => 0,
                    Value::Pair { left, right } => left + right,
                }
            }
        """, "enums", "control_flow", "match", "patterns", "match_guards"),
        sample("trait_associated_type", """
            trait Source {
                type Item;
                fn next(&mut self) -> Option<Self::Item>;
            }
            struct Counter;
            impl Source for Counter {
                type Item = i32;
                fn next(&mut self) -> Option<i32> { Some(1) }
            }
        """, "traits", "associated_types", "impl", "structs"),
        sample("lifetimes", """
            struct View<'a> { text: &'a str }
            fn choose<'a>(left: &'a str, right: &'a str) -> &'a str {
                if left.len() > right.len() { left } else { right }
            }
        """, "generics", "lifetimes", "references"),
        sample("move_closure", """
            fn apply() -> i32 {
                let offset = 2;
                let add = move |value: i32| -> i32 { value + offset };
                add(3)
            }
        """, "closures", "move", "parameters"),
        sample("result_question_turbofish", """
            fn parse_value(text: &str) -> Result<i32, std::num::ParseIntError> {
                let value = text.parse::<i32>()?;
                Ok(value + 1)
            }
        """, "generics", "turbofish", "question_operator", ambiguity=True),
        sample("destructuring_if_let", """
            fn extract(pair: (i32, Option<i32>)) -> i32 {
                let (first, maybe) = pair;
                if let Some(second) = maybe { first + second } else { first }
            }
        """, "patterns", "destructuring", "control_flow", "if_let"),
        sample("macro_rules", """
            macro_rules! twice {
                ($value:expr) => { $value + $value };
            }
            fn expanded() -> i32 { twice!(3) }
        """, "macros", "token_tree", "macro_invocation", ambiguity=True),
        sample("attributes", """
            #[derive(Clone, Debug)]
            struct Tagged { value: i32 }
            #[allow(dead_code)]
            fn tagged() -> Tagged { Tagged { value: 1 } }
        """, "attributes", "derive", "structs", "struct_expression"),
        sample("arrays_slices", """
            fn first_two(values: &[i32]) -> i32 {
                let fixed = [1, 2, 3];
                let repeated = [0; 4];
                let part = &values[..2];
                fixed[0] + repeated[1] + part[0]
            }
        """, "arrays", "slices", "references", "nested_expressions"),
        sample("unicode_crlf_comments", """
            /// Return a length: café, λ, 東京.
            fn documented(value: &str) -> usize {
                /* Outer comment /* nested comment */ naïve résumé. */
                value.len()
            }
        """, "comments", "documentation", "nested_comments", "unicode", "crlf", crlf=True),
        sample("module_visibility", """
            mod inner {
                pub(super) const VALUE: i32 = 4;
            }
            fn from_module() -> i32 { inner::VALUE }
        """, "modules", "visibility", "qualified_paths"),
        error("missing_semicolon", """
            fn broken_semicolon() {
                let value = 1
            }
        """, "missing_semicolon", "required_semicolon", "let_statement"),
        error("unclosed_bracket", """
            fn broken_bracket() {
                let values = [1, 2;
            }
        """, "unclosed_bracket", "array_expression"),
        error("missing_parameter", """
            fn broken_parameter(first: i32, , second: i32) {}
        """, "missing_parameter", "parameters"),
        error("invalid_expression", """
            fn broken_expression() -> i32 { 1 + }
        """, "invalid_expression", "binary_expression"),
        error("incomplete_class", """
            struct Broken { value: }
        """, "incomplete_class", "structs", "incomplete_struct", "missing_field_type"),
        error("incomplete_generic", """
            type Broken = Vec<i32;
        """, "incomplete_generic", "generics", "missing_generic_closer"),
        error("unexpected_token", """
            fn broken_token() { let value = @ 1; }
        """, "unexpected_token", "invalid_operand_token"),
    ),
    "cpp": (
        sample("variable_declarations", """
            const int limit = 3;
            int counter = 0;
            int* pointer = nullptr;
        """, "variable_declarations", "pointers", "const"),
        sample("function_parameters", """
            int combine(int left, int right = 2) {
                return left + right;
            }
        """, "parameters", "default_parameters"),
        sample("class_inheritance", """
            struct Base { int value; };
            class Child : public Base {
            public:
                explicit Child(int input) { value = input; }
                int get() const { return value; }
            };
        """, "classes", "structs", "inheritance", "access_specifiers"),
        sample("namespace_using", """
            namespace detail {
                using Index = unsigned long;
                const Index limit = 4;
            }
            using detail::Index;
            Index itemCount = detail::limit;
        """, "namespaces", "using_declaration", "type_alias"),
        sample("nested_expressions", """
            int nested(bool flag) {
                int values[] = {1, 2, 3};
                return (flag ? values[1] : 4) + static_cast<int>((2 + 3) * 4);
            }
        """, "nested_expressions", "casts", "conditional_expression"),
        sample("conditionals_loops", """
            int countUp() {
                int total = 0;
                for (int value = 0; value < 4; ++value) {
                    if (value == 2) { continue; }
                    total += value;
                }
                while (total < 8) { ++total; }
                do { --total; } while (total > 8);
                return total;
            }
        """, "control_flow", "for", "while", "do_while"),
        sample("function_template", """
            template <typename T>
            T maximum(T left, T right) {
                return left > right ? left : right;
            }
        """, "generics", "templates", "function_template"),
        sample("class_template", """
            template <typename T, int N>
            struct Buffer {
                T values[N];
                T& at(int index) { return values[index]; }
            };
        """, "generics", "templates", "structs", "non_type_template_parameter"),
        sample("dependent_names", """
            template <typename T>
            typename T::value_type first(T& values) {
                return values.template get<0>();
            }
        """, "templates", "dependent_names", "typename_disambiguation", ambiguity=True),
        sample("lambda_expression", """
            int runLambda() {
                int offset = 2;
                auto add = [offset](int value) -> int { return value + offset; };
                return add(3);
            }
        """, "lambda", "capture_list", "trailing_return_type"),
        sample("operator_overload", """
            struct Number {
                int value;
                Number operator+(const Number& other) const {
                    return Number{value + other.value};
                }
            };
        """, "structs", "operator_overload", "braced_initialization"),
        sample("try_catch", """
            int guarded() {
                try { throw 3; }
                catch (int value) { return value; }
                catch (...) { return 0; }
            }
        """, "control_flow", "exceptions", "catch_all"),
        sample("enum_switch", """
            enum class State { Ready, Done };
            int code(State state) {
                switch (state) {
                    case State::Ready: return 1;
                    case State::Done: return 2;
                }
                return 0;
            }
        """, "enums", "control_flow", "switch"),
        sample("template_specialization", """
            template <typename T> struct Holder { T value; };
            template <> struct Holder<bool> { bool value; };
            Holder<Holder<int>> nestedHolder;
        """, "generics", "templates", "template_specialization", "nested_type_arguments",
               ambiguity=True),
        sample("function_pointer", """
            using Operation = int (*)(int, int);
            int apply(Operation operation, int value) {
                return operation(value, 2);
            }
        """, "function_pointer", "declarators", "type_alias", "parameters"),
        sample("constructor_initializer", """
            class Pair {
                int left;
                int right;
            public:
                Pair(int a, int b) : left(a), right(b) {}
                ~Pair() = default;
                int sum() const { return left + right; }
            };
        """, "classes", "constructors", "member_initializer_list", "defaulted_destructor"),
        sample("unicode_crlf_comments", """
            /** Return a value: café, λ, 東京. */
            int documented(int value) {
                // Unicode stays in comments: naïve résumé.
                return value;
            }
        """, "comments", "documentation", "unicode", "crlf", crlf=True),
        sample("most_vexing_parse", """
            struct Widget {};
            Widget makeWidget();
            void declaration() {
                Widget local(Widget());
            }
        """, "structs", "declarators", "most_vexing_parse", "function_declaration",
               ambiguity=True),
        error("missing_semicolon", """
            int broken = 1
        """, "missing_semicolon", "required_semicolon", "variable_declarations"),
        error("unclosed_bracket", """
            int brokenBracket() {
                int values[] = {1, 2};
                return values[0;
            }
        """, "unclosed_bracket", "array_access"),
        error("missing_parameter", """
            void brokenParameter(int first, , int second) {}
        """, "missing_parameter", "parameters"),
        error("invalid_expression", """
            int brokenExpression = 1 + ;
        """, "invalid_expression", "binary_expression"),
        error("incomplete_class", """
            struct Broken : { int member; };
        """, "incomplete_class", "structs", "missing_base_type"),
        error("incomplete_generic", """
            template <typename T
            struct Broken {};
        """, "incomplete_generic", "generics", "templates", "missing_generic_closer"),
        error("unexpected_token", """
            int brokenToken() { return @ 1; }
        """, "unexpected_token", "invalid_operand_token"),
    ),
}


@dataclass(frozen=True)
class LanguageFormat:
    extension: str
    import_line: str
    old_module: str
    new_module: str
    target: str
    before: str
    after: str
    temp: str
    opening: str = ""
    closing: str = ""
    indentation: str = ""


FORMATS = {
    "typescript": LanguageFormat(
        "ts", 'import { helper } from "fixture_support";', "fixture_support", "fixture_tools",
        text("""
            function target(): number {
                const marker = 17 + 23;
                return 17;
            }
        """),
        "function before(): number { return 1; }\n",
        "function after(): number { return 2; }\n",
        "function tempAdded(): number { return 5; }\n",
    ),
    "java": LanguageFormat(
        "java", "import java.util.List;", "List", "Set",
        text("""
            static int target() {
                int marker = 17 + 23;
                return 17;
            }
        """),
        "static int before() { return 1; }\n",
        "static int after() { return 2; }\n",
        "static int tempAdded() { return 5; }\n",
        "class Fixture {\n", "}\n", "    ",
    ),
    "python": LanguageFormat(
        "py", "import math", "math", "cmath",
        text("""
            def target():
                marker = 17 + 23
                return 17
        """),
        "def before():\n    return 1\n",
        "def after():\n    return 2\n",
        "def tempAdded():\n    return 5\n",
    ),
    "rust": LanguageFormat(
        "rs", "use std::fmt;", "fmt", "cmp",
        text("""
            fn target() -> i32 {
                let marker = 17 + 23;
                return 17;
            }
        """),
        "fn before() -> i32 { 1 }\n",
        "fn after() -> i32 { 2 }\n",
        "fn tempAdded() -> i32 { 5 }\n",
    ),
    "cpp": LanguageFormat(
        "cpp", "#include <cstddef>", "cstddef", "cstdint",
        text("""
            int target() {
                int marker = 17 + 23;
                return 17;
            }
        """),
        "int before() { return 1; }\n",
        "int after() { return 2; }\n",
        "int tempAdded() { return 5; }\n",
    ),
}


@dataclass(frozen=True)
class Rendered:
    source: str
    target: str
    before: str
    focal: str
    after: str
    insertion: str
    closing: str


def require(condition, message):
    # Explicit checks remain enabled when invoked with python -O.
    if not condition:
        raise ValueError(message)


def unique_index(source, needle):
    require(bool(needle) and source.count(needle) == 1,
            "Expected exactly one occurrence of {!r}".format(needle))
    return source.index(needle)


def render(language, item):
    fmt = FORMATS[language]
    newline = "\r\n" if item.crlf else "\n"

    def converted(value):
        return value.replace("\n", newline)

    def block(value):
        return converted(indent(value, fmt.indentation))

    prelude = ""
    if item.crlf:
        # Before target as well as in the focal doc/comment: byte and codepoint
        # offsets intentionally differ even for the first token edit.
        prefix = "#" if language == "python" else "//"
        prelude = prefix + " Unicode offset probe: café, λ, 東京.\n"
    target, before, focal, after, temp = (
        block(value) for value in (fmt.target, fmt.before, item.code, fmt.after, fmt.temp)
    )
    closing = converted(fmt.closing)
    header = converted(prelude + fmt.import_line + "\n\n" + fmt.opening)
    source = header + newline.join((target, before, focal, after)) + closing
    return Rendered(source, target, before, focal, after, newline + temp, closing)


def apply_edit(source, edit):
    require(set(edit) == {"kind", "start", "old_text", "new_text"}, "Invalid edit fields")
    start, old, new = edit["start"], edit["old_text"], edit["new_text"]
    require(type(start) is int, "Edit start must be an integer codepoint offset")
    require(isinstance(old, str) and isinstance(new, str), "Edit text must be strings")
    require(0 <= start <= len(source), "Edit start out of bounds")
    require(start + len(old) <= len(source), "Edit end out of bounds")
    require(source[start:start + len(old)] == old, "Edit old_text mismatch")
    require(old != new, "No-op edit")
    return source[:start] + new + source[start + len(old):]


def check_anchors(source, rendered):
    before = unique_index(source, rendered.before)
    focal = unique_index(source, rendered.focal)
    after = unique_index(source, rendered.after)
    require(before + len(rendered.before) <= focal, "before must precede focal construct")
    require(focal + len(rendered.focal) <= after, "after must follow focal construct")
    # This is a textual recovery-anchor check, never a claim that an error
    # recovery parser must actually produce all three function nodes.


def make_edits(language, rendered):
    fmt = FORMATS[language]
    current = rendered.source
    edits = []

    def add(kind, start, old, new):
        nonlocal current
        edit = {"kind": kind, "start": start, "old_text": old, "new_text": new}
        current = apply_edit(current, edit)
        edits.append(edit)

    start = unique_index(current, rendered.target) + rendered.target.index("17 + 23")
    add("token", start, "17", "19")
    changed_target = rendered.target.replace("17 + 23", "19 + 23", 1)
    start = unique_index(current, changed_target) + changed_target.index("19 + 23")
    add("expression", start, "19 + 23", "(19 * 2) + 23")
    changed_target = changed_target.replace("19 + 23", "(19 * 2) + 23", 1)

    # All focal class/struct braces are closed, including erroneous headers.
    # Python's incomplete-class case lacks a suite, not a dedent. Thus EOF is
    # a textually top-level insertion site; Java uses the enclosing class tail.
    require(current.endswith(rendered.closing), "Missing enclosing class tail")
    insertion_start = len(current) - len(rendered.closing)
    add("insert_function", insertion_start, "", rendered.insertion)
    add("delete_function", insertion_start, rendered.insertion, "")

    import_start = unique_index(current, fmt.import_line) + fmt.import_line.index(fmt.old_module)
    add("import", import_start, fmt.old_module, fmt.new_module)
    # '@' is not a unary expression operator in any of the five languages;
    # Python's binary matrix operator is also invalid at this operand position.
    start = unique_index(current, changed_target) + changed_target.index(" + 23") + len(" + ")
    add("introduce_error", start, "", "@ ")
    add("repair_error", start, "@ ", "")
    return edits


def validate_fixture(record, language, item, rendered):
    required_fields = {
        "id", "language", "path", "valid", "features", "error_kind", "ambiguity", "anchors", "edits",
    }
    require(set(record) == required_fields, "Invalid fixture fields")
    require(record["language"] == language, "Incorrect language")
    require(type(record["valid"]) is bool and type(record["ambiguity"]) is bool, "Flags must be booleans")
    require(record["valid"] == (record["error_kind"] is None), "Validity and error_kind disagree")
    require(record["error_kind"] == item.error_kind, "Incorrect error expectation")
    require(record["ambiguity"] == item.ambiguity, "Incorrect ambiguity flag")
    require(record["anchors"] == ["before", "after"], "Incorrect recovery anchors")
    require(record["features"] and all(isinstance(f, str) and f for f in record["features"]),
            "Features must be nonempty strings")
    require(len(record["features"]) == len(set(record["features"])), "Duplicate features")
    path = Path(record["path"])
    require(not path.is_absolute() and ".." not in path.parts and "\\" not in record["path"],
            "Paths must be portable and relative to this corpus directory")
    require(path.parts[:2] == ("fixtures", language), "Incorrect language directory")
    require(path.suffix == "." + FORMATS[language].extension, "Incorrect source extension")
    require(record["id"] == language + "_" + path.stem, "Incorrect fixture ID")
    source = rendered.source
    require(0 < len(source.encode("utf-8")) <= MAX_BYTES, "Source exceeds 2 KiB")
    require(source.count("17 + 23") == 1, "Expression edit needs one marker expression")
    require("return 17" in rendered.target, "target must return marker integer 17")
    require("tempAdded" not in source, "Temporary function already present")
    require(unique_index(source, FORMATS[language].import_line) < unique_index(source, rendered.target),
            "Import must precede target")
    require(unique_index(source, rendered.target) < unique_index(source, rendered.before),
            "Edit target must be outside the focal recovery region")
    check_anchors(source, rendered)
    if item.crlf:
        require("\r\n" in source and "\n" not in source.replace("\r\n", ""), "Expected only CRLF")
        require("\r" not in source.replace("\r\n", ""), "Unexpected bare carriage return")
        require(any(ord(char) > 127 for char in rendered.focal), "Missing focal Unicode")
        require({"unicode", "crlf", "comments", "documentation"} <= set(record["features"]),
                "Missing Unicode/CRLF documentation labels")
    else:
        require("\r" not in source, "Unexpected CR in LF fixture")
        require("crlf" not in record["features"], "Incorrect CRLF label")

    edits = record["edits"]
    require(tuple(edit["kind"] for edit in edits) == EDIT_KINDS, "Incorrect edit order/count")
    expected_old = ("17", "19 + 23", "", rendered.insertion, FORMATS[language].old_module, "", "@ ")
    expected_new = ("19", "(19 * 2) + 23", rendered.insertion, "", FORMATS[language].new_module, "@ ", "")
    states = [source]
    for index, edit in enumerate(edits):
        require(edit["old_text"] == expected_old[index] and edit["new_text"] == expected_new[index],
                "Incorrect edit payload for " + edit["kind"])
        current = apply_edit(states[-1], edit)
        check_anchors(current, rendered)
        require(len(current.encode("utf-8")) <= MAX_BYTES, "Edited source exceeds 2 KiB")
        if item.crlf:
            require("\n" not in current.replace("\r\n", ""), "Edit introduced bare LF")
        states.append(current)
    require(states[2] == states[4], "delete_function must exactly reverse insert_function")
    require(states[5] == states[7], "repair_error must exactly reverse introduce_error")
    require(edits[2]["start"] == len(states[2]) - len(rendered.closing), "Unsafe insertion site")
    require(edits[3]["start"] == edits[2]["start"], "Deletion must use insertion coordinates")
    require(states[3].count("tempAdded") == 1 and "tempAdded" not in states[4], "Function insertion/deletion failed")
    if language == "java":
        require(states[3].endswith(rendered.insertion + rendered.closing), "Java insertion must remain in class")
        require(source.startswith("class Fixture {", source.index("class Fixture {")), "Missing Java wrapper")
        require("public class Fixture" not in source, "Java wrapper must not require a matching file name")
    else:
        require(states[3].endswith(rendered.insertion), "Insertion must be at top-level EOF")
    fmt = FORMATS[language]
    changed_target = rendered.target.replace("17 + 23", "(19 * 2) + 23", 1)
    target_start = unique_index(states[5], changed_target)
    require(edits[5]["start"] == target_start + changed_target.index(" + 23") + 3,
            "Error must be an invalid unary operand token inside target")
    require(" + @ 23" in states[6][target_start:target_start + len(changed_target) + 2],
            "Introduced token is not in the invalid operand position")
    require(edits[6]["start"] == edits[5]["start"], "Repair offset must match error insertion")
    expected_final = source.replace("17 + 23", "(19 * 2) + 23", 1).replace(
        fmt.import_line, fmt.import_line.replace(fmt.old_module, fmt.new_module, 1), 1)
    require(states[7] == expected_final, "Final source differs from the three persistent edits")
    if item.crlf:
        start = edits[0]["start"]
        require(len(source[:start].encode("utf-8")) != start, "Unicode must exercise codepoint offsets")


def build_corpus():
    require(tuple(SAMPLES) == LANGUAGES and tuple(FORMATS) == LANGUAGES, "Incorrect language registry")
    records = []
    sources = {}
    common_errors = {"unclosed_bracket", "missing_parameter", "invalid_expression",
                     "incomplete_class", "incomplete_generic", "unexpected_token"}
    for language in LANGUAGES:
        items = SAMPLES[language]
        require(len(items) == 25, language + ": expected exactly 25 samples")
        require(all(item.error_kind is None for item in items[:18]), language + ": first 18 must be valid")
        require(all(item.error_kind is not None for item in items[18:]), language + ": last 7 must be invalid")
        require(len({item.name for item in items}) == 25, language + ": duplicate names")
        require(len({item.code for item in items}) == 25, language + ": duplicate focal constructs")
        final_error = "malformed_control_flow" if language in ("typescript", "python") else "missing_semicolon"
        require(Counter(item.error_kind for item in items[18:]) == Counter(common_errors | {final_error}),
                language + ": expected seven distinct error categories")
        coverage = {feature for item in items[:18] for feature in item.features}
        require({"variable_declarations", "parameters", "nested_expressions", "control_flow", "generics",
                 "comments", "documentation", "unicode", "crlf"} <= coverage,
                language + ": missing required valid syntax coverage")
        require(bool({"classes", "structs"} & coverage), language + ": missing class/struct coverage")
        require(any(item.crlf and item.error_kind is None for item in items), language + ": no valid CRLF sample")
        if language in ("typescript", "python"):
            label = "semicolon_optional" if language == "typescript" else "semicolon_not_required"
            require(label in items[17].features and items[17].error_kind is None,
                    language + ": semicolon omission must be explicitly labelled valid")
            require(";" not in items[17].code, language + ": omission sample has a semicolon")
        else:
            # Inserting only this semicolon gives the complete intended focal
            # declaration. No second intentional defect is hidden in this case.
            bad = items[18].code
            if language == "rust":
                repaired = "fn broken_semicolon() {\n    let value = 1;\n}\n"
            else:
                repaired = "int broken = 1;\n"
            require(bad.replace(" = 1\n", " = 1;\n", 1) == repaired,
                    language + ": missing-semicolon case must have exactly that textual defect")
        for number, item in enumerate(items, start=1):
            rendered = render(language, item)
            stem = "{:02d}_{}".format(number, item.name)
            path = "fixtures/{}/{}.{}".format(language, stem, FORMATS[language].extension)
            features = sorted(set(item.features) | {"functions", "imports", "recovery_anchors", "edit_target"})
            if language == "cpp":
                features = sorted(set(features) | {"preprocessor_include", "import_equivalent"})
            record = {
                "id": language + "_" + stem,
                "language": language,
                "path": path,
                "valid": item.error_kind is None,
                "features": features,
                "error_kind": item.error_kind,
                "ambiguity": item.ambiguity,
                "anchors": ["before", "after"],
                "edits": make_edits(language, rendered),
            }
            try:
                validate_fixture(record, language, item, rendered)
            except ValueError as exc:
                raise ValueError(record["id"] + ": " + str(exc)) from exc
            records.append(record)
            sources[path] = rendered.source.encode("utf-8")
    corpus = {"schema": 1, "languages": list(LANGUAGES), "fixtures": records}
    require(len(records) == len(sources) == 125, "Expected exactly 125 unique fixture paths")
    require(len({record["id"] for record in records}) == 125, "Duplicate fixture IDs")
    require(sum(record["valid"] for record in records) == 90, "Expected 90 valid fixtures")
    require(sum(len(record["edits"]) for record in records) == 875, "Expected 875 edits")
    require(set(corpus) == {"schema", "languages", "fixtures"}, "Incorrect corpus fields")
    payload = (json.dumps(corpus, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    require(json.loads(payload) == corpus, "JSON round-trip mismatch")
    return corpus, sources, payload


def check_output_paths(sources):
    # Never follow an output symlink or erase unrelated/stale files. All writes
    # are restricted to the three user-owned surfaces under this script's dir.
    require(not (ROOT / "corpus.json").is_symlink(), "Refusing symlinked corpus.json")
    fixture_root = ROOT / "fixtures"
    require(not fixture_root.is_symlink(), "Refusing symlinked fixtures directory")
    if fixture_root.exists():
        for path in fixture_root.rglob("*"):
            require(not path.is_symlink(), "Refusing symlinked output: " + str(path))
            if path.is_file():
                require(path.relative_to(ROOT).as_posix() in sources,
                        "Unexpected fixture file (not deleted): " + str(path))
    for relative in sources:
        destination = ROOT / relative
        require(ROOT in destination.resolve().parents, "Output escapes corpus root")
        require(not destination.is_symlink(), "Refusing symlinked source output")
        require(not destination.parent.is_symlink(), "Refusing symlinked language directory")


def check_disk(sources, payload):
    require((ROOT / "corpus.json").read_bytes() == payload, "corpus.json is stale")
    for relative, expected in sources.items():
        require((ROOT / relative).read_bytes() == expected, "Stale fixture: " + relative)
    actual = {path.relative_to(ROOT).as_posix() for path in (ROOT / "fixtures").rglob("*") if path.is_file()}
    require(actual == set(sources), "On-disk fixture set differs from manifest")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate deterministic outputs without writing")
    args = parser.parse_args()
    corpus, sources, payload = build_corpus()
    # An independent rebuild catches accidental nondeterminism without external
    # dependencies, timestamps, random seeds, or machine-specific manifest paths.
    require(build_corpus() == (corpus, sources, payload), "Generation is not deterministic")
    check_output_paths(sources)
    if not args.check:
        for relative, data in sources.items():
            destination = ROOT / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        (ROOT / "corpus.json").write_bytes(payload)
    check_disk(sources, payload)
    for language in LANGUAGES:
        records = [record for record in corpus["fixtures"] if record["language"] == language]
        valid = sum(record["valid"] for record in records)
        print("{}: {} fixtures, {} valid, {} intentional syntax errors, {} edits".format(
            language, len(records), valid, len(records) - valid, sum(len(record["edits"]) for record in records)))
    sizes = [len(data) for data in sources.values()]
    print("Total: 125 fixtures; 90 valid; 35 intentional syntax errors; 875 sequential edits.")
    print("Source sizes: {}-{} UTF-8 bytes; five Unicode/CRLF fixtures.".format(min(sizes), max(sizes)))
    print("Validated: spans, flags, counts, coverage, textual anchors, reversals, paths, and deterministic bytes.")
    print("Syntax expectations are hand-authored, not parser-certified; no AST/type/link oracle.")
    print("Generator: " + str(ROOT / "generate_fixtures.py"))
    print("Fixtures: " + str(ROOT / "fixtures"))
    print("Manifest: " + str(ROOT / "corpus.json"))


if __name__ == "__main__":
    main()
