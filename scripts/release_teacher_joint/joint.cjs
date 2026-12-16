const fs=require('fs'),vm=require('vm'),cp=require('child_process'),path=require('path'),assert=require('assert/strict');
const [oldRoot,newRoot,fixture,t5File,binary,model,outDir]=process.argv.slice(2);
fs.mkdirSync(outDir,{recursive:true});
function load(root){
 const w={},c=vm.createContext({window:w,TextEncoder,Date});
 const files=['teacher_rules.js','teacher_language.js','teacher.js','teacher_hybrid.js','grammar_a.js','grammar_b.js','grammar_c.js','grammar_d.js','grammar_quiz.js','foundations_data.js','foundation_practice.js','foundation_dialogue.js','foundation_production.js','foundation_transfer.js','foundations.js','learner_practice.js','teacher_knowledge.js',...fs.readdirSync(root).filter(n=>/^context_packs_.*\.js$/.test(n)).sort(),'context.js'];
 for(const f of files)vm.runInContext(fs.readFileSync(root+'/'+f,'utf8'),c,{filename:f});
 const s=fs.readFileSync(root+'/app.js','utf8'),a=s.indexOf('function teacherPractice('),b=s.indexOf('function commitFields',a),d=s.indexOf('function practiceDescriptor('),e=s.indexOf('function showLearnerReview',d);
 assert(a>=0&&b>a&&d>=0&&e>d);
 vm.runInContext('let store={};const foundationCards=window.WOLFIE_FOUNDATIONS.cards([]);const save=()=>true;'+s.slice(a,b)+s.slice(d,e),c);
 return {w,c};
}
const worlds={old:load(oldRoot),current:load(newRoot)},cases=JSON.parse(fs.readFileSync(fixture)).cases,t5=JSON.parse(fs.readFileSync(t5File)).results;
function prepare(c,world,prior=null){
 const {w}=world,original=prior?c.retry:c.input,topic=prior?prior.source.title:c.topic||'',t=t5[original];assert(t,original);
 const r=w.WOLFIE_TEACHER.analyze(original),rule=r.status==='supported-pattern'?r:null;
 let review=t.error?null:w.WOLFIE_HYBRID.reviewVoiceGec(original,t.output);
 let row={original,topic,t5:t,rule,review,proposal:review?.proposal||original,session:null,native:null,source:null,focus:null,exercise:null,terminal:'abstain'};
 if(t.error&&!topic||review?.status==='invalid')return row;
 const question=topic||original+(rule?'\n'+rule.title:'');
 const context=!topic&&rule?{topic:rule.title,level:rule.level,verifiedRule:rule.ruleId,verifiedSentence:original}:{};
 if(prior){
  context.retry={prior:{transcript:prior.original,proposal:prior.proposal,source:prior.source.id,example:prior.source.examples[0]},current:original,topic};
  context.conversation={previous:prior.original,previousSource:prior.source.id,current:original};
 }
 const session=w.WOLFIE_KNOWLEDGE.prepare(question,context);
 row.session=session;
 if(session.status!=='ready'||session.focus&&row.proposal!==session.focus.authority.correction)return row;
 row.terminal='ready';
 return row;
}
function infer(entries,tag){
 const active=entries.filter(x=>x.row.terminal==='ready');
 const tsv=active.map(({id,row})=>[id,row.session.focus?2:0,row.session.focus?.prompt||row.session.prompt].join('\t')).join('\n')+(active.length?'\n':'');
 const inputs=path.join(outDir,tag+'-inputs.tsv'),outputs=path.join(outDir,tag+'-outputs.tsv');
 fs.writeFileSync(inputs,tsv);
 if(!active.length){fs.writeFileSync(outputs,'');return;}
 const fd=fs.openSync(outputs,'w'),err=fs.openSync(path.join(outDir,tag+'-native.log'),'w');
 const ret=cp.spawnSync(binary,[model,inputs],{stdio:['ignore',fd,err],timeout:900000});
 fs.closeSync(fd);fs.closeSync(err);
 if(ret.status!==0)throw Error('native Qwen failed '+JSON.stringify({status:ret.status,signal:ret.signal,error:String(ret.error||'')}));
 const lookup=new Map(active.map(x=>[x.id,x]));
 const seen=new Set();
 for(const line of fs.readFileSync(outputs,'utf8').trimEnd().split('\n')){
  const [id,promptTokens,generated,eos,ms,hex]=line.split('\t');
  const x=lookup.get(id);assert(x&&!seen.has(id),id);seen.add(id);
  assert(/^(?:[a-f0-9]{2})*$/.test(hex));
  x.row.native={prompt_tokens:Number(promptTokens),generated:Number(generated),eos:eos==='1',ms:Number(ms),raw:Buffer.from(hex,'hex').toString('utf8')};
  const w=x.world.w,s=x.row.session;
  const focus=s.focus?w.WOLFIE_KNOWLEDGE.selectFocus(s,x.row.native.raw):null;
  const selected=s.focus?focus?.source:w.WOLFIE_KNOWLEDGE.select(s,x.row.native.raw);
  if(!selected||!selected.examples?.[0]||selected.examples[0].length>500||(!x.row.topic&&x.row.rule&&selected.id!=='rule:'+x.row.rule.ruleId)){x.row.terminal='abstain';continue;}
  x.row.source=selected;x.row.focus=focus||null;x.row.terminal='complete';
  // Actual production practice selection using a separate in-memory journal.
  // This is a host integration of real model results, not physical Android.
  const stored={turnId:'v'+String(x.index+1).padStart(24,'0'),source:selected.id,example:selected.examples[0],transcript:x.row.original,proposal:x.row.proposal,status:'ungraded'};
  x.world.c.testVoiceLast=stored;
  const p=vm.runInContext("store.voiceLast=testVoiceLast; window.WOLFIE_LEARNER_BRIDGE.practiceForVoice(testVoiceLast.turnId)",x.world.c);
  if(p){
   x.world.c.testPractice=p;
   const descriptor=vm.runInContext("practiceDescriptor(testPractice.item)",x.world.c);
   x.row.exercise={...p,expected:p.options[descriptor.correct]};
  }
 }
 assert.equal(seen.size,active.length);
}
const rows=cases.map(c=>({case:c,old:null,current:null,retries:{}}));
const first=[];let index=0;
for(const r of rows)for(const [v,world] of Object.entries(worlds)){r[v]=prepare(r.case,world);first.push({id:r.case.id+'-'+v,row:r[v],world,index:index++});}
infer(first,'first');
const second=[];
for(const r of rows)if(r.case.retry)for(const [v,world] of Object.entries(worlds)){
 const p=r[v];if(p.terminal!=='complete'||p.proposal!==r.case.expected){r.retries[v]={terminal:'not-started-prior-not-admitted'};continue;}
 r.retries[v]=prepare(r.case,world,p);
 second.push({id:r.case.id+'-'+v+'-retry',row:r.retries[v],world,index:index++});
}
infer(second,'retry');
for(const r of rows)for(const v of Object.keys(worlds)){
 const x=r[v];x.explanation=x.focus?.authority.rule||x.source?.explanation||null;
 x.correctionExact=r.case.action==='CORRECT'?x.proposal===r.case.expected:null;
 x.correctionAdmitted=x.correctionExact===true&&x.terminal==='complete';
 x.keepUnchanged=r.case.action==='KEEP'?x.proposal===r.case.input:null;
 x.relevantSource=r.case.acceptable?!!x.source&&r.case.acceptable.includes(x.source.id):null;
 x.targetedClarification=false; // Existing route has generic abstention, no targeted question.
 if(r.retries[v]){const p=r.retries[v];p.explanation=p.focus?.authority.rule||p.source?.explanation||null;p.exactRetry=p.terminal==='complete'&&p.proposal===r.case.retry;}
}
const summary={scope:'actual original T5 and Qwen host inference using product review/routing and authored exercise lookup; no human expert or Android qualification',cases:rows.length};
for(const v of Object.keys(worlds)){
 const r=rows.map(x=>x[v]);summary[v]={correctionCases:rows.filter(x=>x.case.action==='CORRECT').length,exact:r.filter(x=>x.correctionExact===true).length,admitted:r.filter(x=>x.correctionAdmitted).length,keepUnchanged:r.filter(x=>x.keepUnchanged===true).length,relevantSource:r.filter(x=>x.relevantSource===true).length,targetedClarification:r.filter(x=>x.targetedClarification).length,nativeCalls:r.filter(x=>x.native).length+rows.filter(x=>x.retries[v]?.native).length,exactRetries:rows.filter(x=>x.retries[v]?.exactRetry).length};
}
fs.writeFileSync(path.join(outDir,'rows.json'),JSON.stringify(rows,null,2)+'\n');
fs.writeFileSync(path.join(outDir,'summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary));
