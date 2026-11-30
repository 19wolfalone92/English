// Authored diagnostic, not independent linguistic holdout. Frozen before executing either candidate.
import fs from 'node:fs';import vm from 'node:vm';
const cases=[
["He don't sell furniture; she don't repair watches.","He doesn't sell furniture; she doesn't repair watches."],
["She don't enjoy cycling; the weather is fine.","She doesn't enjoy cycling; the weather is fine."],
["The hall is empty; he don't have a reservation.","The hall is empty; he doesn't have a reservation."],
["He don't know the address; she don't own a map; they are waiting.","He doesn't know the address; she doesn't own a map; they are waiting."],
["I have went there yesterday; she don't remember the road.","I went there yesterday; she doesn't remember the road."],
["She don't trust the estimate; he don't accept the price.","She doesn't trust the estimate; he doesn't accept the price."],
["He don't drink coffee; she doesn't eat meat.","He doesn't drink coffee; she doesn't eat meat."],
["He don't use that entrance; the door is locked.","He doesn't use that entrance; the door is locked."],
["I didn't went to the market; she don't know why.","I didn't go to the market; she doesn't know why."],
["He don't answer messages; the phone is broken.","He doesn't answer messages; the phone is broken."],
["She has a pencil; he has a notebook.",null],
["The report is short; the appendix is long.",null],
["She doesn't play tennis; he doesn't play chess.",null],
["We could go tomorrow; the weather may change.",null],
["I prefer tea; she prefers water.",null],
["They are waiting outside; the bus is late.",null],
["The device was tested; the result was recorded.",null],
["He said \"wait\"; she don't listen.","He said \"wait\"; she doesn't listen."],
["He don't understand the instructions.","He doesn't understand the instructions."],
["The children is tired.","The children are tired."],
["I look forward to hear from you.","I look forward to hearing from you."],
["If I would know the answer, I would tell you.","If I knew the answer, I would tell you."],
["The teacher gave me some useful advices.","The teacher gave me some useful advice."],
["She has lived here since June.",null],
["We need to discuss the matter.",null],
["Only after the meeting did we understand the problem.",null]
];
const w={},c=vm.createContext({window:w,TextEncoder});for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(new URL('../app/src/main/assets/'+f,import.meta.url),'utf8'),c);
const norm=s=>s.trim().replace(/[’‘]/g,"'").replace(/\s+/g,' ').toLowerCase();
const models={baseline:w.WOLFIE_TEACHER.analyze,composition:w.WOLFIE_HYBRID.reviewDeterministic};
const rows=cases.map(([input,expected])=>({input,expected,...Object.fromEntries(Object.entries(models).map(([k,fn])=>{let r=fn(input);return [k,['supported-pattern','composed-pattern'].includes(r.status)?r.correction:null]}))}));
function metrics(k){let exact=0,correctEdits=0,wrongEdits=0,misses=0,falseEdits=0;for(const r of rows){let a=r[k],b=r.expected;if((a===null&&b===null)||(a!==null&&b!==null&&norm(a)===norm(b))){exact++;if(b!==null)correctEdits++;}else if(a!==null&&b===null)falseEdits++;else if(a===null)misses++;else wrongEdits++;}return {exact,total:rows.length,correctEdits,wrongEdits,misses,falseEdits};}
console.log(JSON.stringify({scope:'authored diagnostic; not independent; semicolon cases intentionally overrepresented; no JFLEG use',baseline:metrics('baseline'),composition:metrics('composition'),rows},null,2));
