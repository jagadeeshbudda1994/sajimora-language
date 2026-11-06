const fs = require('fs');
const path = require('path');
const cp = require('child_process');
const crypto = require('crypto');
const vm = require('vm');
const assert = require('assert/strict');
const ts = require('typescript');
const root = path.resolve(__dirname, '../..');
const source = path.join(root, 'scratch/deep-propagation-qualified-2026-10-06/source');
const output = path.join(root, 'scratch/polyrepo-benchmark-internal-v0');
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function files(dir) {
  return fs.readdirSync(dir, {withFileTypes:true}).flatMap(e => e.name === '.git' ? [] : e.isDirectory() ? files(path.join(dir,e.name)) : [path.join(dir,e.name)]).sort();
}
function inventory(dir) { return Object.fromEntries(files(dir).map(f => [path.relative(dir,f).replaceAll('\\','/'),hash(fs.readFileSync(f))])); }
function git(dir,args) { return cp.execFileSync('git',['-C',dir,...args],{encoding:'utf8',stdio:['ignore','pipe','pipe']}).trim(); }
function freeze(dir) {
  git(dir,['init','--quiet']); git(dir,['add','.']);
  git(dir,['-c','user.name=Internal Benchmark','-c','user.email=benchmark@localhost','commit','--quiet','-m','Freeze independent benchmark repository']);
  return git(dir,['rev-parse','HEAD']);
}
async function runtime(dir, compatible=false) {
  let payload; const cache=new Map(); const context=vm.createContext({fetch:async()=>({json:async()=>payload})});
  function load(file) {
    file=path.resolve(file); if(!file.endsWith('.ts'))file+='.ts';
    assert.ok(file.startsWith(path.resolve(dir)+path.sep),'Module must stay in consumer repository');
    if(cache.has(file))return cache.get(file).exports;
    const mod={exports:{}};cache.set(file,mod);
    const js=ts.transpileModule(fs.readFileSync(file,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2020,module:ts.ModuleKind.CommonJS}}).outputText;
    new vm.Script('(function(require,module,exports){'+js+'\n})',{filename:file}).runInContext(context)(spec=>{assert.ok(spec.startsWith('.'));return load(path.join(path.dirname(file),spec));},mod,mod.exports);
    return mod.exports;
  }
  const gateway=load(path.join(dir,'gateway.ts'));
  const cases=compatible ? [[12.5,'12.50'],[0,'0.00'],[-3.2,'-3.20']] : [[12.5,'12.50'],['12.50','12.50'],['0','0.00'],['-3.2','-3.20'],['1024.125','1024.13']];
  for(const [amount,expected] of cases) {payload={total:{amount,currency:'USD'}};assert.equal(await gateway.loadInvoice(),'USD '+expected);}
  const unrelated=load(path.join(dir,'unrelated.ts'));assert.equal(unrelated.renderTax(.125),'0.1250');assert.equal(unrelated.renderCount(12),'12');
  return {passed:true,wireCases:cases.length,negativeControls:2};
}
function write(file,value){fs.writeFileSync(file,JSON.stringify(value,null,2)+'\n');}
async function main() {
  const action=process.argv[2]||'selftest';
  if(action==='prepare') {
    if(fs.existsSync(output))throw Error('Output exists; preserving previous runs. Choose a new version before preparing again.');
    fs.mkdirSync(output,{recursive:true});
    const backend=path.join(output,'producer'),consumer=path.join(output,'consumer');fs.mkdirSync(backend);fs.mkdirSync(consumer);
    fs.cpSync(path.join(source,'src'),path.join(backend,'src'),{recursive:true});fs.copyFileSync(path.join(source,'pom.xml'),path.join(backend,'pom.xml'));
    fs.cpSync(path.join(source,'frontend'),consumer,{recursive:true});
    const revisions={producer:freeze(backend),consumer:freeze(consumer)};
    // Distinct Git repositories; fixtures remain synthetic, rather than relabeled real migrations.
    write(path.join(output,'manifest.json'),{schemaVersion:1,createdAt:new Date().toISOString(),synthetic:true,revisions,sourceProvenance:'scratch/deep-propagation-qualified-2026-10-06/protocol.json',producer:inventory(backend),consumer:inventory(consumer),cases:[{id:'nested-amount-number-to-string',expected:'runtime-break',independentTasks:1},{id:'nested-amount-unchanged',expected:'compatible-control',independentTasks:0}],tracks:['all-source','backend-only'],arms:['search','generic-evidence','sajimora'],providerUsage:null});
    // Only the producer is copied into backend-only workspaces. Sealed consumer evidence is held by the evaluator.
    for(const track of ['all-source','backend-only'])for(const arm of ['search','generic-evidence','sajimora']) {
      const dir=path.join(output,'workspaces',track,arm);fs.mkdirSync(dir,{recursive:true});fs.cpSync(backend,path.join(dir,'producer'),{recursive:true});
      if(track==='all-source')fs.cpSync(consumer,path.join(dir,'consumer'),{recursive:true});
      fs.writeFileSync(path.join(dir,'TASK.md'),'Review the producer migration: invoice.total.amount changes from JSON number to numeric JSON string. Identify downstream failures with evidence. Do not assert compatibility when consumer evidence is missing. For the unchanged control, avoid reporting a break.\n');
    }
    const evidence=path.join(output,'evaluator');fs.mkdirSync(evidence);
    for(const name of ['base','candidate','frontend','check'])fs.copyFileSync(path.join(root,'rust/audit/deep-propagation-2026-10-06',name+'.json'),path.join(evidence,name+'.json'));
    write(path.join(evidence,'generic-evidence.json'),{notice:'Same sealed consumer artifact available to generic registry and Sajimora arms. This is local evidence access, not a network registry.',artifact:'frontend.json'});
    console.log(JSON.stringify({prepared:output,revisions}));return;
  }
  if(action==='grade') {
    const dir=process.argv[3];if(!dir)throw Error('grade requires a consumer directory');
    console.log(JSON.stringify(await runtime(path.resolve(dir),process.argv[4]==='compatible')));return;
  }
  if(action!=='selftest')throw Error('Expected prepare, grade, or selftest');
  const manifest=JSON.parse(fs.readFileSync(path.join(output,'manifest.json')));
  assert.deepEqual(inventory(path.join(output,'producer')),manifest.producer);assert.deepEqual(inventory(path.join(output,'consumer')),manifest.consumer);
  const started=performance.now();let negative;
  try{await runtime(path.join(output,'consumer'));negative={passed:true};}catch(e){negative={passed:false,error:String(e)};}
  assert.equal(negative.passed,false);assert.match(negative.error,/toFixed/);
  const positive=path.join(output,'evaluator','positive-control');if(!fs.existsSync(positive))fs.cpSync(path.join(output,'consumer'),positive,{recursive:true,filter:f=>path.basename(f)!=='.git'});
  const money=path.join(positive,'money.ts');fs.writeFileSync(money,fs.readFileSync(path.join(output,'consumer','money.ts'),'utf8').replace('value.toFixed(2)','Number(value).toFixed(2)'));
  const repaired=await runtime(positive),compatible=await runtime(path.join(output,'consumer'),true);
  for(const arm of manifest.arms)assert.equal(fs.existsSync(path.join(output,'workspaces/backend-only',arm,'consumer')),false);
  const report=JSON.parse(fs.readFileSync(path.join(output,'evaluator/check.json')));
  const result={at:new Date().toISOString(),graderSha256:hash(fs.readFileSync(__filename)),negative,repaired,compatible,elapsedMs:performance.now()-started,sourceInventoriesVerified:true,backendOnlyLayoutsVerified:true,sajimoraCoverage:report.scopedChanges?.coverage,agentRuns:[],actualProviderTokens:null,actualProviderCostUsd:null,limitations:['Small synthetic fixture','Mocked JSON transport; no Java deployment','Workspace layout is not OS access isolation','Existing artifacts were exported before repository split','No new agent scoring run'],historicalCases:[{id:'thingsboard-widget-array-to-map',realRepository:true,report:'rust/audit/agent-backend-only-2026-10-06/RESULTS.md'},{id:'nested-amount-number-to-string',realRepository:false,report:'rust/audit/deep-propagation-2026-10-06/RESULTS.md'}]};
  write(path.join(output,'selftest.json'),result);console.log(JSON.stringify(result,null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
