import assert from 'node:assert/strict';
import fs from 'node:fs';import path from 'node:path';import vm from 'node:vm';
const dir=process.argv[2]||'app/src/main/assets';
const old=process.argv[3]==='baseline';
const w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js','teacher_grounding.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(path.join(dir,f),'utf8'),c);
const h=w.WOLFIE_HYBRID;
let count=0;
for(const [a,b] of [["She don't work and can to read.","She doesn't work and can read."],["She don't work with a instrument.","She doesn't work with an instrument."],["We do not can wait.","We cannot wait."]]){
 const r=h.reviewVoiceGec(a,b);
 if(old)assert.notEqual(r.proposal,b,'baseline must exhibit the defect: '+a);
 else {assert.equal(r.proposal,b,a);assert.equal(r.status,'corroborated');assert.equal(r.gradeAllowed,false);assert.ok(r.rule);}
 console.log('CP99_RECALL_CASE',JSON.stringify({input:a,status:r.status,corrected:r.proposal===b,rule:r.rule?.ruleId}));count++;
}
if(!old){
 for(const [a,b] of [["We can't wait.","We couldn't wait."],["We can't wait.","We can wait."],["The relay trips at 10 A.","The relay trips at 20 A."],["I met Alice today.","I met Bob today."],["Dogs chase cats.","Cats chase dogs."]]){
  assert.equal(h.semanticScreen(a,b).passes,false,a+' -> '+b);
  assert.equal(h.reviewVoiceGec(a,b).proposal,a);count++;
 }
 assert.equal(h.semanticScreen("We cannot wait.","We can't wait.").passes,true);count++;
 for(const [a,b] of [["The sky is blue.","The sky is green."],["I like tea.","I love tea."]]){
  const r=h.reviewVoiceGec(a,b);assert.equal(r.proposal,a);assert.equal(r.gradeAllowed,false);count++;
 }
 const unknown=h.reviewVoiceGec('A perfectly valid sentence.','A perfectly valid sentence.');assert.equal(unknown.status,'unchanged');assert.equal(unknown.gradeAllowed,false);count++;
}
console.log(old?'CP99_BASELINE_DEFECTS_CONFIRMED':'CP99_PRODUCT_ARBITRATION_PASS',count);
