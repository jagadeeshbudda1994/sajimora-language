import sys, json
from pathlib import Path
sys.path.insert(0, r"E:/sajimora/verification/g9")
import audit_g9 as a

repo = Path(r"E:/sajimora")
specs = [
    ("site-index", "site/index.html", "html"),
    ("site-benchmark", "site/benchmark.html", "html"),
    ("site-whitepaper", "site/whitepaper.html", "html"),
    ("whitepaper-md", "docs/SAJIMORA_TECHNICAL_WHITEPAPER.md", "text"),
    ("patent-md", "patent_deliverables/Sajimora_Comprehensive_Provisional_Specification_Revision.md", "text"),
]
v = {sid: {val for _, _, val in a.extract_values(a.extract_text(repo / rel, kind))} for sid, rel, kind in specs}

claims = []


def claim(i, st, vals, status="unbacked", evidence=None, reason=None):
    c = {"id": i, "statement": st, "values": {k: sorted(x) for k, x in vals.items() if x}, "status": status}
    if evidence:
        c["evidence"] = evidence
    if reason:
        c["reason"] = reason
    claims.append(c)
    return c


HEAD = "769912dd4298e8dad5fb0732fbc1140dee676e7b"
claim(
    "tb-endpoints-841",
    "ThingsBoard exposes 841 distinct Spring endpoints.",
    {"site-index": {"841 distinct Spring endpoints", "841 Distinct Java Endpoints", "841 distinct endpoints"}},
    "backed",
    {
        "command": "sajimora extract-backend --repo <thingsboard> --java-root application/src/main/java --out backend.json",
        "artifact": "fixtures/measurement/tb-backend-application.json",
        "artifact_sha256": "81a37f72761b50a9d48c94e39d48cb88e7a29cf02df9b185f9efb7050860da4a",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [{"kind": "json_distinct_count", "path": ["payload", "endpoints"],
                       "keys": [["identity", "httpMethod"], ["identity", "normalizedRoute", "rawPath"]],
                       "expected": 841}],
        "notes": "The artifact is committed; the ThingsBoard checkout that produced it is not. Distinct count is computed from the sealed artifact.",
    },
)
claim(
    "tb-clients-687",
    "ThingsBoard ui-ngx yields 687 TypeScript client contracts.",
    {"site-index": {"687 TypeScript contracts"}},
    "backed",
    {
        "command": "sajimora extract-frontend --repo <thingsboard> --ts-root ui-ngx/src --service-id frontend-service --target-service-id thingsboard --out frontend.json",
        "artifact": "fixtures/measurement/shape-lane-tb-fe-final.json",
        "artifact_sha256": "afd8c95d546acc581eb0cf091da824386f410284c7bfe8ea6eff599cee95f80b",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [{"kind": "json_length", "path": ["payload", "clientContracts"], "expected": 687}],
    },
)
claim(
    "tb-clients-690",
    "The same ThingsBoard lane also yields 690 client contracts on the application-scoped artifact.",
    {"site-index": {"690 TypeScript Consumer Contracts", "690 client contracts"}},
    "backed",
    {
        "command": "sajimora extract-frontend --repo <thingsboard> --ts-root ui-ngx/src --service-id frontend-service --target-service-id thingsboard --out frontend.json",
        "artifact": "fixtures/measurement/tb-fe-application-p0fix.json",
        "artifact_sha256": "ecc75d3c2447b032f6dd2eaccd08f85ea8ddbd4580e434d319b6efae21778033",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [{"kind": "json_length", "path": ["payload", "clientContracts"], "expected": 690}],
        "notes": "The site uses both 687 and 690 in different places; both are recomputable, but the page does not say which artifact each number comes from.",
    },
)
claim(
    "tb-records-1669",
    "ThingsBoard contains 1,669 contract records (887 responses + 782 requests).",
    {"site-index": {"1,669 contract records", "1,669", "887", "782"}},
    "contradicted",
    {
        "command": "sajimora extract-backend --repo <thingsboard> --java-root application/src/main/java --out backend.json",
        "artifact": "fixtures/measurement/tb-backend-application.json",
        "artifact_sha256": "81a37f72761b50a9d48c94e39d48cb88e7a29cf02df9b185f9efb7050860da4a",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [
            {"kind": "json_length", "path": ["payload", "endpoints"], "expected": 1669},
            {"kind": "json_count_where", "path": ["payload", "endpoints"], "field": ["identity", "direction"],
             "equals": "RESPONSE", "expected": 887},
            {"kind": "json_count_where", "path": ["payload", "endpoints"], "field": ["identity", "direction"],
             "equals": "REQUEST", "expected": 782},
        ],
        "reason": "The committed artifact has 1,665 records (887 responses + 778 requests), not 1,669 (887 + 782).",
    },
)
claim(
    "site-shape-coverage",
    "ThingsBoard shape coverage is 81.4% of 9,318 leaf positions, with 128 of 690 roots fully shaped.",
    {"site-index": {"9,318", "81.4%", "128 of 690"}},
    "unbacked",
    reason="No committed artifact yields 9,318 positions, 81.4%, or 128 of 690. final-pair.json reports 14,039 positions, 92.3%, and 290 of 687 on a different artifact.",
)
claim(
    "grocery-abstention",
    "Groceries frontend abstains on 32 of 35 contracts; 3 are traversal-complete.",
    {"site-index": {"32 of 35", "3 traversal-complete", "32 fail-closed"}},
    "backed",
    {
        "command": "sajimora extract-frontend --repo <groceries> --ts-root <ts-root> --service-id frontend-service --target-service-id groceries --out frontend.json",
        "artifact": "fixtures/measurement/grocery-fe-latest.json",
        "artifact_sha256": "1bf151e37f40807544a9c230a8a073bb5e6baf54edb8cc4222d281301448ec39",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [
            {"kind": "json_length", "path": ["payload", "clientContracts"], "expected": 35},
            {"kind": "json_count_where", "path": ["payload", "clientContracts"],
             "field": ["consumerTraversalComplete"], "equals": True, "expected": 3},
            {"kind": "json_count_where", "path": ["payload", "clientContracts"],
             "field": ["unresolvedEvidence"], "expected": 32},
        ],
    },
)
claim(
    "site-tb-performance",
    "ThingsBoard extraction timing and memory claims (1,354/5,479/2,280 files; 12 MB; 112/182-184/346 MB).",
    {"site-index": {"1,354", "5,479", "2,280", "346 MB", "112 MB", "182", "184 MB", "12 MB", "8 s", "8.2 s", "10 s", "10.4 s", "26.7 s"}},
    "unbacked",
    reason="scripts/measurement/runs/ does not exist; no committed run log or machine-readable timing artifact backs these values.",
)
claim(
    "site-autohealer",
    "Auto-healer and regression-suite claims (28 call sites, 7 suites, 73 suites, 15 minutes, 3 automated contract checks).",
    {"site-index": {"28 broken test call sites", "7 suites", "73 formal regression suites", "15 minutes", "50ms"}},
    "unbacked",
    reason="No artifact or command is cited for the auto-healer counts or the 73-suite claim.",
)
claim(
    "determinism-100",
    "The whitepaper claims a 100% deterministic gate and 100% exact semantic precision.",
    {"site-whitepaper": {"100%"}, "whitepaper-md": {"100%"}},
    "unbacked",
    reason="100% is presented as a measured rate; no deterministic-run artifact or precision oracle is cited.",
)
claim(
    "whitepaper-architecture",
    "Whitepaper architecture claim of 50 MB peak memory.",
    {"whitepaper-md": {"50 MB"}},
    "unbacked",
    reason="No command or artifact is cited in the whitepaper for the 50 MB figure.",
)
claim(
    "benchmark-1000-repos",
    "The benchmark page presents a 1,000-repository evaluation index with 48,290 endpoints and 142,810 DTOs.",
    {"site-benchmark": {"1,000 Real-World Enterprise Repositories", "1,000 Repositories", "1,000", "48,290", "142,810", "45 MB"}},
    "unbacked",
    reason="The page itself calls this a target evaluation index, not a measured result; no run artifact exists.",
)
claim(
    "benchmark-roi-calculator",
    "AI token and dollar savings calculator values (99.7%/99.8%, 75,000/65 tokens, $0.35-$0.90/$0.0004, $33,750/mo, $405,000/yr, 10x, 3.8 ms).",
    {"site-benchmark": {"99.7%", "75,000 raw source tokens", "75,000", "25 full files", "$0.35", "$0.90",
                        "65 exact tokens", "65 tokens", "3.8 ms", "$0.0004", "99.8%", "$3.00", "$2.50", "$15.00",
                        "5,000 queries", "500", "10,000", "50,000", "11.25 Billion", "$33,750", "$405,000",
                        "10x", "82400", "22 Files", "74935"}},
    "unbacked",
    reason="Calculator inputs and simulated telemetry, not measured agent runs. No end-to-end token/cost artifact is cited.",
)
sb_1000 = {"1,000 Real-World Enterprise Repositories", "1,000 Repositories", "1,000", "48,290", "142,810", "45 MB"}
sb_roi = {"99.7%", "75,000 raw source tokens", "75,000", "25 full files", "$0.35", "$0.90", "65 exact tokens",
          "65 tokens", "3.8 ms", "$0.0004", "99.8%", "$3.00", "$2.50", "$15.00", "5,000 queries", "500",
          "10,000", "50,000", "11.25 Billion", "$33,750", "$405,000", "10x", "82400", "22 Files", "74935"}
sb_exempt = {"2026", "8 featured enterprise repos", "0 MB Sample Reconciled Endpoints", "1/1"}
sb_table = v["site-benchmark"] - sb_1000 - sb_roi - sb_exempt
claim(
    "benchmark-20-api-table",
    "The benchmark page 20-API token table, its 54-call-site total, and the 98.66% reduction.",
    {"site-benchmark": sb_table},
    "unbacked",
    reason="The table has no committed grep-side measurement. Its call-site total is 54 while the whitepaper table rows sum to 58; the page also shows cumulative cache columns that do not reproduce the totals.",
)
sw_exempt = {"2026", "256", "102", "100%", "5.6 Publication record"}
md_exempt = {"2026", "256", "100%", "2.1 The Route", "50 MB", "5.6 Publication Record"}
claim(
    "whitepaper-token-table",
    "The whitepaper 20-API table (445,785 grep tokens, 5,963 Sajimora tokens, 98.66%, 58 call sites).",
    {"site-whitepaper": v["site-whitepaper"] - sw_exempt, "whitepaper-md": v["whitepaper-md"] - md_exempt},
    "contradicted",
    {
        "command": "cargo test -p sajimora-mcp --test measure_exact_tokens -- --nocapture",
        "artifact": "verification/artifacts/g9/2026-11-03/measure_exact_tokens.log",
        "artifact_sha256": "0347b7f01fec6616721ebaff669cd98ab16775fd3664c602f3c953325b0722d1",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [{"kind": "regex_sum", "pattern": r"Exact Tokens:\s*(\d+)", "expected": 5963}],
        "reason": "The archived 20-row log sums to 5,962 Sajimora tokens, not 5,963. The whitepaper rows sum to 401,740 grep tokens and 5,962 Sajimora tokens, not 445,785/5,963, so the row-derived reduction is -98.52%, not -98.66%. The test also approximates tokens as characters/3.85 and reads untracked inputs.",
    },
)
zod = {"234,458 ms", "234.5 seconds", "307,200 bytes", "140,953.55 ms", "140.95 seconds", "150.57 MB",
       "3,171.99 MB", "2,873.74 MB", "126,128,128 bytes", "126.13 MB", "46,739,488 bytes", "46.74 MB",
       "15.3851 ms", "126,992,384 bytes", "127.0 MB", "47,422,592 bytes", "47.4 MB", "68.7 MB", "6.5964 ms",
       "127,590,400 bytes", "127.6 MB", "47,964,728 bytes", "48.0 MB", "5.0240 ms", "128,098,304 bytes",
       "128.1 MB", "48,428,360 bytes", "48.4 MB", "128.10 MB", "48,428,648 bytes", "48.43 MB", "38,977,960 bytes",
       "38.98 MB", "129,277,952 bytes", "129.28 MB", "3.17 GB", "20ms"}
claim(
    "grocery-shape",
    "Groceries has one fully-shaped response.",
    {"site-index": {"1 fully-shaped"}},
    "unbacked",
    reason="No committed artifact records a fully-shaped grocery response count; grocery-fe-latest.json has 35 client contracts but exposes no fully-shaped aggregate.",
)
claim(
    "patent-zod-benchmark",
    "Patent Benchmark A: Zod cold ingest and warm query measurements.",
    {"patent-md": zod},
    "partial",
    {
        "command": "<not recorded in repository>",
        "artifact": "patent_deliverables/evidence/phase5-patent-evidence.json",
        "artifact_sha256": "9fe3253c00abc490c1f2dc840e66474ad605341944a351ca08bdd2a2aa2acc62",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [
            {"kind": "json_value", "path": ["phases", "ingestion", "durationMs"], "expected": 140953.5483},
            {"kind": "json_value", "path": ["phases", "warm", "runs", 0, "durationMs"], "expected": 15.3851},
            {"kind": "json_value", "path": ["phases", "warm", "after", "rss"], "expected": 128098304},
            {"kind": "json_value", "path": ["phases", "ingestion", "after", "rss"], "expected": 3171995648},
        ],
        "reason": "The JSON artifact matches the quoted values, but the producing command and the Zod checkouts are not in this repository.",
    },
)
claim(
    "patent-911-benchmark",
    "Patent Benchmark B: 911-query conservation suite.",
    {"patent-md": {"911", "911 multi-revision query pairs", "911 queries", "2,673", "1,814", "1,775", "422",
                   "130", "359", "560", "61.5%", "351 non-matching queries", "6 worker threads", "88.6 minutes",
                   "5,316,000 ms", "28.1 minutes", "1,686,000 ms", "3.15x"}},
    "partial",
    {
        "command": "<not recorded in repository>",
        "artifact": "patent_deliverables/evidence/phase6-production-evidence.json",
        "artifact_sha256": "3e13a056cab619c8b506efbbe7195db4b52a412a7f333024ed3c4dd196da93eb",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [
            {"kind": "json_value", "path": ["workload", "totalQueries"], "expected": 911},
            {"kind": "json_value", "path": ["conservation", "generatedObligations"], "expected": 2673},
            {"kind": "json_value", "path": ["resultsSummary", "passRate"], "expected": "61.5%"},
            {"kind": "json_value", "path": ["workload", "speedupFactor"], "expected": 3.15},
        ],
        "reason": "The JSON artifact matches the quoted totals, but the producing command and the 911-query suite are not in this repository.",
    },
)
claim(
    "patent-thingsboard-benchmark",
    "Patent Benchmark D: native ThingsBoard cold extraction (13,866 files, 3.79 s, 44.53 MB, 1,461 endpoints).",
    {"patent-md": {"13,866 source files", "11,587 Java source files", "1,461 Spring Boot REST controller endpoints",
                   "2,279 TypeScript client files", "1,200 non-HTTP", "4,886 ms", "1,425 ms", "3.43x", "13,866 files",
                   "3.79 seconds", "4.15 seconds", "44.53 MB", "46,694,400 bytes", "50 MB", "10,000"}},
    "partial",
    {
        "command": "<not recorded in repository>",
        "artifact": "patent_deliverables/evidence/phase7-native-thingsboard-evidence.json",
        "artifact_sha256": "46a9f05795651cbe011193bd721edd08fc7c95a20e876634fed5862676a9360a",
        "commit": HEAD,
        "inputs_committed": False,
        "recompute": [
            {"kind": "json_value", "path": ["workload_characteristics", "total_files_scanned"], "expected": 13866},
            {"kind": "json_value", "path": ["workload_characteristics", "total_backend_endpoints_extracted"], "expected": 1461},
            {"kind": "json_value", "path": ["performance_metrics", "total_cold_extraction_wall_clock_ms"], "expected": 3792},
            {"kind": "json_value", "path": ["performance_metrics", "peak_resident_set_size_mb"], "expected": 44.53},
        ],
        "reason": "The JSON artifact matches 13,866 files, 1,461 endpoints, 3.79 s and 44.53 MB, but the producing command and the pinned ThingsBoard checkout are not in this repository.",
    },
)
claim(
    "patent-fullstack-benchmark",
    "Patent Benchmark C: 138-file fullstack app, 86 response schemas, 54 property suites, 54/54 passing, 100%.",
    {"patent-md": {"138 source files", "86 of 86", "54 property test suites", "54/54", "100%", "4.54s"}},
    "unbacked",
    reason="No committed artifact or command backs Benchmark C.",
)
claim(
    "patent-80-percent",
    "Patent claim that over 80% of files do not declare or consume network interfaces.",
    {"patent-md": {"80%"}},
    "unbacked",
    reason="No artifact measures the 80% share.",
)
claim(
    "patent-4gb",
    "Patent comparison uses a 4 GB conventional memory figure.",
    {"patent-md": {"4 GB"}},
    "unbacked",
    reason="No artifact records a 4 GB conventional baseline.",
)

exemptions = []


def ex(i, vals, reason):
    exemptions.append({"id": i, "values": {k: sorted(x) for k, x in vals.items() if x}, "reason": reason})


ex("site-nav-fragment", {"site-index": {"000"}},
   'Navigation label fragment from "New1,000-Repo Benchmark"; not a standalone claim.')
ex("site-standards-refs", {"site-index": {"8785", "8785 Sealed Digests Contract", "256"}},
   "RFC 8785 and SHA-256 standard identifiers, not measurements.")
ex("site-dates-and-machine", {"site-index": {"2026", "2027", "25 against the checked-out public repositories", "15.3 GB", "26200", "01 Tree-sitter"}},
   "Publication years, a date fragment, and the benchmark machine specification.")
ex("site-illustrative-demo", {"site-index": {"93 endpoints", "36 client contracts", "35 client contracts", "100%", "0.04s", "0.82s", "1.05s", "1.91s", "2s", "60s"}},
   "CI simulator narrative clearly labelled Live Simulation; not a product measurement.")
ex("benchmark-illustrative-ui", {"site-benchmark": {"2026", "8 featured enterprise repos", "0 MB Sample Reconciled Endpoints", "1/1"}},
   "Publication year and zero/placeholder values in the interactive UI.")
ex("site-whitepaper-refs", {"site-whitepaper": {"2026", "256", "102", "5.6 Publication record"}},
   "Publication year, SHA-256, 35 U.S.C. § 102, and a section number.")
ex("whitepaper-refs", {"whitepaper-md": {"2026", "256", "2.1 The Route", "5.6 Publication Record"}},
   "Publication year, SHA-256, section numbers.")
ex("patent-statutory-and-machine", {"patent-md": {"1970", "39 of 1970", "2003", "522315", "121", "9032527546",
                                                  "2026", "16 GB", "254.21", "18 TypeScript frontend client"}},
   "Statutory years, postal code, phone number, publication year, RAM, V8 version, and React major version.")
ex("patent-figure-numerals", {"patent-md": {"300", "302", "304", "306", "308", "310", "312", "314", "316", "114", "118", "320"}},
   "Figure reference numerals, not measurements.")
ex("patent-section-and-hash", {"patent-md": {"256", "256 digest of contract", "9.1 Persistent Storage Schema",
                                             "9.6 Cache-Friendly Byte", "9.7 Cross-Language Nominal-to-Structural Wire Schema",
                                             "9.9 Autonomous AST Test", "9.11 Ed25519 Cryptographic Contract", "9.4 Compiler-State", "9.8 In-Tree"}},
   "Section numbers and SHA-256 references.")
ex("patent-budget-and-example", {"patent-md": {"50 ms per method", "1042", "403"}},
   "Configured execution budget and illustrative JSON example values, not measurements.")

registry = {
    "schema": "sajimora-claim-registry/v1",
    "spec": "Sajimora Verification Harness Spec, Draft v1, 2026-11-03",
    "verified_commit": HEAD,
    "sources": [
        {"id": "site-index", "path": "site/index.html", "kind": "html"},
        {"id": "site-benchmark", "path": "site/benchmark.html", "kind": "html"},
        {"id": "site-whitepaper", "path": "site/whitepaper.html", "kind": "html"},
        {"id": "whitepaper-md", "path": "docs/SAJIMORA_TECHNICAL_WHITEPAPER.md", "kind": "text"},
        {"id": "patent-md", "path": "patent_deliverables/Sajimora_Comprehensive_Provisional_Specification_Revision.md", "kind": "text"},
    ],
    "claims": claims,
    "exemptions": exemptions,
    "file_digests": [
        {
            "id": "whitepaper-md-digest",
            "statement": "The SHA-256 printed inside the whitepaper matches the whitepaper markdown.",
            "source": "whitepaper-md",
            "value": "86c023acd67d8a86b6132c39f4868edc5fa57b76dd21a437f659526a3a64c7c6",
            "target": "docs/SAJIMORA_TECHNICAL_WHITEPAPER.md",
        }
    ],
}

covered = {}
for c in claims + exemptions:
    for sid, vals in c["values"].items():
        for val in vals:
            if val not in v[sid]:
                print("STALE", c["id"], sid, repr(val))
            covered[(sid, val)] = c["id"]
left = {sid: sorted(vals - {val for (s, val) in covered if s == sid}) for sid, vals in v.items()}
for sid, vals in left.items():
    print("LEFTOVER", sid, len(vals), vals[:30])

Path(r"E:/sajimora/verification/g9/claims.json").write_text(
    json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print("claims", len(claims), "exemptions", len(exemptions))
