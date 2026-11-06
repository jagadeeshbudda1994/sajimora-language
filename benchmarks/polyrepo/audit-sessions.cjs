'use strict';
const fs=require('fs'),p=require('path'),ts=require('typescript'),crypto=require('crypto');
const optimized=process.argv.includes('--optimized');
const root=p.resolve(__dirname,'../..'),out=p.join(root,optimized?'scratch/mcp-optimized-agent-2026-10-06':'scratch/polyrepo-scored-v1'),sessions=process.env.CODEX_SESSIONS_DIR||p.join(root,'scratch/sessions');
const manifest=JSON.parse(fs.readFileSync(p.join(out,'private/manifest.json'))),hash=x=>crypto.createHash('sha256').update(x).digest('hex');
function inspect(input,run){
 const tree=ts.createSourceFile('tool.js',input,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS),errors=[],commands=[],polls=[];
 function visit(n){
  if(ts.isCallExpression(n)){
   const name=n.expression.getText(tree);
   const pure=['JSON.parse','JSON.stringify'];
   const pureMethod=ts.isPropertyAccessExpression(n.expression)&&['filter','includes','slice','map'].includes(n.expression.name.text);
   if(!['text','tools.exec_command','tools.write_stdin','Promise.all','Promise.allSettled',...pure].includes(name)&&!pureMethod)errors.push('Unexpected JS call: '+name);
   if(name==='tools.exec_command'){
    const object=n.arguments[0];if(!object||!ts.isObjectLiteralExpression(object))errors.push('Nonliteral tool arguments');else{
     const prop=object.properties.find(x=>ts.isPropertyAssignment(x)&&x.name.getText(tree)==='cmd');
     if(!prop||!ts.isStringLiteralLike(prop.initializer))errors.push('Nonliteral command');else{
      const cmd=prop.initializer.text;commands.push(cmd);const prefix='node E:/sajimora-v32/benchmarks/polyrepo/gateway.cjs '+run+' ';
      if(!cmd.startsWith(prefix)||/[\r\n;|&`$<>]/.test(cmd)||!/^node E:\/sajimora-v32\/benchmarks\/polyrepo\/gateway\.cjs R\d\d (list|diff|files|read|search|evidence|check)( |$)/.test(cmd))errors.push('Command outside gateway policy');
     }
    }
   }
   if(name==='tools.write_stdin')polls.push(n.getText(tree));
  }
  if(ts.isImportDeclaration(n)||ts.isNewExpression(n)||ts.isFunctionDeclaration(n)||ts.isFunctionExpression(n))errors.push('Unexpected executable construct');
  ts.forEachChild(n,visit);
 }visit(tree);return {errors,commands,polls};
}
const results=[];
for(const name of fs.readdirSync(sessions)){
 if(!name.endsWith('.jsonl'))continue;const file=p.join(sessions,name);let rows;
 const first=fs.readFileSync(file,'utf8').split('\n',1)[0];let meta;try{meta=JSON.parse(first).payload;}catch{continue;}
 if(!meta.agent_path?.startsWith(optimized?'/root/poly_optimized_r':'/root/poly_score_r'))continue;
 rows=fs.readFileSync(file,'utf8').split('\n').filter(Boolean).map(JSON.parse);const run='R'+meta.agent_path.split('_r').at(-1).toUpperCase(),dir=p.join(out,'runs',run);if(!manifest.runs[run])continue;
 const calls=rows.filter(x=>x.type==='response_item'&&['custom_tool_call','function_call'].includes(x.payload?.type));let errors=[],commands=[],polls=[];
 for(const x of calls){const c=x.payload;if(c.name==='exec'){const audit=inspect(c.input,run);errors.push(...audit.errors);commands.push(...audit.commands);polls.push(...audit.polls);}else if(c.name==='wait'){}else errors.push('Tool outside gateway policy: '+c.name);}
 const finalRows=rows.filter(x=>x.type==='response_item'&&x.payload?.type==='message'&&x.payload?.role==='assistant');let answer;
 for(const x of finalRows){const content=x.payload.content?.map(c=>c.text||'').join('')||'';try{const parsed=JSON.parse(content.replace(/^```json\s*/,'').replace(/\s*```$/,''));if(parsed.run===run)answer=parsed;}catch{}}
 const started=rows.find(x=>x.type==='event_msg'&&x.payload?.type==='task_started')?.timestamp,complete=rows.findLast(x=>x.type==='event_msg'&&x.payload?.type==='task_complete')?.timestamp;
 const usage=rows.filter(x=>x.type==='token_usage_record').at(-1)?.payload.thread_token_usage||rows.filter(x=>x.type==='event_msg'&&x.payload?.type==='token_count').at(-1)?.payload.info?.total_token_usage;
 const maximumRequestInputTokens=Math.max(0,...rows.filter(x=>x.type==='token_usage_record').map(x=>x.payload.usage?.input_tokens||0));
 const contexts=rows.filter(x=>x.type==='turn_context').map(x=>({model:x.payload.model,effort:x.payload.effort}));
 const toolTranscript=rows.filter(x=>x.type==='response_item'&&['custom_tool_call','function_call','custom_tool_call_output','function_call_output'].includes(x.payload?.type)).map(x=>({timestamp:x.timestamp,payload:x.payload}));
 fs.writeFileSync(p.join(dir,'tool-transcript.json'),JSON.stringify(toolTranscript,null,2));if(answer)fs.writeFileSync(p.join(dir,'answer.json'),JSON.stringify(answer,null,2));
 const gatewayPath=p.join(dir,'gateway.jsonl'),gateway=(fs.existsSync(gatewayPath)?fs.readFileSync(gatewayPath,'utf8').split('\n').filter(Boolean).map(JSON.parse):[]).filter(x=>!started||Date.parse(x.at)>=Date.parse(started));
 // Failed gateway requests also have complete transcript outputs. Denied reads supply no source.
 const parsedOutputs=toolTranscript.flatMap(x=>Array.isArray(x.payload.output)?x.payload.output:[]).flatMap(x=>{try{return [JSON.parse(x.text)];}catch{return [];}});
 const failedRequests=parsedOutputs.filter(x=>x.exit_code!==undefined&&x.exit_code!==0);
 const policyDenied=commands.filter(cmd=>{
  const parts=cmd.split(/\s+/),op=parts[3],id=parts[4];
  if(manifest.runs[run].track==='backend-only'&&['files','read','search'].includes(op))return true;
  if(op==='evidence'&&manifest.runs[run].arm!=='generic')return true;
  if(op==='check'&&manifest.runs[run].arm!=='sajimora')return true;
  if(op==='read'&&id&&parts[5])return !fs.existsSync(p.join(out,'private/cases',id,'consumer',parts[5]));
  return false;
 });
 // Large aggregate tool outputs can truncate denial responses. The immutable gateway's
 // pre-read policy independently establishes these denied operations from every literal command.
 const expectedFailures=Math.max(failedRequests.length,policyDenied.length);
 if(gateway.length+expectedFailures!==commands.length)errors.push('Gateway success/denial count does not match tool commands: '+gateway.length+'+'+expectedFailures+'/'+commands.length);
 if(manifest.runs[run].track==='backend-only'&&gateway.some(x=>['files','read','search'].includes(x.op)))errors.push('Backend-only consumer source was served');
 const pricing=manifest.pricing.standardPerMillion;let estimates=null;
 if(usage){const uncached=usage.input_tokens-usage.cached_input_tokens-(usage.cache_write_input_tokens||0);const standard=(uncached*pricing.input+usage.cached_input_tokens*pricing.cachedInput+(usage.cache_write_input_tokens||0)*pricing.cacheWrite+usage.output_tokens*pricing.output)/1e6;estimates={standardUsd:standard,fastUsd:standard*2,actualBilledUsd:null};}
 const result={run,agent:meta.agent_path,sessionId:meta.id,sessionSha256:hash(fs.readFileSync(file)),gatewaySha256:hash(fs.readFileSync(p.join(__dirname,'gateway.cjs'))),started,complete,durationMs:started&&complete?Date.parse(complete)-Date.parse(started):null,usage:usage||null,maximumRequestInputTokens,costEstimate:estimates,contexts,toolCalls:calls.length,gatewayCalls:gateway.length,failedGatewayResponsesVisible:failedRequests.length,policyDeniedRequests:policyDenied.length,denialResponseTruncation:failedRequests.length<policyDenied.length,errors,eligible:!!answer&&!!complete&&!errors.length&&!manifest.discardedRuns?.[run],discarded:manifest.discardedRuns?.[run]||null,hasAnswer:!!answer,processIsolation:false,toolTranscriptAudit:true};
 fs.writeFileSync(p.join(dir,'audit.json'),JSON.stringify(result,null,2));results.push(result);
}
fs.writeFileSync(p.join(out,'session-audits.json'),JSON.stringify(results,null,2));console.log(JSON.stringify(results.map(x=>({run:x.run,eligible:x.eligible,hasAnswer:x.hasAnswer,durationMs:x.durationMs,usage:x.usage,errors:x.errors,discarded:x.discarded})),null,2));
