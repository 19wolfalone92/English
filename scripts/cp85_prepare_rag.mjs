import fs from 'node:fs';import vm from 'node:vm';
const w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js'])vm.runInContext(fs.readFileSync('app/src/main/assets/'+f,'utf8'),c);
const k=w.WOLFIE_KNOWLEDGE, exam=JSON.parse(fs.readFileSync('research/teacher_exam.json')),hold=JSON.parse(fs.readFileSync('research/cp85_retrieval_holdout.json'));
const rows=exam.map(({id,level,task})=>({id,level,task,sources:k.retrieve(task,{level},2).map(({id,explanation,examples})=>({id,explanation,examples}))}));
const selectors=hold.map(({id,question})=>{const s=k.prepare(question);return {id,status:s.status,prompt:s.prompt??null,sources:s.sources.map(r=>r.id)}});
fs.writeFileSync(process.argv[2],JSON.stringify({exam:rows,selectors},null,2));
