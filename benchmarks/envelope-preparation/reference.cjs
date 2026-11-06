'use strict';
// Independent source-site inventory, not a complete semantic oracle.
const fs=require('fs'),p=require('path'),cp=require('child_process'),crypto=require('crypto'),ts=require('typescript');
const root=p.resolve(__dirname,'../..'),repo='E:/thingsboard',out=p.join(root,'scratch/whole-repo-envelope-2026-10-06/private');fs.mkdirSync(out,{recursive:true});
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const files=cp.execFileSync('git',['-C',repo,'ls-files'],{encoding:'utf8',maxBuffer:32*1024*1024}).trim().split('\n');
const calls=[],mappings=[];let java=0,jsTs=0;
for(const file of files){
 if(!file.endsWith('.java')&&!(/\.(?:[jt]sx?|[mc][jt]s)$/.test(file)&&!/\.d\.[cm]?ts$/.test(file)))continue;
 const bytes=fs.readFileSync(p.join(repo,file)),text=bytes.toString('utf8'),sourceSha256=sha(bytes);
 if(file.endsWith('.java')){
  java++;if(!/@(?:RestController|Controller)\b/.test(text))continue;
  const lines=text.split(/\r?\n/);
  for(const m of text.matchAll(/@(Get|Post|Put|Delete|Patch)Mapping\s*\(\s*(?:value\s*=\s*|path\s*=\s*)?"([^"\n]+)"[^)]*\)/g)){
   const line=text.slice(0,m.index).split('\n').length;
   // Excludes class-level declarations and records the literal annotation independently.
   if(!/\b(?:public|protected)\s+(?!class\b)/.test(text.slice(m.index+m[0].length,m.index+m[0].length+1800)))continue;
   mappings.push({file,line,sourceSha256,httpMethod:m[1].toUpperCase(),literalPath:m[2],sourceExcerpt:lines.slice(Math.max(0,line-3),line+8).join('\n')});
  }
 }else{
  jsTs++;if(!/\bHttpClient\b/.test(text)||!/(?:\bhttp\s*:\s*HttpClient\b|\bhttpClient\s*:\s*HttpClient\b)/.test(text))continue;
  const sf=ts.createSourceFile(file,text,ts.ScriptTarget.Latest,true,/\.tsx$/.test(file)?ts.ScriptKind.TSX:/\.[cm]?jsx?$/.test(file)?ts.ScriptKind.JS:ts.ScriptKind.TS);
  function walk(n){if(ts.isCallExpression(n)&&ts.isPropertyAccessExpression(n.expression)&&['get','post','put','delete','patch','head','options','request'].includes(n.expression.name.text)&&/^this\.(?:http|httpClient)$/.test(n.expression.expression.getText(sf))){const start=n.getStart(sf),line=sf.getLineAndCharacterOfPosition(start).line+1,a=n.arguments[0];calls.push({file,line,sourceSha256,httpMethod:n.expression.name.text.toUpperCase(),literalPath:a&&ts.isStringLiteralLike(a)?a.text:null,usage:n.getText(sf).slice(0,500),sourceExcerpt:text.split(/\r?\n/).slice(Math.max(0,line-4),line+6).join('\n')});}ts.forEachChild(n,walk);}walk(sf);
 }
}
const choose=(a,n)=>a.map(x=>({...x,sampleKey:sha(x.file+':'+x.line+':TB-envelope-v1')})).sort((a,b)=>a.sampleKey.localeCompare(b.sampleKey)).slice(0,n);
const result={revision:'0439df09f31b0e8101b9f0a6be556c087d86818d',createdAt:new Date().toISOString(),scope:{trackedFiles:files.length,javaFiles:java,jsTsFiles:jsTs},limitations:['Mappings are an independently detected literal-annotation candidate set, not a full Spring route oracle','HTTP sample restricted to direct calls on explicitly injected HttpClient; factory/alias/other-client recall is not measured','Sampled candidates require source review before semantic grading'],mappingCandidates:mappings.length,httpCallSites:calls.length,sample:{mappings:choose(mappings,12),calls:choose(calls,20)},allCallSites:calls};
fs.writeFileSync(p.join(out,'source-reference.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({scope:result.scope,mappings:mappings.length,calls:calls.length,samples:32}));
