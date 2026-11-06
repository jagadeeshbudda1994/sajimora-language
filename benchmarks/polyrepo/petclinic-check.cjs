'use strict';
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict');
const {createScopedClient}=require('../../scripts/sajimora/mcpClient.cjs');
const dir=p.resolve(__dirname,'../../rust/audit/polyrepo-real-petclinic-2026-10-06');
(async()=>{
 const client=await createScopedClient({allowedRoots:[dir],trustedLocal:true});try{
  const input={base:p.join(dir,'base.json'),candidate:p.join(dir,'candidate.json'),targets:[p.join(dir,'frontend.json')],assessUnchanged:true};
  for(const file of [input.base,input.candidate])assert.equal(JSON.parse(fs.readFileSync(file)).payload.endpoints.some(e=>e.identity.normalizedRoute.rawPath.includes('owners')),false);
  const first=await client.check(input),warm=await client.check(input),control=await client.check({...input,candidate:input.base});
  assert.equal(first.report.coverage.completed,0);assert.equal(first.report.extraction.complete,false);assert.ok(first.report.extraction.evidenceRequests.some(g=>g.code==='UNRESOLVED_ROUTE'&&g.examples.some(e=>e.reason.includes('Inherited Spring mappings'))));assert.equal(first.report.assessments.length,0);assert.equal(control.report.coverage.breaks,0);assert.equal(warm.meta.cache,'hit');
  const runtime=JSON.parse(fs.readFileSync(p.join(dir,'runtime-controls.json'))),result={runtimeControlsPassed:runtime.passed,engineCompletedAssessments:0,engineBreaks:0,engineConditionalFindings:first.report.conditionalFindings.length,extraction:first.report.extraction,engineOutcome:'EVIDENCE_REQUIRED: owner endpoint mappings are generated interfaces absent from the source snapshot; producer profile, dynamic route and template qualification also remain incomplete',comparison:{genericExtractedEvidenceAlsoMissingOwnerEndpoint:true,freshAgentComparison:null},startupMs:client.startupMs,firstMs:first.callMs,warmMs:warm.callMs,responseBytes:Buffer.byteLength(JSON.stringify(first.report)),modelCalls:0};
  fs.writeFileSync(p.join(dir,'mcp-result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));
 }finally{await client.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
