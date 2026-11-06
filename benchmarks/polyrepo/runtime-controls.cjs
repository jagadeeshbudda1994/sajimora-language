'use strict';
const fs=require('fs'),p=require('path'),cp=require('child_process'),vm=require('vm'),ts=require('typescript'),assert=require('assert/strict'),crypto=require('crypto');
const root=p.resolve(__dirname,'../..'),out=p.join(root,'scratch/polyrepo-scored-v1'),hash=x=>crypto.createHash('sha256').update(x).digest('hex');
function widget(){
 const file=p.join(out,'private/cases/T01/consumer/ui-ngx/src/app/core/http/widget.service.ts'),bytes=fs.readFileSync(file),tree=ts.createSourceFile('widget.service.ts',bytes.toString(),ts.ScriptTarget.Latest,true);let target;
 function visit(n){if(ts.isMethodDeclaration(n)&&n.name.getText(tree)==='addWidgetFqnToWidgetBundle'){function find(x){if(ts.isArrowFunction(x)&&x.getText(tree).includes('widgetsBundleFqn.push(fqn)'))target=x;ts.forEachChild(x,find);}find(n);}ts.forEachChild(n,visit);}visit(tree);assert.ok(target,'Actual source callback not found');
 const js=ts.transpileModule('const callback = '+target.getText(tree)+';', {compilerOptions:{target:ts.ScriptTarget.ES2020}}).outputText;
 let updated;
 const receiver={updateWidgetsBundleWidgetFqns:(id,values)=>{updated={id,values};return values;}};
 // Arrow callbacks capture the service's lexical this when the method creates them.
 const context=vm.createContext({fqn:'new-widget',widgetsBundleId:'bundle',config:undefined,receiver});
 const callback=new vm.Script('(function(){'+js+'\nreturn callback;}).call(receiver)').runInContext(context);
 const before=['existing-widget'];callback.call(receiver,before);assert.deepEqual(updated.values,['existing-widget','new-widget']);
 let negative;try{callback.call(receiver,{});negative={failed:false};}catch(e){negative={failed:true,error:String(e)};}assert.equal(negative.failed,true);assert.match(negative.error,/push/);
 const candidate=fs.readFileSync(p.join(out,'private/cases/T01/producer/application/src/main/java/org/thingsboard/server/controller/WidgetTypeController.java'),'utf8');assert.ok(candidate.includes('java.util.Map<String, String>'));assert.ok(candidate.includes('new java.util.HashMap<>()'));
 return {sourceSha256:hash(bytes),callbackLine:tree.getLineAndCharacterOfPosition(target.getStart(tree)).line+1,unmodifiedCandidate:negative,baselineArrayPass:true,transport:'Actual source callback executed in VM with successful-response body; RxJS scheduling/interceptors and Java deployment not executed'};
}
function deep(){
 const script=p.join(__dirname,'internal.cjs'),consumer=p.join(out,'private/cases/T03/consumer/frontend');
 const negative=cp.spawnSync(process.execPath,[script,'grade',consumer],{cwd:root,encoding:'utf8'});assert.notEqual(negative.status,0);assert.match(negative.stderr,/toFixed/);
 const compatible=cp.spawnSync(process.execPath,[script,'grade',consumer,'compatible'],{cwd:root,encoding:'utf8'});assert.equal(compatible.status,0,compatible.stderr);
 const positive=p.join(out,'private/positive-deep');if(!fs.existsSync(positive))fs.cpSync(consumer,positive,{recursive:true});const money=p.join(positive,'money.ts');fs.writeFileSync(money,fs.readFileSync(p.join(consumer,'money.ts'),'utf8').replace('value.toFixed(2)','Number(value).toFixed(2)'));
 const repaired=cp.spawnSync(process.execPath,[script,'grade',positive],{cwd:root,encoding:'utf8'});assert.equal(repaired.status,0,repaired.stderr);
 return {unmodifiedCandidate:{failed:true,error:negative.stderr.split('\n')[0]},compatible:JSON.parse(compatible.stdout),positiveControl:JSON.parse(repaired.stdout),transport:'Actual frontend modules with mocked JSON fetch; no backend deployment'};
}
const result={at:new Date().toISOString(),graderSha256:hash(fs.readFileSync(__filename)),widget:widget(),deep:deep(),independentOfSajimora:true};fs.writeFileSync(p.join(out,'private/runtime-controls.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));
