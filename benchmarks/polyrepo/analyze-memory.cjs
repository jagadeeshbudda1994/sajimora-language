'use strict';
function analyze(rows,samples,id){
 const cold=samples.filter(x=>x.id===id&&x.phase==='cold'),prewarm=samples.find(x=>x.id===id&&x.phase==='prewarm');
 const starts=rows.filter(x=>x.event==='start');
 function serverFor(s){return starts.find(x=>x.role==='mcp-server'&&x.at>=s.startMs-s.startupMs-30&&x.at<=s.startMs);}
 const serverPids=new Set(cold.map(serverFor).filter(Boolean).map(x=>x.pid));
 const checkerPids=new Set(starts.filter(x=>x.role==='checker'&&cold.some(s=>x.at>=s.startMs&&x.at<=s.endMs)).map(x=>x.pid));
 const coldPids=new Set([...serverPids,...checkerPids]),coldRows=rows.filter(x=>coldPids.has(x.pid));
 const warmPid=serverFor(prewarm)?.pid,warmRows=rows.filter(x=>x.pid===warmPid);
 const max=(xs,key,pids)=>Math.max(0,...xs.filter(x=>!pids||pids.has(x.pid)).map(x=>x[key]||0));
 const serverRss=max(coldRows,'lifetimeMaxRssBytes',serverPids),checkerRss=max(coldRows,'lifetimeMaxRssBytes',checkerPids);
 const live=new Map(),lastExit=new Map();for(const x of coldRows)if(x.event==='exit')lastExit.set(x.pid,Math.max(lastExit.get(x.pid)||0,x.at));let concurrent=0;
 for(const x of [...coldRows].sort((a,b)=>a.at-b.at)){live.set(x.pid,x.rss);concurrent=Math.max(concurrent,[...live.values()].reduce((a,b)=>a+b,0));if(x.event==='exit'&&x.at===lastExit.get(x.pid))live.delete(x.pid);}
 return {coldServerLifetimePeakRssBytes:serverRss,coldCheckerLifetimePeakRssBytes:checkerRss,coldSumIndividualPeakRssBoundBytes:serverRss+checkerRss,coldLatestConcurrentSampleRssPeakBytes:concurrent,coldServerSampledPeakThreadHeapBytes:max(coldRows,'heapUsed',serverPids),coldCheckerSampledPeakThreadHeapBytes:max(coldRows,'heapUsed',checkerPids),warmServerLifetimePeakRssBytes:max(warmRows,'lifetimeMaxRssBytes'),warmServerSampledPeakThreadHeapBytes:max(warmRows,'heapUsed'),warmIncludesPrewarmAllocations:true,heapDefinition:'Maximum sampled heapUsed in one reporting JS thread; worker-thread heaps are not summed',serverPids:[...serverPids],checkerPids:[...checkerPids],warmServerPid:warmPid};
}
module.exports={analyze};
if(require.main===module){const fs=require('fs'),p=require('path'),dir=p.resolve(__dirname,'../../scratch/polyrepo-scored-v1/profile'),result=JSON.parse(fs.readFileSync(p.join(dir,'result.json'))),rows=fs.readFileSync(p.join(dir,'memory.jsonl'),'utf8').split('\n').filter(Boolean).map(JSON.parse);for(const id of Object.keys(result.fixtures))result.fixtures[id].memory=analyze(rows,result.samples,id);fs.writeFileSync(p.join(dir,'result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(Object.fromEntries(Object.entries(result.fixtures).map(([id,x])=>[id,x.memory])),null,2));}
