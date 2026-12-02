import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const w={},c=vm.createContext({window:w,TextEncoder});for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(new URL('../app/src/main/assets/'+f,import.meta.url),'utf8'),c,{filename:f});
const review=w.WOLFIE_HYBRID.reviewVoiceGec;let n=0;
function test(name,source,model,status,proposal){const r=review(source,model);assert.equal(r.status,status,name);assert.equal(r.proposal,proposal,name);assert.equal(r.gradeAllowed,false);console.log('PASS '+name);n++;}
test('corroborated rule',"He don't work here.","He doesn't work here.",'corroborated',"He doesn't work here.");
test('contradictory time proposal',"He don't work here.","He didn't work here.",'rule-supported',"He doesn't work here.");
test('unchanged model cannot suppress known rule',"He don't work here.","He don't work here.",'rule-supported',"He doesn't work here.");
test('unknown style change not persisted','The blue bicycle is unusual.','The blue bicycle is odd.','unverified','The blue bicycle is unusual.');
test('number change not persisted','The box contains 23 screws.','The box contains 32 screws.','semantic-risk','The box contains 23 screws.');
test('negation change not persisted','The door is not open.','The door is open.','semantic-risk','The door is not open.');
test('unchanged is not a grade','The blue bicycle is unusual.','The blue bicycle is unusual.','unchanged','The blue bicycle is unusual.');
test('invalid output','The blue bicycle is unusual.','<|im_start|>','invalid',undefined);
test('empty output','The blue bicycle is unusual.','','invalid',undefined);
test('oversize output','The blue bicycle is unusual.','x'.repeat(1501),'invalid',undefined);
console.log('PASS '+n+' automatic voice GEC policy tests; actual models not executed in this host suite');
