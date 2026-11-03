# Declaration Lineage Decision

Status: deferred architectural and patent embodiment only.

Sajimora will not implement declaration lineage in the current PR0–PR5/F0 scope.
Modified-file Case-B identity remains fail-closed. Gate 5, VerdictAuthority,
and the PR0–PR5 contracts must not be changed for lineage. Heuristic identity,
including name/kind/module matching, AST fingerprints, and Git rename detection,
does not establish authoritative cross-revision declaration continuity.

Future work may revisit lineage only as independently verifiable, provenance-bound
evidence. It must not weaken existing proof, deterministic-evidence, or
zero-unsafe-positive requirements.
