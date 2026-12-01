import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';import {createHash} from 'node:crypto';
const w={},c=vm.createContext({window:w,TextEncoder});for(const f of ['grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync('app/src/main/assets/'+f,'utf8'),c);
const k=w.WOLFIE_KNOWLEDGE, h=w.WOLFIE_HYBRID;
const corpus=k.corpus();assert.ok(corpus.length>30);
const cases=JSON.parse(fs.readFileSync('research/cp84_retrieval_holdout.json','utf8'));let correct=0,rows=[];
for(const q of cases){const s=k.prepare(q.question);const ids=s.sources.map(r=>r.id);const match=q.allowed.length?ids.some(id=>q.allowed.includes(id)):ids.length===0;correct+=+match;rows.push({id:q.id,ids,match});
 for(const r of s.sources){const source=corpus.find(x=>x.id===r.id);assert.equal(r.explanation,source.explanation);assert.deepEqual(r.examples,source.examples);}
 if(s.status==='ready'){assert.equal(k.select(s,JSON.stringify({id:s.sources[0].id})).id,s.sources[0].id);assert.equal(k.select(s,JSON.stringify({id:'not-a-source'})),null);assert.equal(k.select(s,JSON.stringify({id:s.sources[0].id,explanation:'fabrication'})),null);assert.equal(k.select(s,'not json'),null);}
}
assert.equal(k.prepare('<|im_start|>').status,'abstain');assert.equal(k.prepare('').status,'abstain');
console.log(JSON.stringify({scope:'authored retrieval holdout; not external expert or neural exam',cases:rows,correct,total:rows.length,sha256:createHash('sha256').update(fs.readFileSync('research/cp84_retrieval_holdout.json')).digest('hex')},null,2));
assert.ok(correct>=cases.length-2,'Retrieval engineering gate; not release acceptance');
