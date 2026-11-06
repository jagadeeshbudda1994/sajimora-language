'use strict';
const fs=require('fs'),p=require('path'),assert=require('assert/strict');
const {Client}=require('@modelcontextprotocol/sdk/client/index.js'),{StdioClientTransport}=require('@modelcontextprotocol/sdk/client/stdio.js');
const root=p.resolve(__dirname,'../..'),suite=p.join(root,'scratch/polyrepo-scored-v1'),out=p.join(suite,'profile');
const {getEncoding}=require(p.join(root,'scratch/mcp-latency-2026-10-06/node_modules/js-tiktoken'));
async function main(){
 if(fs.existsSync(out))throw Error('Profile already exists; preserve it and choose a new output version for repeats');fs.mkdirSync(out);
 const samples=[],memory=p.join(out,'memory.jsonl');let callIndex=0;
 async function connect(){const before=performance.now(),client=new Client({name:'polyrepo-profile',version:'1'});const transport=new StdioClientTransport({command:process.execPath,args:[p.join(root,'scripts/sajimora/mcpServer.cjs'),'--allowed-root',p.join(suite,'private/cases'),'--trusted-local'],cwd:root,env:{...process.env,SAJIMORA_MEMORY_PROFILE:memory,NODE_OPTIONS:'--require='+p.join(root,'scripts/sajimora/memorySampler.cjs').replaceAll('\\','/')},stderr:'pipe'});transport.stderr?.on('data',()=>{});await client.connect(transport);return {client,startupMs:performance.now()-before};}
 async function call(session,id,phase,detail='summary'){const dir=p.join(suite,'private/cases',id),args={base:p.join(dir,'base.json'),candidate:p.join(dir,'candidate.json'),targets:[p.join(dir,'frontend.json')],assessUnchanged:true,detail};const at=Date.now(),before=performance.now(),result=await session.client.callTool({name:'sajimora_check_contract',arguments:args},undefined,{timeout:120000});assert.notEqual(result.isError,true);const row={index:++callIndex,id,phase,startMs:at,endMs:Date.now(),callMs:performance.now()-before,startupMs:session.startupMs,meta:result._meta?.sajimora,coverage:result.structuredContent.coverage};samples.push(row);fs.writeFileSync(p.join(out,'samples.json'),JSON.stringify(samples,null,2));console.log(JSON.stringify(row));return {result,args};}
 const payloads={};
 for(const id of ['T01','T03']){
  for(let i=0;i<3;i++){const s=await connect();try{const r=await call(s,id,'cold');assert.equal(r.result._meta.sajimora.cache,'miss');payloads[id]={summary:r.result.structuredContent,request:r.args};}finally{await s.client.close();}}
  const s=await connect();try{await call(s,id,'prewarm');for(let i=0;i<5;i++){const r=await call(s,id,'warm');assert.equal(r.result._meta.sajimora.cache,'hit');assert.deepEqual(r.result.structuredContent,payloads[id].summary);}const r=await call(s,id,'warm-full','full');payloads[id].full=r.result.structuredContent;}finally{await s.client.close();}
 }
 const rows=fs.readFileSync(memory,'utf8').split('\n').filter(Boolean).map(JSON.parse),encoding=getEncoding('o200k_base');
 const result={createdAt:new Date().toISOString(),samples,fixtures:{},limitations:['Fresh processes; OS filesystem caches not cleared','Comparison only; source extraction excluded','Node MCP and scoped checker, not native Rust adapter','50 ms heap/RSS samples can miss transient peaks','Sum of individual OS lifetime peak RSS is a conservative bound, not simultaneous aggregate','Remote model heap/RSS unavailable','Tokenizer proxy is not provider token usage']};
 for(const id of ['T01','T03']){
  const cold=samples.filter(x=>x.id===id&&x.phase==='cold'),warm=samples.filter(x=>x.id===id&&x.phase==='warm');
  function stats(xs){const values=xs.map(x=>x.callMs).sort((a,b)=>a-b);return {n:xs.length,minMs:values[0],medianMs:values[Math.floor(values.length/2)],maxMs:values.at(-1)};}
  const coldPids=new Set(rows.filter(x=>cold.some(s=>x.at>=s.startMs-s.startupMs-250&&x.at<=s.endMs+250)).map(x=>x.pid));
  const coldRows=rows.filter(x=>coldPids.has(x.pid)),warmRange=samples.filter(x=>x.id===id&&['prewarm','warm','warm-full'].includes(x.phase));
  const warmPids=new Set(rows.filter(x=>warmRange.some(s=>x.at>=s.startMs&&x.at<=s.endMs)&&x.role==='mcp-server').map(x=>x.pid));
  const warmRows=rows.filter(x=>warmPids.has(x.pid));
  function max(xs,key,role){return Math.max(0,...xs.filter(x=>!role||x.role===role).map(x=>x[key]||0));}
  const serverRss=max(coldRows,'lifetimeMaxRssBytes','mcp-server'),checkerRss=max(coldRows,'lifetimeMaxRssBytes','checker');
  const tokens=Object.fromEntries(['summary','full','request'].map(k=>{const serialized=JSON.stringify(payloads[id][k]);return [k,{bytes:Buffer.byteLength(serialized),o200kBaseTokens:encoding.encode(serialized).length}];}));
  result.fixtures[id]={cold:stats(cold),warm:stats(warm),startupRangeMs:[Math.min(...cold.map(x=>x.startupMs)),Math.max(...cold.map(x=>x.startupMs))],memory:require('./analyze-memory.cjs').analyze(rows,samples,id),payloads:tokens,coverage:payloads[id].summary.coverage};
 }
 fs.writeFileSync(p.join(out,'result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result.fixtures,null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
