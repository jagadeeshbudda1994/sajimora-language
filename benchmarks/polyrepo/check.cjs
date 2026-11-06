const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const {Client}=require('@modelcontextprotocol/sdk/client/index.js');
const {StdioClientTransport}=require('@modelcontextprotocol/sdk/client/stdio.js');
const root=path.resolve(__dirname,'../..'),dir=path.join(root,'scratch/polyrepo-benchmark-internal-v0/evaluator');
async function main(){
 const client=new Client({name:'internal-polyrepo',version:'0.1.0'}),started=performance.now();
 const transport=new StdioClientTransport({command:process.execPath,args:[path.join(root,'scripts/sajimora/mcpServer.cjs'),'--allowed-root',dir,'--trusted-local'],cwd:root,stderr:'pipe'});
 transport.stderr?.on('data',()=>{});
 const rows=[];await client.connect(transport);const startupMs=performance.now()-started;
 try {
  const args={base:path.join(dir,'base.json'),candidate:path.join(dir,'candidate.json'),targets:[path.join(dir,'frontend.json')],assessUnchanged:true};
  for(const [label,options] of [['cold',args],['warm',args],['compatible',{...args,candidate:args.base}],['pending-evidence',{...args,detail:'full'}]]) {
   const start=performance.now(),result=await client.callTool({name:'sajimora_check_contract',arguments:options},undefined,{timeout:120000});assert.notEqual(result.isError,true);
   assert.equal(result.structuredContent.coverage.breaks,0);
   rows.push({label,callMs:performance.now()-start,meta:result._meta?.sajimora,coverage:result.structuredContent.coverage,resultBytes:Buffer.byteLength(JSON.stringify(result.structuredContent))});
   fs.writeFileSync(path.join(dir,label+'.result.json'),JSON.stringify(result.structuredContent,null,2));
  }
  assert.equal(rows[0].meta.cache,'miss');assert.equal(rows[1].meta.cache,'hit');assert.equal(rows[2].meta.cache,'miss');assert.equal(rows[3].meta.cache,'hit');
 }finally{await client.close();}
 const result={startupMs,rows,agentUsage:null,pricing:null,osCacheCleared:false,measurement:'Local MCP calls only; artifact preparation excluded',falsePositiveCheck:'No proved break for unchanged control',qualification:'Seeded runtime break remains pending in engine, counted as missed proof rather than compatible'};
 fs.writeFileSync(path.join(dir,'mcp-run.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1});
