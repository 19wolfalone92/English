
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const root=process.argv[2];const w={},c=vm.createContext({window:w,TextEncoder,Date});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_hybrid.js','grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','grammar_quiz.js','foundations_data.js','foundation_practice.js','foundation_dialogue.js','foundation_production.js','foundation_transfer.js','foundations.js','learner_practice.js','teacher_knowledge.js'])vm.runInContext(fs.readFileSync(root+'/'+f,'utf8'),c);
const s=fs.readFileSync(root+'/app.js','utf8'),a=s.indexOf('function teacherPractice('),b=s.indexOf('function commitFields',a),d=s.indexOf('function practiceDescriptor('),e=s.indexOf('function showLearnerReview',d);
vm.runInContext('let store={};const foundationCards=window.WOLFIE_FOUNDATIONS.cards([]);let writeOk=true;const save=()=>writeOk;'+s.slice(a,b)+s.slice(d,e),c);
const out=vm.runInContext(`(()=>{
 let t='v'+'1'.repeat(24);let src=window.WOLFIE_KNOWLEDGE.corpus().find(x=>x.id==='rule:lex-be');
 store.voiceLast={turnId:t,source:src.id,example:src.examples[0],transcript:'I has a dog.',proposal:'I have a dog.',status:'ungraded'};
 let p=window.WOLFIE_LEARNER_BRIDGE.practiceForVoice(t);
 if(p.item!=='foundation-v1-024:g'||!p.prompt.includes('Does Kim'))throw Error('wrong exercise');
 const q=practiceDescriptor(p.item);writeOk=false;
 if(window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,p.item,q.correct).saved||store.learnerPracticeV1)throw Error('failed save');
 writeOk=true;
 if(!window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,p.item,q.correct).saved)throw Error('missing save');
 if(window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,p.item,q.correct).saved)throw Error('duplicate');
 window.WOLFIE_LEARNER.validate(store.learnerPracticeV1);
 const first=store.learnerPracticeV1.events[0];
 if(first[2]!==p.item||!first[4]||!first[5])throw Error('authority');
 t='v'+'2'.repeat(24);store.voiceLast={turnId:t,source:src.id,example:src.examples[0],transcript:'I have a dog.',proposal:'I have a dog.',status:'ungraded'};
 if(window.WOLFIE_LEARNER_BRIDGE.practiceForVoice(t).item!==p.item)throw Error('retry drift');
 return {status:'PASS',exercise:p,events:store.learnerPracticeV1.events};
})()`,c);
console.log(JSON.stringify(out));
