// Root-distance analysis: why fully-shaped roots trails the per-position resolved rate,
// and what each open gap class would buy in root terms. Upper-bound simulation: fixing a
// class is assumed to resolve every position it currently blocks.
const fs = require('fs');
const path = require('path');
const census = require(path.resolve(__dirname, '../../scripts/measurement/census.cjs'));

const CLASS = [
  [/\bhollow reference\b/, 'hollow-ref'],
  [/\bdangling reference\b/, 'dangling-ref'],
  [/\bexpression: any\b|type expression: any/, 'source-says-any'],
  [/\{\s*\[|\[key: string\]|\[field: string\]|Record<|Partial</, 'index-signature/Record/Partial'],
  [/could not be resolved in local type pool/, 'cross-file-name-unresolved'],
  [/not bound at this use site/, 'unbound-type-param'],
  [/depth budget|recursion budget/, 'depth-budget'],
  [/from call context/, 'response-from-context'],
  [/Request body expression/, 'request-value-flow'],
  [/@JsonSerialize|@JsonTypeInfo|runtime serial/, 'jackson-runtime'],
  [/Unresolved Java type/, 'java-name-unresolved'],
];
const cls = (r) => { const m = CLASS.find(([re]) => re.test(r)); return m ? m[1] : 'other'; };

function analyze(file, pick) {
  const artifact = JSON.parse(fs.readFileSync(file, 'utf8'));
  const pool = (artifact.payload && (artifact.payload.type_pool || artifact.payload.typePool)) || {};
  const roots = pick(artifact.payload);
  const rows = [];
  for (const root of roots) {
    let stats = census.newStats();
    const acc = [];
    for (const node of root.nodes) {
      const s = census.newStats();
      census.walk(node, pool, s, new Set());
      acc.push(s);
      stats = Object.assign(stats, {});
      for (const k of ['resolvedLeaves', 'unknownLeaves', 'fieldsTotal', 'fieldsUnknown', 'danglingRefs', 'hollowRefs', 'emptyObjectTargets', 'guardTruncatedRefs', 'structuralNodes']) {
        stats[k] += s[k];
      }
      for (const s2 of acc) void s2;
    }
    // per-class unresolved counts for this root
    const byClass = new Map();
    for (const s of acc) {
      for (const [reason, n] of s.reasons) byClass.set(cls(reason), (byClass.get(cls(reason)) || 0) + n);
      stats.unknownLeaves += 0;
    }
    const unresolved = stats.unknownLeaves + stats.danglingRefs + stats.hollowRefs + stats.emptyObjectTargets;
    rows.push({ label: root.label, leafPos: stats.resolvedLeaves + unresolved, unresolved, byClass,
                traversalComplete: root.traversalComplete });
  }
  const tot = rows.length;
  const shaped = rows.filter((r) => r.unresolved === 0).length;
  const hist = new Map();
  for (const r of rows) { const b = r.unresolved === 0 ? 0 : r.unresolved <= 2 ? r.unresolved : r.unresolved <= 5 ? '3-5' : r.unresolved <= 20 ? '6-20' : '21+'; hist.set(b, (hist.get(b) || 0) + 1); }
  const meanPos = rows.reduce((s, r) => s + r.leafPos, 0) / Math.max(1, tot);
  const uPos = rows.reduce((s, r) => s + r.unresolved, 0) / Math.max(1, rows.reduce((s, r) => s + r.leafPos, 0));
  console.log(`\n== ${path.basename(file)}  roots ${tot}  fully-shaped ${shaped} (${pct(shaped, tot)})  mean positions/root ${meanPos.toFixed(1)}  unresolved per position ${pct(uPos * 1000000 / 10000, 100)}`);
  console.log(`   independence expectation for fully-shaped at that position rate: ${pct(Math.pow(1 - uPos, meanPos) * 10000, 10000)}  -> observed is ${shaped / Math.max(1, tot) / (Math.pow(1 - uPos, meanPos))}x`);
  console.log('   roots by unresolved positions:', [...hist.entries()].map(([k, v]) => `${k}:${v}`).join('  '));
  // one-fix-away and marginal gains per class (upper bound)
  const near = rows.filter((r) => r.unresolved >= 1 && r.unresolved <= 3).length;
  console.log(`   within 3 unresolved positions of fully shaped: ${near} roots`);
  const gain = new Map();
  for (const r of rows) {
    if (r.unresolved === 0) continue;
    const fixed = [...r.byClass.values()].reduce((s, v) => s + v, 0);
    if (fixed >= r.unresolved) {
      for (const [c] of r.byClass) {
        // a root flips if the chosen class covers every unresolved position in it
      }
    }
  }
  for (const r of rows) {
    if (r.unresolved === 0) continue;
    for (const [c, n] of r.byClass) {
      const flips = n >= r.unresolved;
      const e = gain.get(c) || { blocks: 0, flips: 0 };
      e.blocks += n; if (flips) e.flips++; gain.set(c, e);
    }
  }
  const g = [...gain.entries()].sort((a, b) => b[1].flips - a[1].flips);
  console.log('   class -> positions blocked / roots that flip fully shaped (upper bound):');
  for (const [c, v] of g.sort((a, b) => b[1].blocks - a[1].blocks)) {
    console.log(`     ${c.padEnd(28)} ${String(v.blocks).padStart(5)} / ${v.flips} roots  (= ${pct(v.flips, tot - shaped)} of the gap)`);
  }
  const worst = rows.filter((r) => r.unresolved > 0).sort((a, b) => b.unresolved - a.unresolved).slice(0, 8);
  console.log('   largest single roots:');
  for (const r of worst) console.log(`     ${String(r.unresolved).padStart(4)} of ${r.leafPos}  ${r.label}`);
  const incomplete = rows.filter((r) => r.traversalComplete === false).length;
  if (incomplete) console.log(`   consumer traversal incomplete: ${incomplete} roots`);
}

function pct(a, b) { return (Math.round((a / b) * 1000) / 10) + '%'; }

analyze(process.argv[2], (payload) => {
  const pool = payload.type_pool || payload.typePool || {};
  void pool;
  if (payload.clientContracts) {
    return payload.clientContracts.map((c) => ({
      label: `${c.httpMethod} ${c.normalizedRoute}`,
      nodes: [c.requestBody, c.expectedResponse].filter(Boolean),
      traversalComplete: c.consumerTraversalComplete,
    }));
  }
  return (payload.endpoints || []).map((e) => ({
    label: `${e.identity.httpMethod} ${e.identity.normalizedRoute}`,
    nodes: [e.body].filter(Boolean),
    traversalComplete: null,
  }));
});
