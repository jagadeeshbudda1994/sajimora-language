'use strict';
const fs=require('fs'),p=require('path'),crypto=require('crypto'),assert=require('assert/strict');
const root=p.resolve(__dirname,'../..'),out=p.join(root,'scratch',process.argv[2]==='R09'?'mcp-optimized-agent-2026-10-06':'polyrepo-scored-v1');
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.name==='.git'?[]:e.isDirectory()?files(p.join(dir,e.name)):[p.join(dir,e.name)]).sort();}
async function main(){
 const [run,op,id,arg,arg2]=process.argv.slice(2);const manifest=JSON.parse(fs.readFileSync(p.join(out,'private/manifest.json')));assert.ok(Object.hasOwn(manifest.runs,run),'Unknown run');const settings=manifest.runs[run];
 const started=performance.now();let result,meta;
 if(op==='list')result={cases:manifest.cases.map(c=>({id:c.id,review:'Review the producer diff for downstream runtime impact; no diff means no seeded change.'})),track:settings.track,arm:settings.arm,commands:['diff CASE','files CASE','read CASE RELATIVE_PATH START_LINE LINE_COUNT','search CASE TEXT','evidence CASE (generic arm only)','check CASE [evidence|full] (sajimora arm only)'],...(settings.optimized?{retrieval:'Start with compact check; use check CASE evidence for pending consumer locations and missing facts. Full dumps are unnecessary when targeted evidence answers the question. One MCP connection is retained for this review.'}:{}),sourcePolicy:'Only use this gateway; evaluator artifacts and outside filesystem access are forbidden.'};
 else {
  const c=manifest.cases.find(c=>c.id===id);assert.ok(c,'Unknown case');const dir=p.join(out,'private/cases',id),consumer=p.join(dir,'consumer');
  if(op==='diff')result={case:id,diff:fs.readFileSync(p.join(dir,'producer.diff'),'utf8'),baseline:c.producerBase,candidate:c.producerCandidate};
  else if(op==='files'){assert.equal(settings.track,'all-source','Consumer source unavailable');result=files(consumer).map(f=>p.relative(consumer,f).replaceAll('\\','/'));}
  else if(op==='read'){
   assert.equal(settings.track,'all-source','Consumer source unavailable');const f=p.resolve(consumer,arg||'');assert.ok(f.startsWith(consumer+p.sep),'Path outside consumer');assert.ok(!f.includes(p.sep+'.git'+p.sep));
   const bytes=fs.readFileSync(f),start=Number(arg2||1),count=Number(process.argv[7]||80);assert.ok(Number.isInteger(start)&&start>0&&Number.isInteger(count)&&count>0&&count<=180);
   result={file:arg,sourceSha256:hash(bytes),lines:bytes.toString().split(/\r?\n/).slice(start-1,start-1+count).map((text,i)=>({line:start+i,text}))};
  }else if(op==='search'){
   assert.equal(settings.track,'all-source','Consumer source unavailable');assert.ok(arg&&arg.length<=200);const matches=[];
   for(const f of files(consumer))fs.readFileSync(f,'utf8').split(/\r?\n/).forEach((text,i)=>{if(text.includes(arg))matches.push({file:p.relative(consumer,f).replaceAll('\\','/'),line:i+1,text});});result=matches.slice(0,80);
  }else if(op==='evidence'){
   assert.equal(settings.arm,'generic','Generic evidence tool unavailable');const artifact=JSON.parse(fs.readFileSync(p.join(dir,'frontend.json')));const route=c.family==='widget'?'/api/widgetTypeFqns':'/api/invoice';
   result={snapshot:artifact.snapshot,integrity:artifact.integrity,complete:artifact.completeness.complete,contracts:artifact.payload.clientContracts.filter(x=>x.normalizedRoute.split('?')[0]===route),notice:'Source-derived consumer contracts only. No compatibility comparison or grader answer. Assertions do not validate JSON; incomplete evidence is not compatible. Endpoint-specific unresolved evidence is retained in each contract; repository-wide unrelated diagnostics are omitted.'};
  }else if(op==='check'){
   assert.equal(settings.arm,'sajimora','Sajimora tool unavailable');
   if(settings.warmBroker){
    const ipc=p.join(out,'private/warm-ipc'),request=p.join(ipc,crypto.randomUUID()+'.request.json');assert.ok(fs.existsSync(p.join(ipc,'ready.json')),'Persistent service not ready');fs.writeFileSync(request,JSON.stringify({id,detail:arg==='full'?'full':arg==='evidence'?'evidence':'summary'}));const target=request.replace('.request.json','.result.json'),until=Date.now()+120000;
    while(!fs.existsSync(target)){if(Date.now()>until)throw Error('Warm service timeout');await new Promise(resolve=>setTimeout(resolve,50));}
    const response=JSON.parse(fs.readFileSync(target));assert.equal(response.isError,false);result=response.result;meta={...response.meta,serviceState:settings.optimized?'persistent-session':'prewarmed-persistent'};
   }else{
   const {Client}=require('@modelcontextprotocol/sdk/client/index.js'),{StdioClientTransport}=require('@modelcontextprotocol/sdk/client/stdio.js');const client=new Client({name:'scored-agent',version:'1.0.0'});
   const before=performance.now();const transport=new StdioClientTransport({command:process.execPath,args:[p.join(root,'scripts/sajimora/mcpServer.cjs'),'--allowed-root',dir,'--trusted-local'],cwd:root,stderr:'pipe'});transport.stderr?.on('data',()=>{});
   try{await client.connect(transport);const startupMs=performance.now()-before,callStart=performance.now();const r=await client.callTool({name:'sajimora_check_contract',arguments:{base:p.join(dir,'base.json'),candidate:p.join(dir,'candidate.json'),targets:[p.join(dir,'frontend.json')],assessUnchanged:true,detail:arg==='full'?'full':'summary'}},undefined,{timeout:120000});assert.notEqual(r.isError,true);result=r.structuredContent;meta={startupMs,callMs:performance.now()-callStart,...r._meta?.sajimora};}finally{await client.close();}
   }
  }else throw Error('Unsupported operation');
 }
 const serialized=JSON.stringify(result);fs.appendFileSync(p.join(out,'runs',run,'gateway.jsonl'),JSON.stringify({at:new Date().toISOString(),run,op,id,arg,arg2,durationMs:performance.now()-started,resultBytes:Buffer.byteLength(serialized),resultSha256:hash(serialized),meta})+'\n');console.log(serialized);
}
main().catch(e=>{console.error(JSON.stringify({error:String(e)}));process.exitCode=1;});
