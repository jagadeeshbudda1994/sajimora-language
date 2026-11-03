# Spec 02 — Exact dependency declarations on demand

Status: proposed. Owners: source capture, module resolver, compiler host. Supports 04/07/08.

Implementation update (2026-10-05): exact offline npm/Yarn-classic archive loading
now records project config/extends/reference closures and hashes, resolver mode,
compiler options, pinned compiler/library evidence, conditional import/require
exports and typesVersions. Captured npm workspace links preserve source identity;
nested installations in a single lock select their own version. Contradictory
captured versions are rejected. External config packages load as bounded JSON
data; executable package files are not admitted or executed. MTS/CTS/MJS/CJS
calls are captured, while declaration files remain outside call inventory.
Consumer programs isolate project configurations and retain bounded admission.

Qualification: 16 focused project/dependency tests pass, plus TypeScript checking.
The prior full suite passed 237 tests before the two additional archive/config
tests. Full regression is recorded in `scratch/spec02-qualification.log`.
Historical compilers other than the active pinned adapter, absent exact archives,
unsupported lock formats and archive extensions remain specific evidence requests.
Semantic normalized node caching/lowering is integrated in 07, bounded worker
scheduling and publication in 11. This does not claim arbitrary dependency
formats or historical compiler versions are supported.

## Problem

`SnapshotModuleResolver` reads captured bytes only. Frontend export excludes `.d.ts` client entries, and `ConsumerImpactGraph` uses `noLib:true`. Bare external types, namespace members and framework symbols therefore lack a real semantic environment. Current local TypeScript is 5.9.3. Resolving the latest package or a similarly named declaration would make historical claims unreliable.

## Inputs and model

`DependencyContext {snapshot, workspaceRoot, lockHash, resolverMode, conditions, compilerVersion, optionsHash, packages, declarationManifest}`. Each package records resolved identity, exact version/commit, integrity and declaration byte hashes. Compiler options include strictness, optional/indexed-access settings, libs, path aliases and project references.

Dependency acquisition precedence: committed declarations; content-verified local/cache package matching the historical lock entry; explicitly configured artifact mirror. Network retrieval is an optional configured capability, never a mandatory full installation. Do not run lifecycle scripts or load executable package code to obtain types. Archive extraction must enforce path and byte limits. A package version range without exact resolution is an evidence request.

## Resolution logic

1. Locate the importing project's historical tsconfig and extends/reference closure.
2. Load lockfile resolution and package manifests, accounting for workspaces and peer-dependent package identities.
3. Invoke the pinned compiler resolver over an immutable virtual filesystem. Match the project's node16/nodenext/bundler/classic mode; honor exports/types conditions, typesVersions where applicable, aliases, `.mts/.cts` and declarations.
4. Admit only the import/type closure needed by the current obligation; separate declaration support files from client-call inventory so loading typings does not introduce phantom HTTP calls.
5. Load the correct standard libraries for that compiler version. Build a bounded worker program per project closure, not one whole-repo program by default.
6. Resolve aliases, namespaces, declaration merging and imported generic defaults through symbols. Preserve source identity; do not use a global same-name fallback.
7. Cache declaration closure and normalized type nodes with resolver/options/compiler/package fingerprints. Invalidate importer resolutions on lock/config/export-map changes.

A dependency declaration establishes type semantics only. A `MatDialogRef` instance in a DTO is not automatically a JSON wire object; 08 still checks serialization role. Packages absent from the historical lock/source produce one grouped evidence request with affected calls.

## Tests and acceptance

Fixtures: two library versions with different exported types; nested projects with different aliases; conditional exports; workspace links; namespace/default/named imports; re-export cycles; project-reference declarations; missing cache; mismatched integrity; wrong-version live node_modules. Resolution must be reproducible offline from a complete manifest. Worker memory/time limits terminate gracefully and preserve the previous published generation.

## Research basis

Module resolution and project-reference declaration behavior are documented by [TypeScript module reference](https://www.typescriptlang.org/docs/handbook/modules/reference) and [project references](https://www.typescriptlang.org/docs/handbook/project-references). Exact installed dependency trees are represented by [npm package-lock](https://docs.npmjs.com/files/package-lock.json/). Demand-driven manifests and acquisition policy are our proposal.
