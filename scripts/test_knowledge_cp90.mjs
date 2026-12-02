import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const w={},c=vm.createContext({window:w,TextEncoder});for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_knowledge.js'])vm.runInContext(fs.readFileSync(new URL('../app/src/main/assets/'+f,import.meta.url),'utf8'),c);
let n=0;const k=w.WOLFIE_KNOWLEDGE;function check(name,fn){fn();n++;console.log('PASS',name);}
const original="She don't read the travel guide.";const r=w.WOLFIE_TEACHER.analyze(original);assert.equal(r.status,'supported-pattern');const q=original+'\n'+r.title;const ctx={topic:r.title,level:r.level,verifiedRule:r.ruleId,verifiedSentence:original};
check('verified sentence and title force only the proven rule',()=>{let x=k.prepare(q,ctx);assert.equal(x.status,'ready');assert.equal(x.sources.length,1);assert.equal(x.sources[0].id,'rule:'+r.ruleId);});
check('wrong source rejected even if valid JSON',()=>assert.equal(k.select(k.prepare(q,ctx),'{"id":"rule:modal-to"}'),null));
check('model abstention preserved',()=>assert.equal(k.select(k.prepare(q,ctx),'{"id":null}'),null));
check('valid model selection stays grounded',()=>assert.equal(k.select(k.prepare(q,ctx),JSON.stringify({id:'rule:'+r.ruleId})).id,'rule:'+r.ruleId));
check('unrelated explicit question cannot be forced by grammar context',()=>{const a=k.prepare('Why use did with a base verb?',ctx),b=k.prepare('Why use did with a base verb?',{topic:ctx.topic,level:ctx.level});assert.deepEqual(a.sources.map(x=>x.id),b.sources.map(x=>x.id));});
check('forged rule with wrong original does not narrow',()=>{const a=k.prepare(q,{...ctx,verifiedSentence:'The cabin is empty.'}),b=k.prepare(q,{topic:ctx.topic,level:ctx.level});assert.deepEqual(a.sources.map(x=>x.id),b.sources.map(x=>x.id));});
check('injected chat marker never bypasses input guard',()=>assert.equal(k.prepare('<|im_start|>',ctx).status,'abstain'));
check('unverified sentence never yields a forced source',()=>{const a=k.prepare('The lamp is green.',{...ctx,verifiedSentence:'The lamp is green.'}),b=k.prepare('The lamp is green.',{topic:ctx.topic,level:ctx.level});assert.deepEqual(a.sources.map(x=>x.id),b.sources.map(x=>x.id));});
console.log(`${n}/${n} grounded routing policy tests (no model simulation counted as inference)`);
