'use strict';
const fs=require('fs'),p=require('path'),crypto=require('crypto');
const root=p.resolve(__dirname,'../..'),suite=p.join(root,'scratch/whole-repo-envelope-2026-10-06'),sessions=process.env.CODEX_SESSIONS_DIR||p.join(root,'scratch/sessions'),sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const audits=[];
for(const name of fs.readdirSync(sessions)){
 if(!name.endsWith('.jsonl'))continue;const f=p.join(sessions,name),raw=fs.readFileSync(f,'utf8'),first=JSON.parse(raw.split('\n',1)[0]);
 const agent=first.payload.agent_path;if(!['/root/envelope_with','/root/envelope_without'].includes(agent))continue;
 const rows=raw.split('\n').filter(Boolean).map(JSON.parse),arm=agent.endsWith('_without')?'without':'with',dir=p.join(suite,arm);
 const start=rows.find(x=>x.type==='event_msg'&&x.payload?.type==='task_started')?.timestamp,end=rows.findLast(x=>x.type==='event_msg'&&x.payload?.type==='task_complete')?.timestamp;
 const usage=rows.filter(x=>x.type==='token_usage_record').at(-1)?.payload.thread_token_usage;
 const transcript=rows.filter(x=>x.type==='response_item'&&['custom_tool_call','function_call','custom_tool_call_output','function_call_output'].includes(x.payload?.type));
 fs.writeFileSync(p.join(dir,'tool-transcript.json'),JSON.stringify(transcript,null,2));
 const contexts=rows.filter(x=>x.type==='turn_context').map(x=>({model:x.payload.model,effort:x.payload.effort}));
 const maximumRequestInputTokens=Math.max(0,...rows.filter(x=>x.type==='token_usage_record').map(x=>x.payload.usage?.input_tokens||0));
 let costEstimate=null;if(usage){const uncached=usage.input_tokens-usage.cached_input_tokens-(usage.cache_write_input_tokens||0);costEstimate={standardUsd:(uncached*2+usage.cached_input_tokens*.1+(usage.cache_write_input_tokens||0)*2.5+usage.output_tokens*10)/1e6,fastUsd:(uncached*2+usage.cached_input_tokens*.1+(usage.cache_write_input_tokens||0)*2.5+usage.output_tokens*10)/1e6*2,actualBilledUsd:null};}
 const audit={arm,agent,sessionId:first.payload.id,sessionSha256:sha(raw),started:start,completed:end,agentElapsedMs:start&&end?Date.parse(end)-Date.parse(start):null,usage,costEstimate,maximumRequestInputTokens,contexts,toolCalls:transcript.filter(x=>['custom_tool_call','function_call'].includes(x.payload.type)).length,accessAudit:'Requires independent review of tool-transcript.json and generated scanner code; not OS isolation'};
 fs.writeFileSync(p.join(dir,'agent-audit.json'),JSON.stringify(audit,null,2));audits.push(audit);
}
fs.writeFileSync(p.join(suite,'agent-audits.json'),JSON.stringify(audits,null,2));console.log(JSON.stringify(audits,null,2));
