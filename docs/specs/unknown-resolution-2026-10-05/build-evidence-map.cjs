// Read-only baseline analysis; writes research mapping in this directory.
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../../..');
const dir=path.join(root,'rust/audit/thingsboard-pilot/generic-static-2026-10-05');
const baseline=JSON.parse(fs.readFileSync(path.join(dir,'unknowns.json'),'utf8'));
const envelope=JSON.parse(fs.readFileSync(path.join(dir,'frontend.json'),'utf8'));
function owner(reason){
  if(/Recursive/.test(reason))return ['03-recursive-wire-graphs.md'];
  if(/Response type could not/.test(reason))return ['04-consumer-flow-and-templates.md','10-observed-contract-evidence.md'];
  if(/payload|Payload/.test(reason))return ['08-request-and-serialization-contracts.md'];
  if(/moment_|MatDialogRef|TranslationObject|Unresolved TS type: Config/.test(reason))return ['02-pinned-dependency-context.md','08-request-and-serialization-contracts.md'];
  if(/=>|Map|File|Blob|Unresolved TS type: null|Unresolved TS type: object/.test(reason))return ['08-request-and-serialization-contracts.md'];
  if(/Angular/.test(reason))return ['05-http-options-and-interceptors.md'];
  if(/Intersection|keyof|Partial|Unresolved TS type: T|\$Values/.test(reason))return ['07-semantic-type-fidelity.md'];
  throw new Error('Unmapped reason: '+reason);
}
const issues=baseline.current.unknownReasons.map(row=>({reason:row.reason,occurrences:row.occurrences,distinctCalls:row.distinctCalls,specs:owner(row.reason),examples:row.examples}));
const groups=new Map();
for(const blocker of envelope.completeness.blockers){
  const key=blocker.code+' | '+blocker.message;
  const item=groups.get(key)||{code:blocker.code,message:blocker.message,occurrences:0,files:new Set()};
  item.occurrences++;if(blocker.file)item.files.add(blocker.file);groups.set(key,item);
}
const blockers=[...groups.values()].map(row=>{
  let specs;
  switch(row.code){
    case 'UNRESOLVED_TS_TYPE': specs=['02-pinned-dependency-context.md','03-recursive-wire-graphs.md','07-semantic-type-fidelity.md','08-request-and-serialization-contracts.md'];break;
    case 'UNSUPPORTED_CLIENT_WRAPPER':specs=['04-consumer-flow-and-templates.md','05-http-options-and-interceptors.md'];break;
    case 'DYNAMIC_URL':case 'UNRESOLVED_HTTP_WRAPPER':specs=['06-dynamic-routes-and-service-ownership.md','05-http-options-and-interceptors.md'];break;
    default:throw new Error('Unmapped blocker code: '+row.code);
  }
  return {...row,files:[...row.files],specs};
});
const traversalCounts=new Map();
for(const call of baseline.remainingUnknowns)for(const reason of new Set(call.evidence)){
  const item=traversalCounts.get(reason)||{reason,calls:new Set()};item.calls.add(call.id);traversalCounts.set(reason,item);
}
const consumerEvidence=[...traversalCounts.values()].map(row=>({reason:row.reason,distinctCalls:row.calls.size,specs:['01-evidence-and-customer-results.md','04-consumer-flow-and-templates.md']}));
for(const row of [...issues,...blockers,...consumerEvidence])for(const spec of row.specs)if(!fs.existsSync(path.join(__dirname,spec)))throw new Error('Missing spec: '+spec);
const result={date:'2026-10-05',revision:envelope.snapshot.candidateSnapshot,contracts:envelope.payload.clientContracts.length,typeBlockers:envelope.completeness.blockers.filter(b=>b.code==='UNRESOLVED_TS_TYPE').length,totalBlockerOccurrences:envelope.completeness.blockers.length,note:'Occurrence counts and distinct call counts overlap. Mapping assigns implementation ownership, not guaranteed resolution.',issues,blockers,consumerEvidence};
fs.writeFileSync(path.join(__dirname,'blocker-coverage.json'),JSON.stringify(result,null,2));
console.log(JSON.stringify({contracts:result.contracts,issues:issues.length,blockerMessageGroups:blockers.length,consumerEvidenceReasons:consumerEvidence.length,totalBlockerOccurrences:result.totalBlockerOccurrences,allMapped:true}));
