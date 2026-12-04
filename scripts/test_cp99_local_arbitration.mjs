import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';import vm from 'node:vm';
const dir=process.argv[2]||'app/src/main/assets',old=process.argv[3]==='baseline',w={},c=vm.createContext({window:w,TextEncoder});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js','teacher_grounding.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(path.join(dir,f),'utf8'),c);
const h=w.WOLFIE_HYBRID;let n=0;
const positives=[
 ["Because the relay tripped, we should checked the settings.","Because the relay tripped, we should check the settings."],
 ["At 10 A, she can to check the relay.","At 10 A, she can check the relay."],
 ["The relay has a instrument and it is stable at 10 A.","The relay has an instrument and it is stable at 10 A."],
 ["At 10 A, the device failed because they was ready.","At 10 A, the device failed because they were ready."],
 ["We checked two relay at 10 A.","We checked two relays at 10 A."],
 ["Because the relay tripped, we should checked the settings at 10 A.","Because the relay tripped, we should check the settings at 20 A.","Because the relay tripped, we should check the settings at 10 A."],
 ["When she doesn't knows the answer, she can asked for help.","When she doesn't know the answer, she can ask for help."]
];
for(const [a,b,expected=b] of positives){const r=h.reviewVoiceGec(a,b);if(old)assert.notEqual(r.proposal,expected,a);else{assert.equal(r.proposal,expected,a);assert.equal(r.gradeAllowed,false);assert.equal(r.status,expected===b?'corroborated':'partial-rule-supported');assert.ok(r.rule?.acceptedEdits>0);}
 console.log('CP99_LOCAL_WITNESS',JSON.stringify({input:a,status:r.status,corrected:r.proposal===expected,accepted:r.rule?.acceptedEdits,proposed:r.rule?.proposedEdits}));n++;}
if(!old){
for(const [a,b] of [
 ["I suggest that she go to school.","I suggest that she goes to school."],
 ["We do tests.","We do test."],
 ["I wish I were taller.","I wish I was taller."],
 ["I saw 2 relay alarms.","I saw 2 relays alarms."],
 ["We like tea.","We love tea."],
 ["At 10 A, we shouldn't go.","At 10 A, we couldn't go."],
 ['She said "At 10 A, we should checked".','She said "At 10 A, we should check".'],
 ["At 10 A, they can test.","At 20 A, they can test."],
 ["At 10 A, I saw Bob.","At 10 A, I saw Alice."],
 ["At 10 A, we can not go.","At 10 A, we can go."]
]){const r=h.reviewVoiceGec(a,b);assert.equal(r.proposal,a,a);assert.equal(r.gradeAllowed,false);n++;}
}
console.log(old?'CP99_LOCAL_RED':'CP99_LOCAL_GREEN',n);
