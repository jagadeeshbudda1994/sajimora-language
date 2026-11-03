const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {execFileSync}=require('node:child_process');
const directory=__dirname,repository=path.join(directory,'liferay-portal');
const revision=execFileSync('git',['-C',repository,'rev-parse','HEAD'],{encoding:'utf8'}).trim();
const files=fs.readFileSync(path.join(directory,'liferay-paths.txt'),'utf8').replace(/^\uFEFF/,'').split(/\r?\n/).filter(Boolean);
const metrics={repository:'https://github.com/liferay/liferay-portal',revision,measurement:'Physical lines and nonblank physical lines; includes comments. Not cloc code-only SLOC.',sourceGroups:{},missingSourceFiles:[],frameworkEvidence:{jaxRsFiles:0,springMvcFiles:0},measuredFiles:0};
const bucket=()=>({files:0,bytes:0,physicalLines:0,nonblankLines:0,generatedMarkerFiles:0,generatedMarkerPhysicalLines:0,testPathFiles:0,testPathPhysicalLines:0,mainWebResourceFiles:0,mainWebResourcePhysicalLines:0});
for(const file of files){
 const extension=path.extname(file).toLowerCase();
 const group=extension==='.java'?'java-backend':/\.(?:js|jsx|ts|tsx)$/.test(extension)?'js-ts-frontend':extension==='.jsp'?'jsp-server-rendered':null;
 if(!group)continue;
 const absolute=path.join(repository,file);
 if(!fs.existsSync(absolute)){metrics.missingSourceFiles.push(file);continue;}
 const data=fs.readFileSync(absolute),text=data.toString('utf8'),lines=text.split(/\r\n|\n|\r/);
 if(lines[lines.length-1]==='')lines.pop();
 const value=metrics.sourceGroups[group]??=bucket();value.files++;value.bytes+=data.length;value.physicalLines+=lines.length;value.nonblankLines+=lines.filter(line=>line.trim()).length;metrics.measuredFiles++;
 const generated=/@(?:javax\.annotation\.|jakarta\.annotation\.)?Generated\b|auto[- ]generated|automatically generated|generated (?:by|from)|do not (?:edit|modify)/i.test(text.slice(0,12000));
 if(generated){value.generatedMarkerFiles++;value.generatedMarkerPhysicalLines+=lines.length;}
 if(/(?:^|\/)(?:test|tests|testIntegration|testUnit|__tests__)\//.test(file)){value.testPathFiles++;value.testPathPhysicalLines+=lines.length;}
 if(/\/src\/main\/resources\/META-INF\/resources\/|\/src\/main\/webapp\/|^portal-web\//.test(file)){value.mainWebResourceFiles++;value.mainWebResourcePhysicalLines+=lines.length;}
 if(group==='java-backend'){
  if(/import\s+(?:javax|jakarta)\.ws\.rs\./.test(text))metrics.frameworkEvidence.jaxRsFiles++;
  if(/@(RestController|GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping)\b/.test(text))metrics.frameworkEvidence.springMvcFiles++;
 }
}
metrics.pathInventorySha256=crypto.createHash('sha256').update(fs.readFileSync(path.join(directory,'liferay-paths.txt'))).digest('hex');
fs.writeFileSync(path.join(directory,'source-size.json'),JSON.stringify(metrics,null,2));
console.log(JSON.stringify({...metrics,missingSourceFiles:metrics.missingSourceFiles.length},null,2));
if(metrics.missingSourceFiles.length)process.exitCode=1;
