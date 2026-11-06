#!/usr/bin/env python3
"""G9 claim audit for the Sajimora verification harness.

Every quantitative claim on the public site, the technical whitepaper, and the
patent specification must be registered with a command, an artifact, and a
commit. The audit fails closed: unclassified numbers, stale registry entries,
missing artifacts, unreachable commits, and failed recomputations all make the
gate fail.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
START = r"(?<![A-Za-z0-9_])"
END = r"(?![A-Za-z0-9_])"
PATTERNS = [
    rf"{NUM}\s?%",
    rf"\$\s?{NUM}(?:\s?-\s?\$?{NUM})?",
    rf"{START}{NUM}\s?[x×]{END}",
    rf"{START}{NUM}\s+of\s+{NUM}{END}",
    rf"{START}{NUM}/{NUM}{END}",
    rf"{START}{NUM}(?:\s+[A-Za-z][\w-]*){{0,4}}\s+"
    r"(?:tokens?|lines?|endpoints?|records?|contracts?|call sites?|repositories?|"
    r"repos?|APIs?|suites?|queries|query pairs?|files?|workers?|threads?|methods?|"
    r"routes?|clients?|consumers?|cases?|tests?|schemas?|properties?|seconds?|"
    r"minutes?|hours?|ms|µs|ns|MB|GB|KB|bytes?|billion|million|thousand)\b",
    rf"{START}{NUM}\s?(?:ms|µs|ns|s|MB|GB|KB|B)\b",
    rf"{START}{NUM}\s+[A-Za-z]+-[A-Za-z]+\b",
    rf"{START}(?:{NUM}){END}",
]
COMPILED = [re.compile(p, re.IGNORECASE) for p in PATTERNS]


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self.skip += 1
        if tag in (
            "p", "div", "section", "h1", "h2", "h3", "h4", "li", "tr", "td",
            "th", "br", "article", "header", "footer", "table", "ul", "ol",
        ):
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if tag in ("p", "div", "section", "h1", "h2", "h3", "h4", "li", "tr", "td",
                   "th", "table", "ul", "ol"):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def norm(value: str) -> str:
    value = (
        value.replace("\u00a0", " ")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u00d7", "x")
    )
    return re.sub(r"\s+", " ", value).strip()


def extract_text(path: Path, kind: str) -> str:
    raw = path.read_text(encoding="utf-8", errors="replace")
    if kind == "html":
        parser = TextExtractor()
        parser.feed(raw)
        raw = "".join(parser.parts)
    return raw


def overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return not (a[1] <= b[0] or b[1] <= a[0])


def extract_values(text: str) -> list[tuple[int, int, str]]:
    matches: list[tuple[int, int, str]] = []
    for pattern in COMPILED:
        for m in pattern.finditer(text):
            raw = norm(m.group(0))
            if not raw:
                continue
            digits = raw.replace(",", "")
            # The bare-number pattern catches years and figure numerals as well.
            # Keep it broad; exemptions and the registry decide what is a claim.
            if pattern is COMPILED[-1]:
                integer = re.match(r"\d+", digits)
                if not integer or (len(integer.group(0)) < 3 and "," not in raw):
                    continue
            matches.append((m.start(), m.end(), raw))
    # Prefer the earliest match; at the same start prefer the longest (e.g. "100%" over "100").
    chosen: list[tuple[int, int, str]] = []
    for start, end, raw in sorted(matches, key=lambda item: (item[0], -(item[1] - item[0]))):
        if any(overlaps((start, end), (s, e)) for s, e, _ in chosen):
            continue
        chosen.append((start, end, raw))
    return sorted(chosen, key=lambda item: item[0])


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=False
    )


def commit_reachable(repo: Path, commit: str, head: str) -> bool:
    if not re.fullmatch(r"[0-9a-f]{40}", commit or ""):
        return False
    exists = git(repo, "cat-file", "-e", f"{commit}^{{commit}}")
    if exists.returncode != 0:
        return False
    anc = git(repo, "merge-base", "--is-ancestor", commit, head)
    return anc.returncode == 0


def get_path(obj: Any, path: list[Any]) -> Any:
    cur = obj
    for key in path:
        if isinstance(cur, list):
            cur = cur[int(key)]
        elif isinstance(cur, dict):
            cur = cur[key]
        else:
            raise KeyError(f"cannot descend into {type(cur).__name__} with {key!r}")
    return cur


def values_equal(actual: Any, expected: Any) -> bool:
    if isinstance(actual, bool) or isinstance(expected, bool):
        return actual == expected
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return math.isclose(float(actual), float(expected), rel_tol=1e-9, abs_tol=1e-9)
    return actual == expected


def recompute(check: dict, repo: Path, artifact_path: Path) -> dict:
    kind = check.get("kind")
    expected = check.get("expected")
    result = {"kind": kind, "expected": expected, "ok": False, "actual": None}
    try:
        if kind in ("json_length", "json_distinct_count", "json_count_where",
                    "json_value", "json_sum"):
            data = json.loads(artifact_path.read_text(encoding="utf-8"))
            path = check.get("path", [])
            target = get_path(data, path) if path else data
            if kind == "json_length":
                actual = len(target)
            elif kind == "json_distinct_count":
                keys = check["keys"]
                actual = len({tuple(get_path(item, key) for key in keys) for item in target})
            elif kind == "json_count_where":
                field = check["field"]
                equals = check.get("equals")
                if equals is None:
                    actual = sum(1 for item in target if get_path(item, field))
                else:
                    actual = sum(
                        1 for item in target if get_path(item, field) == equals
                    )
            elif kind == "json_value":
                actual = target
            else:  # json_sum
                value_path = check.get("value_path")
                if value_path:
                    actual = sum(get_path(item, value_path) for item in target)
                else:
                    actual = sum(target)
            result["actual"] = actual
            result["ok"] = values_equal(actual, expected)
        elif kind == "regex_sum":
            text = artifact_path.read_text(encoding="utf-8", errors="replace")
            values = [int(v.replace(",", "")) for v in re.findall(check["pattern"], text)]
            actual = sum(values)
            result["actual"] = actual
            result["count"] = len(values)
            result["ok"] = values_equal(actual, expected) and len(values) > 0
        elif kind == "text_contains":
            text = artifact_path.read_text(encoding="utf-8", errors="replace")
            result["actual"] = check["text"] in text
            result["ok"] = result["actual"]
        else:
            result["detail"] = f"unknown recompute kind: {kind}"
    except Exception as exc:  # noqa: BLE001 - report failed evidence, do not crash the gate
        result["detail"] = f"{type(exc).__name__}: {exc}"
    return result


def audit_claim(claim: dict, repo: Path, head: str) -> dict:
    declared = claim.get("status", "unbacked")
    evidence = claim.get("evidence") or {}
    effective = declared
    reasons: list[str] = []
    warnings: list[str] = []
    checks: list[dict] = []

    if declared == "exempt":
        if not claim.get("reason"):
            effective = "broken"
            reasons.append("exempt claim has no reason")
    elif declared == "unbacked":
        reasons.append(claim.get("reason", "no command, artifact, or commit registered"))
    elif declared in ("backed", "partial", "contradicted"):
        artifact = evidence.get("artifact")
        expected_hash = evidence.get("artifact_sha256")
        command = evidence.get("command")
        commit = evidence.get("commit")
        if not command:
            effective = "partial"
            reasons.append("no command registered")
        if not artifact:
            effective = "broken"
            reasons.append("no artifact registered")
        else:
            artifact_path = (repo / artifact).resolve()
            if not artifact_path.is_file() or not artifact_path.is_relative_to(repo):
                effective = "broken"
                reasons.append(f"artifact not found in repo: {artifact}")
            else:
                actual_hash = sha256_file(artifact_path)
                if not expected_hash:
                    effective = "partial"
                    reasons.append("artifact hash not registered")
                elif actual_hash != expected_hash:
                    effective = "broken"
                    reasons.append(
                        f"artifact hash mismatch: expected {expected_hash}, got {actual_hash}"
                    )
                checks = [recompute(c, repo, artifact_path) for c in evidence.get("recompute", [])]
                if any(not c["ok"] for c in checks):
                    effective = "contradicted"
                    reasons.append("recompute did not match the registered value")
        if not commit:
            if effective == "backed":
                effective = "partial"
            reasons.append("no commit registered")
        elif not commit_reachable(repo, commit, head):
            effective = "broken"
            reasons.append(f"commit is not reachable from verified commit: {commit}")
        if evidence.get("inputs_committed") is False:
            warnings.append("claim inputs are not committed to this repository")
        if declared == "partial":
            if effective == "backed":
                effective = "partial"
            reasons.append(claim.get("reason") or evidence.get("reason") or "registered as partial")
        if declared == "contradicted":
            effective = "contradicted"
            reasons.append(claim.get("reason") or evidence.get("reason") or "registered as contradicted")
    else:
        effective = "broken"
        reasons.append(f"unknown status: {declared}")

    return {
        "id": claim["id"],
        "statement": claim.get("statement", ""),
        "declared_status": declared,
        "status": effective,
        "value_count": sum(len(values) for values in claim.get("values", {}).values()),
        "reasons": reasons,
        "warnings": warnings,
        "evidence": evidence,
        "checks": checks,
    }


def audit_file_digest(item: dict, repo: Path, source_texts: dict[str, str],
                      source_paths: dict[str, Path]) -> dict:
    source = item["source"]
    value = norm(item["value"])
    target_path = repo / item["target"]
    result = {
        "id": item["id"],
        "statement": item.get("statement", ""),
        "source": source,
        "value": value,
        "target": item["target"],
        "status": "broken",
        "reasons": [],
    }
    text = source_texts.get(source, "")
    if value not in text:
        result["reasons"].append("declared digest is not present in the source")
    if not target_path.is_file():
        result["reasons"].append(f"target file not found: {item['target']}")
        return result
    actual = sha256_file(target_path)
    result["actual_sha256"] = actual
    if actual == value:
        result["status"] = "backed"
    else:
        result["status"] = "contradicted"
        result["reasons"].append("declared digest does not match the target file")
    return result


def supporting_checks(repo: Path, source_texts: dict[str, str], source_paths: dict[str, Path]) -> list[dict]:
    checks: list[dict] = []

    def add(check_id: str, description: str, status: str, detail: str) -> None:
        checks.append(
            {"id": check_id, "description": description, "status": status, "detail": detail}
        )

    release_baseline = repo / "docs" / "release-baseline.json"
    add(
        "release-baseline-json",
        "docs/RELEASE_EVIDENCE.md names docs/release-baseline.json as the durable machine-readable record",
        "pass" if release_baseline.is_file() else "fail",
        "present" if release_baseline.is_file() else "missing",
    )

    runs_dir = repo / "scripts" / "measurement" / "runs"
    add(
        "measurement-runs",
        "site/index.html says every figure is recorded in scripts/measurement/runs/",
        "pass" if runs_dir.is_dir() else "fail",
        "present" if runs_dir.is_dir() else "missing",
    )

    documented_scripts = [
        "scripts/sajimora/verificationEvidence.cjs",
        "scripts/sajimora/checkVerification.cjs",
        "benchmarks/envelope-preparation/verification-pilot.cjs",
    ]
    missing = [p for p in documented_scripts if not (repo / p).is_file()]
    add(
        "documented-scripts",
        "docs/AGENT_VERIFICATION_GAPS.md names runnable qualification scripts",
        "pass" if not missing else "fail",
        f"missing: {', '.join(missing)}" if missing else "all present",
    )

    m0_path = repo / "docs" / "m0-baseline.json"
    if m0_path.is_file():
        try:
            m0 = json.loads(m0_path.read_text(encoding="utf-8"))
            commits = [line.split()[0] for line in m0.get("commits", [])]
            missing_commits = [c for c in commits if not commit_reachable(repo, c, head_commit(repo))]
            add(
                "m0-baseline-commits",
                "docs/m0-baseline.json commit list is reachable from HEAD",
                "pass" if not missing_commits else "fail",
                f"unreachable: {', '.join(missing_commits)}" if missing_commits else "all reachable",
            )
        except Exception as exc:  # noqa: BLE001
            add("m0-baseline-commits", "docs/m0-baseline.json commit list", "fail", str(exc))

    pdf = repo / "docs" / "Sajimora_Technical_Whitepaper.pdf"
    manifest = repo / "docs" / "publication-manifest.json"
    if pdf.is_file() and manifest.is_file():
        try:
            expected = json.loads(manifest.read_text(encoding="utf-8")).get("pdf_sha256")
            actual = sha256_file(pdf)
            add(
                "whitepaper-pdf-digest",
                "published PDF matches docs/publication-manifest.json",
                "pass" if expected == actual else "fail",
                f"expected {expected}, got {actual}",
            )
        except Exception as exc:  # noqa: BLE001
            add("whitepaper-pdf-digest", "published PDF digest", "fail", str(exc))

    whitepaper_md = repo / "docs" / "SAJIMORA_TECHNICAL_WHITEPAPER.md"
    if whitepaper_md.is_file():
        text = whitepaper_md.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"Document Cryptographic Digest \(SHA-256\):\*{0,2}\s*`([0-9a-f]{64})`", text)
        actual = sha256_file(whitepaper_md)
        if m:
            add(
                "whitepaper-md-digest",
                "SHA-256 printed inside the whitepaper matches the whitepaper markdown",
                "pass" if m.group(1) == actual else "fail",
                f"declared {m.group(1)}, got {actual}",
            )
        else:
            add("whitepaper-md-digest", "whitepaper self-digest", "fail", "digest not found")

    # The 20-API table in the whitepaper must add up to its own stated totals.
    if whitepaper_md.is_file():
        rows = []
        for line in whitepaper_md.read_text(encoding="utf-8", errors="replace").splitlines():
            if re.match(r"\|\s*\d+\s*\|", line):
                rows.append([cell.strip() for cell in line.strip("|").split("|")])
        if rows:
            def number(cell: str) -> int:
                return int(re.sub(r"[^0-9]", "", cell))
            grep = sum(number(r[2]) for r in rows)
            saj = sum(number(r[4]) for r in rows)
            calls = sum(int(re.match(r"\d+", r[5]).group(0)) for r in rows)
            total_line = next(
                (line for line in whitepaper_md.read_text(encoding="utf-8").splitlines()
                 if "**TOTAL**" in line and "20 Enterprise APIs" in line),
                "",
            )
            stated = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", total_line)]
            # stated is [20, 445785, 8477, 5963, 58]
            stated_grep = stated[1] if len(stated) >= 2 else None
            stated_saj = stated[3] if len(stated) >= 4 else None
            stated_calls = stated[4] if len(stated) >= 5 else None
            ok = (grep, saj, calls) == (stated_grep, stated_saj, stated_calls)
            add(
                "whitepaper-token-table-sums",
                "whitepaper 20-API table rows sum to the stated TOTAL row",
                "pass" if ok else "fail",
                f"rows sum to grep={grep:,}, sajimora={saj:,}, calls={calls}; "
                f"TOTAL states grep={stated_grep}, sajimora={stated_saj}, calls={stated_calls}; "
                f"row-derived reduction={(saj - grep) / grep * 100:.2f}%",
            )

    # The archived 20-API measurement log must sum to the published Sajimora total.
    token_logs = sorted((repo / "verification" / "artifacts").glob("**/measure_exact_tokens.log"))
    if token_logs:
        text = token_logs[-1].read_text(encoding="utf-8", errors="replace")
        tokens = [int(x) for x in re.findall(r"Exact Tokens:\s*(\d+)", text)]
        published = 5963
        add(
            "token-log-total",
            "archived measure_exact_tokens log sums to the published 5,963 Sajimora tokens",
            "pass" if sum(tokens) == published else "fail",
            f"log has {len(tokens)} rows summing to {sum(tokens):,}; published total is {published:,} "
            f"(delta {sum(tokens) - published:+,})",
        )

    # The site and whitepaper disagree on total call sites.
    bench_text = source_texts.get("site-benchmark", "")
    wp_text = source_texts.get("whitepaper-md", "")
    if bench_text and wp_text:
        add(
            "call-site-total-parity",
            "site benchmark and whitepaper agree on the 20-API call-site total",
            "pass" if ("54 Call Sites" not in bench_text or "58 call sites" not in wp_text) else "fail",
            "site says 54 Call Sites; whitepaper says 58 call sites; whitepaper rows sum to 58",
        )

    return checks


def head_commit(repo: Path) -> str:
    result = git(repo, "rev-parse", "HEAD")
    return result.stdout.strip() if result.returncode == 0 else ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--registry", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--report-only", action="store_true", help="write the report but exit 0")
    args = parser.parse_args()

    repo = args.repo.resolve()
    registry_path = args.registry or (repo / "verification" / "g9" / "claims.json")
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    head = head_commit(repo)
    prereg_path = repo / "verification" / "preregistration.v1.json"

    sources = registry["sources"]
    source_texts: dict[str, str] = {}
    source_paths: dict[str, Path] = {}
    source_records: list[dict] = []
    for source in sources:
        path = (repo / source["path"]).resolve()
        text = extract_text(path, source.get("kind", "text"))
        source_texts[source["id"]] = text
        source_paths[source["id"]] = path
        source_records.append(
            {
                "id": source["id"],
                "path": source["path"],
                "kind": source.get("kind", "text"),
                "sha256": sha256_file(path),
            }
        )

    occurrences: dict[tuple[str, str], dict] = {}
    for source_id, text in source_texts.items():
        for start, end, value in extract_values(text):
            key = (source_id, value)
            entry = occurrences.setdefault(
                key, {"source": source_id, "value": value, "count": 0, "contexts": []}
            )
            entry["count"] += 1
            if len(entry["contexts"]) < 3:
                context = re.sub(r"\s+", " ", text[max(0, start - 80):min(len(text), end + 80)]).strip()
                entry["contexts"].append(context)

    coverage: dict[tuple[str, str], str] = {}
    duplicate_errors: list[str] = []
    stale_errors: list[str] = []
    pattern_coverage: dict[str, int] = {}

    def register(source_id: str, value: str, owner: str) -> None:
        key = (source_id, norm(value))
        if key in coverage:
            duplicate_errors.append(f"{key[0]} {key[1]!r} covered by {coverage[key]} and {owner}")
            return
        if key not in occurrences:
            stale_errors.append(f"{owner}: {source_id} no longer contains {key[1]!r}")
            return
        coverage[key] = owner

    def register_patterns(entry: dict, owner: str) -> None:
        for source_id, patterns in entry.get("patterns", {}).items():
            for pattern in patterns:
                regex = re.compile(pattern, re.IGNORECASE)
                matched_any = 0
                for key in occurrences:
                    if key[0] != source_id or not regex.fullmatch(key[1]):
                        continue
                    matched_any += 1
                    if key in coverage:
                        continue
                    coverage[key] = owner
                    pattern_coverage[owner] = pattern_coverage.get(owner, 0) + 1
                if matched_any == 0:
                    stale_errors.append(f"{owner}: pattern {pattern!r} matches nothing in {source_id}")

    for claim in registry.get("claims", []):
        for source_id, values in claim.get("values", {}).items():
            for value in values:
                register(source_id, value, claim["id"])
        if claim.get("patterns") and claim.get("status") == "backed":
            duplicate_errors.append(f"{claim['id']}: backed claims must use exact values, not patterns")
        register_patterns(claim, claim["id"])
    for exemption in registry.get("exemptions", []):
        for source_id, values in exemption.get("values", {}).items():
            for value in values:
                register(source_id, value, exemption["id"])
        register_patterns(exemption, exemption["id"])

    unclassified = [entry for key, entry in occurrences.items() if key not in coverage]
    claim_results = [audit_claim(claim, repo, registry.get("verified_commit", head))
                     for claim in registry.get("claims", [])]
    digest_results = [
        audit_file_digest(item, repo, source_texts, source_paths)
        for item in registry.get("file_digests", [])
    ]
    checks = supporting_checks(repo, source_texts, source_paths)

    counts = Counter(result["status"] for result in claim_results)
    digest_counts = Counter(result["status"] for result in digest_results)
    failing_claim_statuses = {"unbacked", "partial", "broken", "contradicted"}
    failing_claims = [r for r in claim_results if r["status"] in failing_claim_statuses]
    failing_digests = [r for r in digest_results if r["status"] != "backed"]
    failing_checks = [c for c in checks if c["status"] == "fail"]
    gate_pass = not (
        failing_claims
        or failing_digests
        or failing_checks
        or unclassified
        or stale_errors
        or duplicate_errors
    )

    report = {
        "gate": "G9",
        "spec": "Sajimora Verification Harness Spec, Draft v1, 2026-11-03",
        "status": "PASS" if gate_pass else "FAIL",
        "verified_commit": registry.get("verified_commit", head),
        "head": head,
        "registry": str(registry_path.relative_to(repo)),
        "registry_sha256": sha256_file(registry_path),
        "preregistration_sha256": sha256_file(prereg_path) if prereg_path.is_file() else None,
        "sources": source_records,
        "counts": {
            "claim_entries": len(claim_results),
            "exemption_entries": len(registry.get("exemptions", [])),
            "backed": counts.get("backed", 0),
            "partial": counts.get("partial", 0),
            "unbacked": counts.get("unbacked", 0),
            "exempt_claim_groups": counts.get("exempt", 0),
            "broken": counts.get("broken", 0),
            "contradicted": counts.get("contradicted", 0),
            "scan_occurrences": sum(entry["count"] for entry in occurrences.values()),
            "distinct_occurrences": len(occurrences),
            "unclassified_distinct": len(unclassified),
            "unclassified_occurrences": sum(entry["count"] for entry in unclassified),
            "stale_registry_entries": len(stale_errors),
            "duplicate_coverage_errors": len(duplicate_errors),
            "file_digests": len(digest_results),
            "file_digests_backed": digest_counts.get("backed", 0),
            "supporting_checks_failed": len(failing_checks),
        },
        "pattern_coverage": pattern_coverage,
        "claims": claim_results,
        "file_digests": digest_results,
        "supporting_checks": checks,
        "unclassified": sorted(
            unclassified, key=lambda entry: (entry["source"], -entry["count"], entry["value"])
        ),
        "errors": {
            "stale": stale_errors,
            "duplicate_coverage": duplicate_errors,
        },
    }

    out = args.out.resolve() if args.out else (
        repo / "verification" / "artifacts" / "g9" / datetime_stamp()
    )
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "report.json"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path = out / "report.md"
    md_path.write_text(render_markdown(report), encoding="utf-8")

    print(
        f"G9 {report['status']}: {len(failing_claims)} failing claims, "
        f"{len(failing_digests)} failing digests, {len(failing_checks)} failing checks, "
        f"{len(unclassified)} unclassified values; report {json_path}"
    )
    return 0 if report["status"] == "PASS" or args.report_only else 1


def datetime_stamp() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def render_markdown(report: dict) -> str:
    lines: list[str] = []
    lines.append(f"# G9 claim audit — {report['status']}")
    lines.append("")
    lines.append(f"Verified commit: `{report['verified_commit']}`")
    lines.append(f"Registry: `{report['registry']}` (sha256 `{report['registry_sha256']}`)")
    lines.append(f"Preregistration: sha256 `{report['preregistration_sha256']}`")
    lines.append("")
    c = report["counts"]
    lines.append(
        "| metric | value |\n|---|---:|\n"
        f"| claim entries | {c['claim_entries']} |\n"
        f"| exemption entries | {c['exemption_entries']} |\n"
        f"| backed | {c['backed']} |\n"
        f"| partial | {c['partial']} |\n"
        f"| unbacked | {c['unbacked']} |\n"
        f"| exempt claim groups | {c['exempt_claim_groups']} |\n"
        f"| contradicted | {c['contradicted']} |\n"
        f"| broken | {c['broken']} |\n"
        f"| unclassified distinct values | {c['unclassified_distinct']} |\n"
        f"| unclassified occurrences | {c['unclassified_occurrences']} |\n"
        f"| stale registry entries | {c['stale_registry_entries']} |\n"
        f"| supporting checks failed | {c['supporting_checks_failed']} |"
    )
    lines.append("")
    lines.append("## Claims")
    lines.append("")
    lines.append("| id | status | values | reasons / evidence |")
    lines.append("|---|---|---:|---|")
    for result in report["claims"]:
        reason = "; ".join(result["reasons"]) if result["reasons"] else "—"
        if result["warnings"]:
            reason += " (warnings: " + "; ".join(result["warnings"]) + ")"
        lines.append(
            f"| `{result['id']}` | **{result['status']}** | {result['value_count']} | {reason} |"
        )
    if report["file_digests"]:
        lines.append("")
        lines.append("## File digests")
        lines.append("")
        lines.append("| id | status | detail |")
        lines.append("|---|---|---|")
        for result in report["file_digests"]:
            detail = "; ".join(result["reasons"]) or result.get("actual_sha256", "")
            lines.append(f"| `{result['id']}` | **{result['status']}** | {detail} |")
    lines.append("")
    lines.append("## Supporting checks")
    lines.append("")
    lines.append("| id | status | detail |")
    lines.append("|---|---|---|")
    for check in report["supporting_checks"]:
        lines.append(f"| `{check['id']}` | **{check['status']}** | {check['detail']} |")
    if report["unclassified"]:
        lines.append("")
        lines.append("## Unclassified values (top 40)")
        lines.append("")
        lines.append("| source | value | occurrences | context |")
        lines.append("|---|---|---:|---|")
        for entry in report["unclassified"][:40]:
            context = entry["contexts"][0].replace("|", "\\|") if entry["contexts"] else ""
            lines.append(
                f"| {entry['source']} | `{entry['value']}` | {entry['count']} | {context} |"
            )
    if report["errors"]["stale"] or report["errors"]["duplicate_coverage"]:
        lines.append("")
        lines.append("## Registry errors")
        lines.append("")
        for error in report["errors"]["stale"] + report["errors"]["duplicate_coverage"]:
            lines.append(f"- {error}")
    lines.append("")
    lines.append(
        "G9 passes only when every claim is backed or exempt, every scanned number is "
        "classified, every artifact hash matches, and every referenced commit is reachable."
    )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
