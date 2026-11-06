# G9 claim audit — FAIL

Verified commit: `769912dd4298e8dad5fb0732fbc1140dee676e7b`
Registry: `verification\g9\claims.json` (sha256 `da2ba32ba79467bed3a6aff004f2fec34f110c62b7c7a48b845016904b1a627c`)
Preregistration: sha256 `949dc350ac1b84fb26a5c50b9b26ac5d11676e8456a449ebb65f267768fe89e6`

| metric | value |
|---|---:|
| claim entries | 21 |
| exemption entries | 11 |
| backed | 4 |
| partial | 3 |
| unbacked | 12 |
| exempt claim groups | 0 |
| contradicted | 2 |
| broken | 0 |
| unclassified distinct values | 0 |
| unclassified occurrences | 0 |
| stale registry entries | 0 |
| supporting checks failed | 8 |

## Claims

| id | status | values | reasons / evidence |
|---|---|---:|---|
| `tb-endpoints-841` | **backed** | 3 | — (warnings: claim inputs are not committed to this repository) |
| `tb-clients-687` | **backed** | 1 | — (warnings: claim inputs are not committed to this repository) |
| `tb-clients-690` | **backed** | 2 | — (warnings: claim inputs are not committed to this repository) |
| `tb-records-1669` | **contradicted** | 4 | recompute did not match the registered value; The committed artifact has 1,665 records (887 responses + 778 requests), not 1,669 (887 + 782). (warnings: claim inputs are not committed to this repository) |
| `site-shape-coverage` | **unbacked** | 3 | No committed artifact yields 9,318 positions, 81.4%, or 128 of 690. final-pair.json reports 14,039 positions, 92.3%, and 290 of 687 on a different artifact. |
| `grocery-abstention` | **backed** | 3 | — (warnings: claim inputs are not committed to this repository) |
| `site-tb-performance` | **unbacked** | 13 | scripts/measurement/runs/ does not exist; no committed run log or machine-readable timing artifact backs these values. |
| `site-autohealer` | **unbacked** | 5 | No artifact or command is cited for the auto-healer counts or the 73-suite claim. |
| `determinism-100` | **unbacked** | 2 | 100% is presented as a measured rate; no deterministic-run artifact or precision oracle is cited. |
| `whitepaper-architecture` | **unbacked** | 1 | No command or artifact is cited in the whitepaper for the 50 MB figure. |
| `benchmark-1000-repos` | **unbacked** | 6 | The page itself calls this a target evaluation index, not a measured result; no run artifact exists. |
| `benchmark-roi-calculator` | **unbacked** | 25 | Calculator inputs and simulated telemetry, not measured agent runs. No end-to-end token/cost artifact is cited. |
| `benchmark-20-api-table` | **unbacked** | 129 | The table has no committed grep-side measurement. Its call-site total is 54 while the whitepaper table rows sum to 58; the page also shows cumulative cache columns that do not reproduce the totals. |
| `whitepaper-token-table` | **contradicted** | 141 | recompute did not match the registered value; The archived 20-row log sums to 5,962 Sajimora tokens, not 5,963. The whitepaper rows sum to 401,740 grep tokens and 5,962 Sajimora tokens, not 445,785/5,963, so the row-derived reduction is -98.52%, not -98.66%. The test also approximates tokens as characters/3.85 and reads untracked inputs. (warnings: claim inputs are not committed to this repository) |
| `grocery-shape` | **unbacked** | 1 | No committed artifact records a fully-shaped grocery response count; grocery-fe-latest.json has 35 client contracts but exposes no fully-shaped aggregate. |
| `patent-zod-benchmark` | **partial** | 37 | The JSON artifact matches the quoted values, but the producing command and the Zod checkouts are not in this repository. (warnings: claim inputs are not committed to this repository) |
| `patent-911-benchmark` | **partial** | 18 | The JSON artifact matches the quoted totals, but the producing command and the 911-query suite are not in this repository. (warnings: claim inputs are not committed to this repository) |
| `patent-thingsboard-benchmark` | **partial** | 15 | The JSON artifact matches 13,866 files, 1,461 endpoints, 3.79 s and 44.53 MB, but the producing command and the pinned ThingsBoard checkout are not in this repository. (warnings: claim inputs are not committed to this repository) |
| `patent-fullstack-benchmark` | **unbacked** | 6 | No committed artifact or command backs Benchmark C. |
| `patent-80-percent` | **unbacked** | 1 | No artifact measures the 80% share. |
| `patent-4gb` | **unbacked** | 1 | No artifact records a 4 GB conventional baseline. |

## File digests

| id | status | detail |
|---|---|---|
| `whitepaper-md-digest` | **contradicted** | declared digest does not match the target file |

## Supporting checks

| id | status | detail |
|---|---|---|
| `release-baseline-json` | **fail** | missing |
| `measurement-runs` | **fail** | missing |
| `documented-scripts` | **fail** | missing: scripts/sajimora/verificationEvidence.cjs, scripts/sajimora/checkVerification.cjs, benchmarks/envelope-preparation/verification-pilot.cjs |
| `m0-baseline-commits` | **fail** | unreachable: 4a6b2edf6597ae41ef5306399ff054e39110b8d6, 25517b046518381eb72982c16d2211a413a5d5fb, a03d9defc4b8464e00f128c0cdceda411e138ccf, a0587b161b7773a6bf71e2447bacc71cddd6948b, e8cbcfeb31494e8782e85937e3228d1354710f7b, 1dde129cd94f0275b01d41aeb86ed62282039405 |
| `whitepaper-pdf-digest` | **pass** | expected 9c6a57e9446bf203712dd6f0f2e1c3ce0fb636a4316d6d5de6f387da00f01656, got 9c6a57e9446bf203712dd6f0f2e1c3ce0fb636a4316d6d5de6f387da00f01656 |
| `whitepaper-md-digest` | **fail** | declared 86c023acd67d8a86b6132c39f4868edc5fa57b76dd21a437f659526a3a64c7c6, got 59c4ea999886984957f1e40e5ac74d91bef35d48b84716a1a5a0df3e46a2e690 |
| `whitepaper-token-table-sums` | **fail** | rows sum to grep=401,740, sajimora=5,962, calls=58; TOTAL states grep=445785, sajimora=5963, calls=58; row-derived reduction=-98.52% |
| `token-log-total` | **fail** | log has 20 rows summing to 5,962; published total is 5,963 (delta -1) |
| `call-site-total-parity` | **fail** | site says 54 Call Sites; whitepaper says 58 call sites; whitepaper rows sum to 58 |

G9 passes only when every claim is backed or exempt, every scanned number is classified, every artifact hash matches, and every referenced commit is reachable.
