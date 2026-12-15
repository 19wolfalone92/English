'use strict';
// Exercise actual product JS callbacks with a small DOM/bridge harness. Not native inference.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const base=process.argv[2]||'app/src/main/assets',read=f=>fs.readFileSync(`${base}/${f}`,'utf8');
const pin='74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db';
class El{
 constructor(tag){this.tagName=tag;this.children=[];this.nodes={};this.dataset={};this._value='';this._index=-1;this.textContent='';this.disabled=false;this.events={};}
 set innerHTML(html){this.nodes={};for(const m of html.matchAll(/<([a-z]+)[^>]*\bid="([^"]+)"[^>]*>/g)){const x=new El(m[1]);x.id=m[2];this.nodes[x.id]=x;} }
 get options(){return this.children.filter(x=>x.tagName==='option');}
 set selectedIndex(x){this._index=x;this._value=this.options[x]?.value||'';}
 get selectedIndex(){return this._index;}
 set value(x){this._value=x;if(this.tagName==='select'){this._index=this.options.findIndex(o=>o.value===x);if(this._index===-1)this._value='';}}
 get value(){return this._value;}
 append(...items){for(const x of items){this.children.push(x);if(this.tagName==='select'&&x.tagName==='option'&&this._index===-1)this.selectedIndex=0;}}
 replaceChildren(...items){this.children=[];if(this.tagName==='select')this.selectedIndex=-1;this.append(...items);}
 querySelector(q){let k=q.replace(/^#/,'');if(this.nodes[k])return this.nodes[k];for(const x of this.children){if(x.id===k)return x;const y=x.querySelector(q);if(y)return y;}return null;}
 querySelectorAll(q){return [];}
 contains(x){return this.children.includes(x);}
 setAttribute(){}
 addEventListener(name,fn){this.events[name]=fn;}
 click(){if(!this.disabled){this.onclick?.();this.events.click?.();}}
}
function run(models,busy,native,prior){
 let draft=JSON.parse(JSON.stringify(prior)),calls=[];const document={body:new El('body'),createElement:t=>new El(t),getElementById:()=>trigger};const trigger=new El('button');const ctx={console,document,crypto:require('node:crypto').webcrypto,TextEncoder,window:null,addEventListener:(x,fn)=>fn()};ctx.window=ctx;
 ctx.WOLFIE_RECOVERY={readVoiceDraft:()=>draft,beginVoice:d=>{draft={...d};return true;}};ctx.WOLFIE_VOICE_HISTORY={read:()=>null};ctx.WOLFIE_HYBRID_UI={mount(){},event(){return false;}};ctx.WolfieLocal={inventory:()=>JSON.stringify({models,audio:[],native}),gecAvailable:()=>true,speechPackReady:()=>true,operationBusy:()=>busy,reviewGec:(...a)=>calls.push(a),cancel(){},stopLocalSpeech(){}};
 vm.createContext(ctx);for(const n of ['teacher_voice.js','local_tools.js'])vm.runInContext(read(n),ctx,{filename:n});trigger.click();const get=id=>document.body.querySelector('#'+id);return {get,draft:()=>draft,calls};
}
const prior={id:'v0123456789abcdef01234567',transcript:'He has a red coat.',topic:'Articles',digest:'a'.repeat(64),locale:'en-GB'};
const q={digest:pin,bytes:491400032},other={digest:'b'.repeat(64),bytes:20};
for(const [name,models,busy,native,expected] of [['one pinned',[q],false,true,pin],['multiple',[q,other],false,true,''],['other only',[other],false,true,''],['none',[],false,true,''],['busy',[q],true,true,pin],['engine unavailable',[q],false,false,pin]]){
 const t=run(models,busy,native,prior);assert.equal(t.get('local-model-select').value,expected,name);assert.deepEqual(t.draft(),prior);assert.equal(t.calls.length,0);assert.equal(t.get('voice-transcript').value,prior.transcript);t.get('voice-process').click();const ok=!!expected&&!busy&&native;assert.equal(t.calls.length,Number(ok),name);if(ok){assert.equal(t.draft().digest,pin);assert.equal(t.calls[0][0],prior.transcript);}else assert.deepEqual(t.draft(),prior);console.log('PASS',name);
}
// Independently authored correction cases. Actual existing rules, no fabricated model predictions.
const ctx={console,TextEncoder,window:null};ctx.window=ctx;vm.createContext(ctx);for(const n of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_hybrid.js','teacher_knowledge.js'])vm.runInContext(read(n),ctx,{filename:n});
const k=ctx.WOLFIE_KNOWLEDGE;
for(const [original,correct,ruleId] of [["He don't check the meter.","He doesn't check the meter.",'third-negative'],["Did they bought the tickets?","Did they buy the tickets?",'did-base'],["We need a umbrella.","We need an umbrella.",'article-sound']]){
 const rule=ctx.WOLFIE_TEACHER.analyze(original);assert.equal(rule.status,'supported-pattern',original);assert.equal(rule.correction,correct);assert.equal(rule.ruleId,ruleId);const src=k.corpus().find(x=>x.id==='rule:'+ruleId);assert.ok(src);assert.equal(k.spokenExample(src,original,correct,rule),correct);assert.equal(k.spokenExample(src,original,'Unrelated statement.',rule),src.examples[0]);const retry={prior:{transcript:original,proposal:correct,source:src.id,example:src.examples[0]},current:correct,topic:src.title};const s=k.prepare(src.title,{retry});assert.equal(s.status,'ready');assert.deepEqual(Array.from(s.sources,x=>x.id),[src.id]);console.log('PASS actual correction playback and retry',ruleId);
}
console.log('PASS 6 readiness + 3 source-grounded correction/retry cases (host only)');
