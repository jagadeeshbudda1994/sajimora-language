'use strict';
const fs=require('fs'),p=require('path'),cp=require('child_process'),crypto=require('crypto');
const root=p.resolve(__dirname,'../..'),out=p.join(root,'scratch/polyrepo-scored-v1');
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
function write(f,x){fs.mkdirSync(p.dirname(f),{recursive:true});fs.writeFileSync(f,JSON.stringify(x,null,2)+'\n');}
function git(dir,args){return cp.execFileSync('git',['-C',dir,...args],{encoding:'utf8',stdio:['ignore','pipe','pipe']}).trim();}
function freeze(dir){git(dir,['init','--quiet']);git(dir,['add','.']);git(dir,['-c','user.name=Benchmark','-c','user.email=benchmark@localhost','commit','--quiet','-m','Frozen evaluation source']);return git(dir,['rev-parse','HEAD']);}
function main(){
 if(fs.existsSync(out))throw Error('Refusing to overwrite scored run');fs.mkdirSync(out,{recursive:true});
 const deep=p.join(root,'scratch/deep-propagation-qualified-2026-10-06/source');
 const widget='application/src/main/java/org/thingsboard/server/controller/WidgetTypeController.java';
 const widgetBase=cp.execFileSync('git',['-C','E:/thingsboard','show','0439df09f31b0e8101b9f0a6be556c087d86818d:'+widget]);
 const widgetAfter=fs.readFileSync(p.join(root,'scratch/agent-polyrepo-pilot-2026-10-06/run-a/backend',widget));
 const widgetConsumer=cp.execFileSync('git',['-C','E:/thingsboard','show','0439df09f31b0e8101b9f0a6be556c087d86818d:ui-ngx/src/app/core/http/widget.service.ts']);
 const cases=[{id:'T01',family:'widget',changed:true},{id:'T02',family:'invoice',changed:false},{id:'T03',family:'invoice',changed:true},{id:'T04',family:'widget',changed:false}];
 const manifest={schema:1,createdAt:new Date().toISOString(),independentBreakingTasks:2,realSourceSeededMigrations:1,syntheticMigrations:1,compatibleControls:2,cases:[],runs:{},pricing:{source:'https://developers.openai.com/api/docs/pricing',model:'gpt-6.1-sol',standardPerMillion:{input:2,cachedInput:.1,cacheWrite:2.5,output:10},fastMultiplier:2,actualBilling:false},isolation:'Restricted gateway plus independent full-session tool-call audit; not OS isolation'};
 for(const c of cases){
  const dir=p.join(out,'private/cases',c.id),producer=p.join(dir,'producer'),consumer=p.join(dir,'consumer');fs.mkdirSync(producer,{recursive:true});fs.mkdirSync(consumer,{recursive:true});
  let producerFile;
  if(c.family==='widget'){
   producerFile=widget;fs.mkdirSync(p.dirname(p.join(producer,widget)),{recursive:true});fs.writeFileSync(p.join(producer,widget),widgetBase);
   const f='ui-ngx/src/app/core/http/widget.service.ts';fs.mkdirSync(p.dirname(p.join(consumer,f)),{recursive:true});fs.writeFileSync(p.join(consumer,f),widgetConsumer);
  }else{
   fs.cpSync(p.join(deep,'src'),p.join(producer,'src'),{recursive:true});fs.copyFileSync(p.join(deep,'pom.xml'),p.join(producer,'pom.xml'));
   fs.cpSync(p.join(deep,'frontend'),p.join(consumer,'frontend'),{recursive:true});producerFile='src/main/java/pilot/Total.java';
   fs.writeFileSync(p.join(producer,producerFile),fs.readFileSync(p.join(deep,producerFile),'utf8').replace('public String amount','public double amount'));
  }
  const producerBase=freeze(producer),consumerRevision=freeze(consumer);
  if(c.changed){fs.writeFileSync(p.join(producer,producerFile),c.family==='widget'?widgetAfter:fs.readFileSync(p.join(deep,producerFile)));git(producer,['add','.']);git(producer,['-c','user.name=Benchmark','-c','user.email=benchmark@localhost','commit','--quiet','-m','Seed producer response migration']);}
  const producerCandidate=git(producer,['rev-parse','HEAD']);fs.writeFileSync(p.join(dir,'producer.diff'),git(producer,['diff','--ignore-space-at-eol',producerBase,producerCandidate]));
  const audit=p.join(root,'rust/audit',c.family==='widget'?'thingsboard-widget-obligations-2026-10-06':'deep-propagation-2026-10-06');
  for(const name of ['base','candidate','frontend'])fs.copyFileSync(p.join(audit,c.changed||name!=='candidate'?name+'.json':'base.json'),p.join(dir,name+'.json'));
  manifest.cases.push({...c,producerBase,producerCandidate,consumerRevision,producerFile,sourceHash:hash(c.family==='widget'?widgetConsumer:fs.readFileSync(p.join(consumer,'frontend/money.ts'))),artifactProvenance:p.relative(root,audit).replaceAll('\\','/'),artifactOriginalSnapshotRetained:true});
 }
 let n=0;for(const track of ['all-source','backend-only'])for(const arm of ['search','generic','sajimora']){const run='R'+String(++n).padStart(2,'0');manifest.runs[run]={track,arm};fs.mkdirSync(p.join(out,'runs',run),{recursive:true});}
 write(p.join(out,'private/manifest.json'),manifest);console.log(JSON.stringify({out,cases:cases.length,runs:manifest.runs}));
}
main();
