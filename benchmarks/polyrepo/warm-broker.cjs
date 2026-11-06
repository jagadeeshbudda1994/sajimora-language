'use strict';
const fs=require('fs'),p=require('path'),crypto=require('crypto');
const {Client}=require('@modelcontextprotocol/sdk/client/index.js'),{StdioClientTransport}=require('@modelcontextprotocol/sdk/client/stdio.js');
const root=p.resolve(__dirname,'../..'),lazy=process.argv.includes('--lazy'),suite=p.join(root,'scratch',lazy?'mcp-optimized-agent-2026-10-06':'polyrepo-scored-v1'),ipc=p.join(suite,'private/warm-ipc');
async function main(){
 fs.mkdirSync(ipc,{recursive:true});const client=new Client({name:'polyrepo-warm-agent',version:'1'}),transport=new StdioClientTransport({command:process.execPath,args:[p.join(root,'scripts/sajimora/mcpServer.cjs'),'--allowed-root',p.join(suite,'private/cases'),'--trusted-local'],cwd:root,stderr:'pipe'});transport.stderr?.on('data',()=>{});await client.connect(transport);
 function args(id,detail='summary'){const dir=p.join(suite,'private/cases',id);return {base:p.join(dir,'base.json'),candidate:p.join(dir,'candidate.json'),targets:[p.join(dir,'frontend.json')],assessUnchanged:true,detail,...(detail==='evidence'?{endpoint:['T01','T04'].includes(id)?'/api/widgetTypeFqns':'/api/invoice'}:{})};}
 const prewarm=[];if(!lazy)for(const id of ['T01','T02','T03','T04']){const before=performance.now(),r=await client.callTool({name:'sajimora_check_contract',arguments:args(id)},undefined,{timeout:120000});if(r.isError)throw Error('Prewarm failed');prewarm.push({id,callMs:performance.now()-before,meta:r._meta?.sajimora});}
 fs.writeFileSync(p.join(ipc,'ready.json'),JSON.stringify({at:new Date().toISOString(),prewarm},null,2));console.log('Warm MCP ready');
 let stopping=false;process.on('SIGINT',()=>{stopping=true;});process.on('SIGTERM',()=>{stopping=true;});
 try{while(!stopping){for(const name of fs.readdirSync(ipc).filter(n=>n.endsWith('.request.json'))){const request=p.join(ipc,name),target=request.replace('.request.json','.result.json');if(fs.existsSync(target))continue;const x=JSON.parse(fs.readFileSync(request));if(!['T01','T02','T03','T04'].includes(x.id))throw Error('Unknown case');const before=performance.now(),r=await client.callTool({name:'sajimora_check_contract',arguments:args(x.id,x.detail)},undefined,{timeout:120000});fs.writeFileSync(target,JSON.stringify({result:r.structuredContent,meta:{callMs:performance.now()-before,...r._meta?.sajimora},isError:!!r.isError}));}await new Promise(resolve=>setTimeout(resolve,50));}}finally{await client.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
