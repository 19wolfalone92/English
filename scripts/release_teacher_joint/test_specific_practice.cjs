const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const root=process.argv[2];const w={},c=vm.createContext({window:w,TextEncoder,Date});
for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_hybrid.js','grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','grammar_quiz.js','foundations_data.js','foundation_practice.js','foundation_dialogue.js','foundation_production.js','foundation_transfer.js','foundations.js','learner_practice.js','teacher_knowledge.js',...fs.readdirSync(root).filter(n=>/^context_packs_.*\.js$/.test(n)).sort(),'context.js'])vm.runInContext(fs.readFileSync(root+'/'+f,'utf8'),c);
const s=fs.readFileSync(root+'/app.js','utf8'),a=s.indexOf('function teacherPractice('),b=s.indexOf('function commitFields',a),d=s.indexOf('function practiceDescriptor('),e=s.indexOf('function showLearnerReview',d);
vm.runInContext('let store={};const foundationCards=window.WOLFIE_FOUNDATIONS.cards([]);let writeOk=true;const save=()=>writeOk;'+s.slice(a,b)+s.slice(d,e),c);
const out=vm.runInContext(`(()=>{
 let n=0,results=[];
 for(const [original,correct,rule,item] of [["He don't inspect the panel.","He doesn't inspect the panel.","lex-agreement","rule:third-negative"],["The decision depends of the weather.","The decision depends on the weather.","preposition-frame","mission-v2-237:g2"]]){
  const source=window.WOLFIE_KNOWLEDGE.corpus().find(x=>x.id==='rule:'+rule);
  for(const [input,proposal] of [[original,correct],[correct,correct]]){
   let t='v'+String(++n).padStart(24,'0');
   store.voiceLast={turnId:t,source:source.id,example:source.examples[0],transcript:input,proposal,status:'ungraded'};
   const p=window.WOLFIE_LEARNER_BRIDGE.practiceForVoice(t);
   if(p?.item!==item)throw Error('wrong exercise '+JSON.stringify(p));
   const q=practiceDescriptor(item);writeOk=false;
   const before=JSON.stringify(store.learnerPracticeV1);
   if(window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,p.item,q.correct).saved||JSON.stringify(store.learnerPracticeV1)!==before)throw Error('rollback');
   writeOk=true;if(window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,'rule:aux-base',0).saved)throw Error('forged item accepted');
   if(!window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,p.item,q.correct).saved)throw Error('save');
   if(window.WOLFIE_LEARNER_BRIDGE.recordVoicePractice(t,p.item,q.correct).saved)throw Error('duplicate');
   results.push({input,practice:p.item,prompt:p.prompt,expected:p.options[q.correct]});
  }
 }
 window.WOLFIE_LEARNER.validate(store.learnerPracticeV1);
 if(store.learnerPracticeV1.events.length!==4||!store.learnerPracticeV1.events.every(e=>e[5]))throw Error('grade authority');
 return {status:'PASS',results,events:store.learnerPracticeV1.events};
})()`,c);
console.log(JSON.stringify(out));
