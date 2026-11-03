# Primary large-repository production coverage benchmark

User selection requirement: replace the groceries pilot with a public repository
containing very large frontend and backend source, and measure realistic advisory
coverage independently of F0. Groceries does not count toward this release gate.

Selected repository: https://github.com/liferay/liferay-portal

Pinned revision: ac02feca514d0c84f7f68e7868af46309ee55804

This is a single large frontend/backend benchmark, not a claim that Liferay is
the largest public repository. Its pinned tree contains 62,682 Java files and
more than 15,000 JS/TS files. Actual measured size belongs in source-size.json
and cloc-source.json; file counts must not be substituted for code-line counts.

Downloaded source is an isolated workspace benchmark. Git metadata pins the
revision; the matching archive provides source efficiently. No repository build,
application startup or full Sajimora coverage campaign is implied by downloading
and counting source. The checkout contains selected source extensions only.

Reproduction:

1. Fetch the pinned Git tree and matching codeload archive.
2. Run extract-source.py with Python, then measure-source.cjs with Node.
3. Run cloc 2.10 over Java/JS/JSX/TS/TSX/JSP source, excluding .git, with JSON output
   and --skip-uniqueness so repeated tracked source is accounted explicitly.

source-size.json reports physical and nonblank physical lines, which include
comments. cloc-source.json separates blank, comment and code lines. Java and
JS/TS totals include test/tool/generated source. Test-path, generation-marker and
main-web-resource flags are preliminary cohort indicators; they are not a
complete verified handwritten/generated partition. Report these cohorts separately
when constructing the actual obligation ledger. Do not exclude unsupported API
styles or consumers merely to make the percentage fall below 5%.

Main backend headless API patterns use REST Builder/JAX-RS; frontend modules
include React and TS/JS. The current Spring MVC-only extractor requires new
profiles/adapters for this benchmark. Unsupported obligations remain unknown
and counted. The next stage inventories endpoint/consumer obligations and
module boundaries, then runs whole-benchmark advisory coverage with per-cohort
breakdowns and controlled source changes. The production gate remains unqualified.
