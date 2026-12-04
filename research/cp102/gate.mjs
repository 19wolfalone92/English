import fs from 'node:fs';import vm from 'node:vm';
const w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js','teacher_grounding.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(process.argv[4]+'/'+f,'utf8'),c);
const h=w.WOLFIE_HYBRID;const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const d=rows.map(({index,source,output,error})=>{
 const v=error||!output?{status:'inference-failure',proposal:source}:h.reviewVoiceGec(source,output);
 const s=h.semanticScreen(source,output||source);
 return {index,hybrid:typeof v.proposal==='string'&&v.proposal.trim()?v.proposal:source,status:v.status,screen_pass:s.passes,screen_reasons:s.reasons};
});
fs.writeFileSync(process.argv[3],JSON.stringify(d));