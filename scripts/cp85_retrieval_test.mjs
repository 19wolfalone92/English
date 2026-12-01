import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';import {createHash} from 'node:crypto';
const w={},c=vm.createContext({window:w,TextEncoder});for(const f of ['grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js'])vm.runInContext(fs.readFileSync('app/src/main/assets/'+f,'utf8'),c);
const file='research/cp85_retrieval_holdout.json',raw=fs.readFileSync(file),data=JSON.parse(raw),k=w.WOLFIE_KNOWLEDGE;
const rows=data.map(r=>{const ids=k.retrieve(r.question).map(x=>x.id);return {id:r.id,ids,top1:r.allowed.length? r.allowed.includes(ids[0]):ids.length===0,top3:r.allowed.length?ids.some(id=>r.allowed.includes(id)):ids.length===0};});
console.log(JSON.stringify({scope:'author-curated novel paraphrases and abstention cases; not independent expert',sha256:createHash('sha256').update(raw).digest('hex'),total:rows.length,top1:rows.filter(r=>r.top1).length,top3:rows.filter(r=>r.top3).length,rows},null,2));
assert.ok(rows.filter(r=>r.top3).length>=16,'new engineering threshold, not product acceptance');
const exam=JSON.parse(fs.readFileSync('research/teacher_exam.json'));for(const r of exam)if(['b1-01','b1-03','b1-04'].includes(r.id))console.log('regression source ids',r.id,k.retrieve(r.task,{level:r.level},3).map(x=>x.id));
