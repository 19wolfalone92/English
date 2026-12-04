import fs from 'node:fs';import vm from 'node:vm';
const w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js','teacher_grounding.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(new URL('../app/src/main/assets/'+f,import.meta.url),'utf8'),c);
const h=w.WOLFIE_HYBRID,rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const out=rows.map(r=>{
 const v=r.error||!r.t5?{status:'inference-failure',proposal:r.source}:h.reviewVoiceGec(r.source,r.t5);
 const base=typeof v.proposal==='string'&&v.proposal.trim()?v.proposal:r.source;
 const variants=base===r.source?r.variants.filter(x=>h.semanticScreen(r.source,x).passes):[];
 return {id:r.id,base,variants,status:v.status};
});
fs.writeFileSync(process.argv[3],JSON.stringify(out));
