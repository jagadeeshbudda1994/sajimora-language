'use strict';
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict');
const {verifyTestCommand}=require('../../scripts/sajimora/verifyTestCommand.cjs'),v=require('../../scripts/sajimora/verificationEvidence.cjs');
const base=p.resolve(__dirname,'../../rust/audit/automatic-verification-2026-10-06');fs.mkdirSync(base,{recursive:true});
(async()=>{
 const fixture=fs.mkdtempSync(p.join(base,'fixture-')),source=`'use strict';\nexports.add=(widgetsBundleFqn,fqn)=>{\n  widgetsBundleFqn.push(fqn);\n  return widgetsBundleFqn;\n};\n`;
 fs.writeFileSync(p.join(fixture,'consumer.cjs'),source);
 const ordinaryTest=body=>`'use strict';\nconst test=require('node:test'),assert=require('node:assert/strict'),{add}=require('./consumer.cjs');\ntest('ordinary consumer test',()=>{${body}});\n`;
 const tests={baseline:"const a=['existing'];add(a,'new');assert.deepStrictEqual(a,['existing','new']);",unrelated:'assert.strictEqual(2+2,4);',noassert:"add({},'new');",executedNoassert:"add([],'new');",candidate:"const a={};add(a,'new');assert.deepStrictEqual(a,['new']);",wrongAssertion:"const a=[];add(a,'new');assert.deepStrictEqual(a,['wrong']);",unrelatedAssertion:"add([],'new');assert.deepStrictEqual(['new'],['new']);",overwrittenResult:"const a=[];add(a,'new');a.length=0;assert.deepStrictEqual(a,[]);"};
 for(const [name,body] of Object.entries(tests))fs.writeFileSync(p.join(fixture,name+'.test.cjs'),ordinaryTest(body));
 const change={changeId:'array-to-object',producerRevision:'seeded-array-to-object',candidateExamples:[{}],assessment:{assessments:[{changeId:'array-to-object',endpointId:'GET /widgets',consumers:[{file:'consumer.cjs',line:3,usage:'widgetsBundleFqn.push(fqn)',sourceSha256:v.hashBytes(Buffer.from(source)),operation:'METHOD_CALL'}]}]}};
 fs.writeFileSync(p.join(fixture,'change.json'),JSON.stringify(change,null,2));
 const results={};for(const name of Object.keys(tests))results[name]=await verifyTestCommand({root:fixture,change,command:[process.execPath,'--test',name+'.test.cjs'],output:p.join(base,name)});
 assert.equal(results.baseline.command.code,0);assert.equal(results.baseline.report.coverage.observedAssertionPasses,1);assert.equal(results.baseline.report.cases.find(c=>c.caseId==='input:'+v.hash({})).status,'NO_MATCHING_EXECUTION');
 assert.equal(results.unrelated.report.coverage.observedAssertionPasses,0);
 assert.equal(results.executedNoassert.report.cases.find(c=>c.caseId==='input:'+v.hash([])).status,'EXERCISED_WITHOUT_ASSERTION');
 assert.equal(results.candidate.report.coverage.observedFailures,1);assert.notEqual(results.candidate.command.code,0);assert.equal(results.candidate.report.cases[0].failureEvidence[0].errorName,'TypeError');
 assert.equal(results.wrongAssertion.report.coverage.observedFailures,1);assert.equal(results.unrelatedAssertion.report.coverage.observedAssertionPasses,0);
 assert.equal(results.overwrittenResult.report.coverage.observedAssertionPasses,0);
 // Test discovery does not silently execute tests absent from the supplied command.
 assert.equal(results.baseline.discoveredTests.length,8);assert.equal(results.baseline.report.coverage.observedFailures,0);
 const stale={...change,assessment:JSON.parse(JSON.stringify(change.assessment))};stale.assessment.assessments[0].consumers[0].sourceSha256='0'.repeat(64);await assert.rejects(()=>verifyTestCommand({root:fixture,change:stale,command:[process.execPath,'--test','baseline.test.cjs'],output:p.join(base,'stale')}),/Stale/);
 const {createScopedClient}=require('../../scripts/sajimora/mcpClient.cjs');const client=await createScopedClient({allowedRoots:[base],trustedLocal:true});let mcp;
 try{const a=results.baseline.artifacts;const check=()=>client.checkVerification({plan:p.join(a,'plan.json'),runs:[p.join(a,'run.json')],current:JSON.parse(fs.readFileSync(p.join(a,'current.json')))});const first=await check(),warm=await check();assert.deepEqual(first.report.coverage,results.baseline.report.coverage);mcp={startupMs:client.startupMs,firstMs:first.callMs,warmMs:warm.callMs,responseBytes:Buffer.byteLength(JSON.stringify(first.report))};}finally{await client.close();}
 const output={passed:true,fixture,controls:Object.fromEntries(Object.entries(results).map(([k,r])=>[k,{exitCode:r.command.code,elapsedMs:r.elapsedMs,coverage:r.report.coverage,peakProcessRss:r.peakProcessRss,peakSampledHeap:r.peakSampledHeap,artifacts:r.artifacts}])),mcp,modelCalls:0,limitations:['Ordinary unmodified Node tests; seeded fixture containing the ThingsBoard push operation, not ThingsBoard Angular test integration','ThingsBoard frontend checkout has no test script or discovered .spec.ts/.test.ts files','Existing captured assessment required; full extraction excluded','Explicit candidate example required; no claim of exhaustive schema-derived inputs','No automatic test repair or buyer-demand/agent-uplift experiment']};fs.writeFileSync(p.join(base,'result.json'),JSON.stringify(output,null,2));console.log(JSON.stringify(output,null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
