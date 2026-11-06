const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const root = __dirname;
const dependencies = process.env.SUPE_DEPS;
const requireReference = createRequire(path.join(dependencies, 'node', 'package.json'));
const {TreeFragment, TreeBuffer} = requireReference('@lezer/common');
const controlMode = process.argv[2] === '--controls';
const language = controlMode ? 'typescript' : process.argv[2];
const trial = Number(process.argv[3]);
const output = process.argv[4];
const packages = {typescript: '@lezer/javascript', java: '@lezer/java', python: '@lezer/python', rust: '@lezer/rust', cpp: '@lezer/cpp'};
let parser = requireReference(packages[language]).parser;
if (language === 'typescript') parser = parser.configure({dialect: 'ts'});
const batch = 20;
const baseline = process.memoryUsage().rss;
const corpus = JSON.parse(fs.readFileSync(path.join(root, 'corpus.json'), 'utf8'));

function collect(tree) {
  const rows = [];
  const cursor = tree.cursor();
  let depth = 0;
  while (true) {
    rows.push({name: cursor.name, from: cursor.from, to: cursor.to, error: cursor.type.isError,
      depth, node: cursor.node});
    if (cursor.firstChild()) { depth++; continue; }
    while (!cursor.nextSibling()) {
      if (!cursor.parent()) return rows;
      depth--;
    }
  }
}

function signature(tree, source) {
  return JSON.stringify(collect(tree).map(n => [n.name, n.from, n.to, n.depth, n.error,
    n.node.firstChild ? null : source.slice(n.from, n.to)]));
}

function storage(tree, result = new Map()) {
  result.set(tree, tree instanceof TreeBuffer ? tree.buffer.length / 4 : 1);
  if (!(tree instanceof TreeBuffer)) for (const child of tree.children) storage(child, result);
  return result;
}

function inspect(tree, source, anchors) {
  const rows = collect(tree);
  const leaves = rows.filter(n => !n.node.firstChild && n.from < n.to).sort((a, b) => a.from - b.from || a.to - b.to);
  const bounds = new Set([0]);
  let position = 0;
  for (const codepoint of source) { position += codepoint.length; bounds.add(position); }
  const positionsOK = rows.every(n => 0 <= n.from && n.from <= n.to && n.to <= source.length &&
    bounds.has(n.from) && bounds.has(n.to) && (!n.node.parent ||
      (n.node.parent.from <= n.from && n.to <= n.node.parent.to)));
  const spansOK = leaves.every((n, i) => !i || leaves[i - 1].to <= n.from);
  const comments = rows.filter(n => /comment/i.test(n.name));
  const documented = comments.concat(rows.filter(n => /^(?:String|StringLiteral)$/.test(n.name)));
  const markers = ['SUPE_DOC', 'SUPE_COMMENT', 'Unicode offset probe:', 'Return a length:', 'Return a value:',
    'Unicode stays in comments:', 'Outer comment', 'nested comment', 'The required suite'].filter(m => source.includes(m));
  const found = {};
  for (const anchor of anchors) {
    found[anchor] = rows.some(n => {
      if (source.slice(n.from, n.to) !== anchor) return false;
      for (let parent = n.node.parent; parent; parent = parent.parent)
        if (/function|method/i.test(parent.name)) return true;
      return false;
    });
  }
  return {parse_ok: !rows.some(n => n.error), errors: rows.filter(n => n.error).map(n => ({type: n.name, start: n.from, end: n.to})),
    node_count: rows.length, positions_ok: positionsOK, leaf_span_ok: spansOK,
    comment_nodes: comments.length,
    comment_markers_covered: markers.length ? markers.every(m => documented.some(n => n.from <= source.indexOf(m) && source.indexOf(m) + m.length <= n.to)) : null,
    anchors: found};
}

if (controlMode) {
  const assert = require('node:assert/strict');
  const source = '// SUPE_DOC \u{1d6c2}\r\nexport function before() { return 17 + 23; }\r\nexport function after() { return 0; }\r\n';
  const tree = parser.parse(source);
  const initial = signature(tree, source);
  const from = source.indexOf('17');
  const changed = source.slice(0, from) + '(19 * 2)' + source.slice(from + 2);
  const fragments = TreeFragment.applyChanges(TreeFragment.addTree(tree), [{fromA: from, toA: from + 2, fromB: from, toB: from + 8}]);
  const incremental = parser.parse(changed, fragments);
  assert.equal(signature(incremental, changed), signature(parser.parse(changed), changed));
  assert.notEqual(initial, signature(incremental, changed));
  assert.equal(initial, signature(tree, source));
  const check = inspect(tree, source, ['before', 'after']);
  assert(check.positions_ok && check.leaf_span_ok && check.comment_markers_covered && Object.values(check.anchors).every(Boolean));
  assert(!inspect(parser.parse('function before( { @ return ;'), 'function before( { @ return ;', []).parse_ok);
  const reuseSource = Array.from({length: 150}, (_, i) => `function reuse${i}() { return ${i} + 1; }\n`).join('');
  const reuseTree = parser.parse(reuseSource);
  const editStart = reuseSource.indexOf('return 75') + 7;
  const reuseChanged = reuseSource.slice(0, editStart) + '750' + reuseSource.slice(editStart + 2);
  const reuseFragments = TreeFragment.applyChanges(TreeFragment.addTree(reuseTree), [{fromA: editStart, toA: editStart + 2, fromB: editStart, toB: editStart + 3}]);
  const reusedTree = parser.parse(reuseChanged, reuseFragments);
  const oldStorage = storage(reuseTree);
  const shared = [...storage(reusedTree)].reduce((total, [object, weight]) => total + (oldStorage.has(object) ? weight : 0), 0);
  assert(shared > 0);
  assert.equal(signature(reusedTree, reuseChanged), signature(parser.parse(reuseChanged), reuseChanged));
  fs.writeFileSync(path.join(root, 'raw/lezer-controls.json'), JSON.stringify({status: 'PASS',
    controls: ['UTF-16 non-BMP and CRLF bounds', 'Length-changing incremental/full agreement', 'Wrong-tree negative control', 'Unmodified old tree', 'Error and anchor detection', 'Positive storage identity reuse above default size threshold'],
    untimed_reuse_control: {code_units: reuseSource.length, shared_stored_entries: shared, scope: 'Harness counter control only; outside 125-fixture timings'}}, null, 2) + '\n');
  process.exit(0);
}

const results = [];
for (const fixture of corpus.fixtures.filter(f => f.language === language)) {
  let source = fs.readFileSync(path.join(root, fixture.path), 'utf8');
  let tree = parser.parse(source);
  const basic = inspect(tree, source, fixture.anchors);
  const start = process.hrtime.bigint();
  for (let i = 0; i < batch; i++) parser.parse(source);
  const fullNS = Number(process.hrtime.bigint() - start) / batch;
  const row = {id: fixture.id, expected_valid: fixture.valid, bytes: Buffer.byteLength(source), full_ns: fullNS, basic, edits: []};
  for (const edit of fixture.edits) {
    const from = Array.from(source).slice(0, edit.start).join('').length;
    const to = from + edit.old_text.length;
    if (source.slice(from, to) !== edit.old_text) throw new Error(`Edit mismatch: ${fixture.id}/${edit.kind}`);
    const changed = source.slice(0, from) + edit.new_text + source.slice(to);
    const changes = [{fromA: from, toA: to, fromB: from, toB: from + edit.new_text.length}];
    let incremental;
    let elapsed = 0;
    for (let i = 0; i < batch; i++) {
      const tick = process.hrtime.bigint();
      const fragments = TreeFragment.addTree(tree);
      const edited = TreeFragment.applyChanges(fragments, changes);
      incremental = parser.parse(changed, edited);
      elapsed += Number(process.hrtime.bigint() - tick);
    }
    const oldStorage = storage(tree);
    const newStorage = storage(incremental);
    let reused = 0, totalStorage = 0;
    for (const [item, weight] of newStorage) {
      totalStorage += weight;
      if (oldStorage.has(item)) reused += weight;
    }
    const oracle = parser.parse(changed);
    const begin = process.hrtime.bigint();
    for (let i = 0; i < batch; i++) parser.parse(changed);
    const fullReparseNS = Number(process.hrtime.bigint() - begin) / batch;
    row.edits.push({kind: edit.kind, incremental_ns: elapsed / batch, full_reparse_ns: fullReparseNS,
      equals_full: signature(incremental, changed) === signature(oracle, changed),
      node_count: collect(incremental).length, storage_node_count: totalStorage,
      reused_nodes: reused, new_identity_nodes: totalStorage - reused,
      changed_ranges: null, basic: inspect(incremental, changed, fixture.anchors)});
    source = changed;
    tree = incremental;
  }
  results.push(row);
}
fs.writeFileSync(output, JSON.stringify({tool: 'lezer', language, trial, batch,
  configuration: {dialect: language === 'typescript' ? 'ts' : 'default', bufferLength: 'default (1024)', minGap: 'default (128)'},
  rss_baseline_bytes: baseline, rss_final_bytes: process.memoryUsage().rss,
  peak_rss_bytes: process.resourceUsage().maxRSS * 1024,
  results}) + '\n');
