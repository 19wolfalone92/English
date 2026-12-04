import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js','teacher_grounding.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync((process.argv[4]?process.argv[4]+'/'+f:new URL('../app/src/main/assets/'+f,import.meta.url)),'utf8'),c);
const h=w.WOLFIE_HYBRID;const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const d=rows.map(({index,source,output,error})=>{
 const r=h.reviewDeterministic(source);
 const rule=['supported-pattern','composed-pattern'].includes(r.status)&&h.semanticScreen(source,r.correction).passes?r.correction:source;
 const v=error||!output?{status:'inference-failure',proposal:source}:h.reviewVoiceGec(source,output);
 return {index,unchanged:source,t5:error||!output?source:output,rules:rule,hybrid:typeof v.proposal==='string'&&v.proposal.trim()?v.proposal:source,status:v.status};
});
assert.equal(d.length,rows.length);fs.writeFileSync(process.argv[3],JSON.stringify(d));
