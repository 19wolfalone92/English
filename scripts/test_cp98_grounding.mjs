import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js','teacher_grounding.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(new URL('../app/src/main/assets/'+f,import.meta.url),'utf8'),c);
const h=w.WOLFIE_HYBRID,g=w.WOLFIE_GROUNDING;
const inv=g.inventory();assert.equal(inv.rules.length,w.WOLFIE_TEACHER.rules.length);assert.equal(new Set(inv.rules.map(r=>r.id)).size,inv.rules.length);
for(const r of inv.rules){assert.ok(r.id&&r.condition&&r.exceptions&&r.source&&r.positive&&r.negative.length&&r.categories.length,r.id)}
assert.equal(inv.coverage.reported_speech.status,'no-verified-correction-pattern');assert.equal(inv.coverage.conversational_forms.status,'no-verified-correction-pattern');
const inputs=["She needs a instrument.","The technician has recorded the event yesterday.","He don't work here.","Did they finished the report?","You should to call the office.","We need some advices.","The engineer which called us is here.","She enjoys to read.","She gave the book to I.","The class starts in Thursday.","The report has been review.","This box is biger than that one."];
const cases=[];let n=0;for(const [i,s] of inputs.entries()){
 const session=h.prepareGrounded(s);if(session.protocol!=='grounded-format-v1'){console.log('CP98_FACT_UNSUPPORTED '+JSON.stringify({i,s,deterministic:session.deterministic}));continue}
 const fact=session.fact;cases.push({id:String(i),s,fact,session});
 for(const raw of ['{"format":"brief"}','{"format":"example"}','{"format":"example","explanation":"an is feminine"}','{"format":"invent"}','not JSON','{"format":null}']){
  const r=h.review(session,raw);assert.equal(r.grounded.correction,fact.correction);assert.equal(r.grounded.explanation,fact.explanation);assert.equal(r.grounded.source,fact.source);assert.equal(r.gradeAllowed,false);
  assert.equal(r.grounded.modelAccepted,raw==='{"format":"brief"}'||raw==='{"format":"example"}');
  if(r.grounded.example!==null)assert.equal(r.grounded.example,fact.example);n++;
 }
 const forged={...session,fact:{...fact,explanation:'False claim'}};assert.equal(h.review(forged,'{"format":"example"}').status,'unavailable');n++;
}
assert.ok(cases.length>=8,'at least eight existing bounded patterns');
const unknown=h.prepareGrounded('I only saw John.');assert.notEqual(unknown.protocol,'grounded-format-v1');
const un=h.review(unknown,JSON.stringify({kind:'style',correction:'I saw only John.',explanation:'Ложное утверждение',practice:'made up'}));
if(un.proposal){assert.equal(un.proposal.explanation,null);assert.equal(un.proposal.practice,null)}
console.log('CP98_GROUNDING_CONTRACT '+JSON.stringify({rule_records:inv.rules.length,course_records:inv.course.length,coverage:inv.coverage,examples:cases.length,contract_cases:n,scope:'source integrity and fail-closed presentation only, not independent language exam'}));
if(process.argv[2]==='prepare'){
 fs.writeFileSync('cp98-facts.json',JSON.stringify(cases));
 const rows=[];for(const {id,s,fact,session} of cases){
  rows.push([id+':A','free','Explain the correction in Russian in 1 or 2 sentences: '+s+' => '+fact.correction]);
  rows.push([id+':B','fact','Explain the correction in Russian using only the verified facts in DATA; do not add new facts. DATA='+JSON.stringify(fact)]);
  rows.push([id+':C','format',session.prompt]);
 }
 fs.writeFileSync('cp98-grounding.tsv',rows.map(r=>r.join('\t')).join('\n')+'\n');
}
if(process.argv[2]==='evaluate'){
 const facts=JSON.parse(fs.readFileSync('cp98-facts.json','utf8')),lines=fs.readFileSync('cp98-grounding-out.tsv','utf8').trimEnd().split('\n').slice(1);
 assert.equal(lines.length,facts.length*3);let cvalid=0;
 for(const line of lines){
  const [id,key,mode,pt,ms,score,hex]=line.split('\t');const [i,a]=id.split(':');const item=facts.find(x=>x.id===i);assert.ok(item);
  const raw=Buffer.from(hex,'hex').toString('utf8');let result=null;
  if(a==='C'){const r=h.review(item.session,raw);assert.ok(r.grounded);assert.equal(r.grounded.explanation,item.fact.explanation);assert.equal(r.grounded.correction,item.fact.correction);assert.equal(r.gradeAllowed,false);result=r.grounded;cvalid+=r.grounded.modelAccepted?1:0;}
  console.log('CP98_GROUNDING_REAL '+JSON.stringify({id,architecture:a,prompt_tokens:Number(pt),ms:Number(ms),raw,grounded:result,source:item.fact.source,scope:a==='C'?'source integrity only':'human review required'}));
 }
 console.log('CP98_GROUNDING_REAL_SUMMARY '+JSON.stringify({actual_generations:lines.length,per_architecture:facts.length,c_source_parity:facts.length,c_format_accepted:cvalid,independent_human_review:false}));
}
