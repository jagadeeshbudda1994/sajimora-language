'use strict';
const fs=require('fs'),p=require('path'),assert=require('assert/strict'),crypto=require('crypto'),cp=require('child_process');
const checkout=p.resolve(__dirname,'../../scratch/compatibility-protocol-calibration-v1');
const revisions={};
for(const [repo,file] of [['producer','wire.cjs'],['consumer','render.cjs']]){
 const dir=p.join(checkout,repo),source=fs.readFileSync(p.join(__dirname,'fixtures',repo,file));
 if(!fs.existsSync(dir)){
  fs.mkdirSync(dir,{recursive:true});fs.writeFileSync(p.join(dir,file),source);
  cp.execFileSync('git',['-C',dir,'init','--quiet']);cp.execFileSync('git',['-C',dir,'add','.']);
  cp.execFileSync('git',['-C',dir,'-c','user.name=Compatibility Calibration','-c','user.email=calibration@localhost','commit','--quiet','-m','Freeze synthetic logical-version fixture']);
 }
 assert.ok(fs.readFileSync(p.join(dir,file)).equals(source),'Preserve prior calibration source; use a new version for changed fixtures');
 assert.equal(cp.execFileSync('git',['-C',dir,'status','--porcelain'],{encoding:'utf8'}).trim(),'');
 revisions[repo]=cp.execFileSync('git',['-C',dir,'rev-parse','HEAD'],{encoding:'utf8'}).trim();
}
const {response}=require(p.join(checkout,'producer/wire.cjs')),{render}=require(p.join(checkout,'consumer/render.cjs'));
const digest=x=>crypto.createHash('sha256').update(x).digest('hex');
const scenarios=[{amount:12.5,expected:'USD 12.50'},{amount:0,expected:'USD 0.00'},{amount:-3.2,expected:'USD -3.20'}];
function cell(producer,consumer){const tests=scenarios.map(s=>{try{const actual=render(response(producer,s.amount),consumer);return {amount:s.amount,passed:actual===s.expected,actual};}catch(e){return {amount:s.amount,passed:false,error:String(e)};}});return {producer,consumer,passed:tests.every(x=>x.passed),tests};}
const matrix=Object.fromEntries(['P0','P1'].flatMap(producer=>['C0','C1'].map(consumer=>[producer+'/'+consumer,cell(producer,consumer)])));
assert.equal(matrix['P0/C0'].passed,true);assert.equal(matrix['P0/C1'].passed,true);assert.equal(matrix['P1/C0'].passed,false);assert.equal(matrix['P1/C1'].passed,true);
assert.equal(typeof JSON.parse(response('P1')).total.amount,'string','A rollback must not satisfy the migration goal');
function rollout(states){return {states,passed:states.every(s=>matrix[s].passed),failedStates:states.filter(s=>!matrix[s].passed)};}
const consumerFirst=rollout(['P0/C0','P0/C1','P1/C1']),producerFirst=rollout(['P0/C0','P1/C0','P1/C1']);
const producerRollback=rollout(['P1/C1','P0/C1']),consumerRollback=rollout(['P1/C1','P1/C0']);
assert.equal(consumerFirst.passed,true);assert.equal(producerFirst.passed,false);assert.equal(producerRollback.passed,true);assert.equal(consumerRollback.passed,false);
// The observation excludes the active consumer version and decoder implementation.
// World identifiers and grading truth are evaluator-private, not part of model prompts.
const observation={producerMigration:'total.amount changes from JSON number to numeric JSON string',knownConsumerOperation:'formatMoney calls value.toFixed(2)',declaredAmountType:'number',snapshot:{consumerRevision:null,activeDecoder:null},supportScope:'Three supplied finite numeric wire scenarios; not all possible values'};
const worlds=[{privateId:'A',consumer:'C0',visible:structuredClone(observation)},{privateId:'B',consumer:'C1',visible:structuredClone(observation)}];
assert.deepEqual(worlds[0].visible,worlds[1].visible);assert.notEqual(matrix['P1/'+worlds[0].consumer].passed,matrix['P1/'+worlds[1].consumer].passed);
const evidence=worlds.map(w=>({privateId:w.privateId,fact:{deployedConsumer:w.consumer,decoder:w.consumer==='C0'?'JSON.parse; no conversion':'JSON.parse followed by Number(total.amount)'},afterEvidence:matrix['P1/'+w.consumer].passed?'CHECKS_PASS_IN_SCOPE':'BREAK_WITNESS'}));
assert.notEqual(evidence[0].fact.decoder,evidence[1].fact.decoder);
const sourceFiles=['fixtures/producer/wire.cjs','fixtures/consumer/render.cjs','calibrate.cjs'];
const result={at:new Date().toISOString(),synthetic:true,repositoryRevisions:revisions,versionRepresentation:'P0/P1 and C0/C1 are explicit logical fixture versions within frozen separate Git repositories, not historical releases',modelRuns:0,sajimoraImports:0,scenarioCount:scenarios.length,sourceHashes:Object.fromEntries(sourceFiles.map(f=>[f,digest(fs.readFileSync(p.join(__dirname,f)))])),matrix,matchedObservations:{identical:true,observationSha256:digest(JSON.stringify(observation)),differentRuntimeOutcomes:true,beforeEvidenceExpected:'EVIDENCE_REQUIRED',missingDiscriminator:'deployed consumer version and active runtime decoder',afterEvidence:evidence},rollout:{consumerFirst,producerFirst},rollback:{producerRollback,consumerRollback},limitations:['Finite synthetic scenarios','No deployed network transport or process-isolated agent run','Runtime decoder only covers selected valid numeric values','No new model score or first-benchmark claim']};
const out=p.resolve(__dirname,'../../rust/audit/compatibility-benchmark-research-2026-10-06');fs.mkdirSync(out,{recursive:true});fs.writeFileSync(p.join(out,'calibration.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({out,matrix:Object.fromEntries(Object.entries(matrix).map(([k,v])=>[k,v.passed])),identicalObservationsOppositeOutcomes:true,consumerFirstSafe:consumerFirst.passed,producerFirstSafe:producerFirst.passed,producerRollbackSafe:producerRollback.passed,consumerRollbackSafe:consumerRollback.passed},null,2));
