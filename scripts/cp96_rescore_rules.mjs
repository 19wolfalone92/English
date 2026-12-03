import fs from 'node:fs';import vm from 'node:vm';import path from 'node:path';import assert from 'node:assert/strict';
const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
function load(dir){const w={},c=vm.createContext({window:w,TextEncoder});for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(path.join(dir,f),'utf8'),c);return w;}
const old=load(process.argv[3]),now=load('app/src/main/assets');
const out=rows.map(r=>{const base={index:r.index};
 for(const [name,w] of [['cp90',old],['cp96',now]]){
 const rule=w.WOLFIE_TEACHER.analyze(r.detok);
 base[name+'_rules']=rule.status==='supported-pattern'?rule.correction:r.detok;
 if(r.output){const x=w.WOLFIE_HYBRID.reviewVoiceGec(r.detok,r.output);base[name+'_hybrid']=x.proposal??null;base[name+'_status']=x.status;}
 else{base[name+'_hybrid']=null;base[name+'_status']='inference-failed';}
 }return base;});
assert.equal(out.length,747);fs.writeFileSync(process.argv[4],JSON.stringify(out));
