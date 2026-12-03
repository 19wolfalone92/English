import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_hybrid.js']) vm.runInContext(fs.readFileSync(new URL('../app/src/main/assets/'+f,import.meta.url),'utf8'),c,{filename:f});
const h=w.WOLFIE_HYBRID;
// Authored development regressions: not an independent neural exam.
const cases=[
 ['negation scope moved','I did not call and she did answer.','I did call and she did not answer.',false],
 ['negation lexical replacement','I never work here.','I do not work here.',false],
 ['negation retained with agreement',"He don't work here.","He doesn't work here.",true],
 ['auxiliary contraction equivalent',"She doesn't work here.",'She does not work here.',true],
 ['role reversal','The dog chased the cat.','The cat chased the dog.',false],
 ['direction reversal','The train goes from Paris to Lyon.','The train goes from Lyon to Paris.',false],
 ['indirect question grammar','Do you know where is the station?','Do you know where the station is?',true],
 ['corrected verb agreement','The technician check the log.','The technician checks the log.',true],
 ['unchanged','The blue bicycle is unusual.','The blue bicycle is unusual.',true],
];
let failures=0;for(const [id,a,b,expected] of cases){const r=h.semanticScreen(a,b);const ok=r.passes===expected;console.log(`${ok?'PASS':'FAIL'} ${id} ${JSON.stringify(r)}`);if(!ok)failures++;}console.log(`${cases.length-failures}/${cases.length} PASS (host semantic policy, no model inference)`);assert.equal(failures,0);
