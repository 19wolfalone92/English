import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {webcrypto} from 'node:crypto';
const dir=new URL('../app/src/main/assets/',import.meta.url);
const voice=process.argv[2]||new URL('teacher_voice.js',dir);
function harness(topic){
 const el=()=>({value:'',textContent:'',disabled:false,dataset:{},children:[],append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},addEventListener(){},querySelector(id){return nodes[id]},querySelectorAll(){return []},contains(){return false}});
 const nodes=Object.fromEntries(['voice-record','voice-end','voice-process','voice-cancel','voice-status','voice-answer','voice-history','voice-transcript','voice-topic','local-model-select','local-speech-lang','local-close','local-cancel'].map(x=>['#'+x,el()]));
 const root=el(),panel=el();let gec, llm, spoken, saved, busy=false;
 const w={WolfieLocal:{gecAvailable:()=>true,speechPackReady:()=>true,operationBusy:()=>busy,reviewGec(s,id){gec=id},generateTutor(d,p,id){llm={p,id}},piperSpeakFor(s,l,id){spoken={s,id}},cancel(){}},WOLFIE_RECOVERY:{readVoiceDraft:()=>null,beginVoice:()=>true},WOLFIE_VOICE_HISTORY:{read:()=>null,save(...args){saved=args;return true}}};
 const ctx=vm.createContext({window:w,TextEncoder,crypto:webcrypto,document:{createElement(tag){return tag==='section'?root:el()}}});
 for(const f of ['teacher_rules.js','teacher_language.js','teacher.js','teacher_guidance.js','teacher_knowledge.js','teacher_grounding.js','teacher_hybrid.js'])vm.runInContext(fs.readFileSync(new URL(f,dir),'utf8'),ctx);
 vm.runInContext(fs.readFileSync(voice,'utf8'),ctx);
 nodes['#local-model-select'].value='fixture-digest';nodes['#local-speech-lang'].value='en-US';
 w.WOLFIE_VOICE.mount(panel);
 const original='I saw a Łódź sign.';
 nodes['#voice-transcript'].value=original;nodes['#voice-topic'].value=topic;
 nodes['#voice-process'].onclick();
 assert.equal(root.dataset.voiceState,'gec');
 return {w,nodes,root,original,get gec(){return gec},get llm(){return llm},get spoken(){return spoken},get saved(){return saved},setBusy(v){busy=v},event(type,value){return w.WOLFIE_VOICE.event(type,value)}};
}
let cases=0;
for(const error of ['UnrepresentableInput','UnrepresentableOutput']){
 const h=harness('Why do we choose a and an by sound?');
 h.event('gec-fail:'+h.gec,error);assert.equal(h.root.dataset.voiceState,'gec-idle',error+' must not abort explicit-topic teaching');
 assert.equal(h.saved,undefined);assert.equal(h.llm,undefined);
 h.setBusy(true);h.event('idle');assert.equal(h.llm,undefined);
 h.setBusy(false);h.event('idle');assert.ok(h.llm);assert.equal(h.root.dataset.voiceState,'llm');
 const source=JSON.parse(h.llm.p.split('DATA=')[1]).source_options[0];
 h.event('knowledge-start:'+h.llm.id);h.event('knowledge-token:'+h.llm.id,JSON.stringify({id:source.id}));h.event('knowledge-done:'+h.llm.id);
 h.event('idle');assert.ok(h.spoken);
 h.event('voice-tts-playing:'+h.spoken.id);h.event('voice-tts-done:'+h.spoken.id);
 assert.equal(h.root.dataset.voiceState,'complete');assert.equal(h.saved[0],h.original);assert.equal(h.saved[1],h.original);assert.equal(h.saved[2],source.id);
 assert.ok(h.nodes['#voice-answer'].children.some(e=>e.textContent.includes('оценка не выставлена')));cases++;
}
{
 const h=harness('');h.event('gec-fail:'+h.gec,'UnrepresentableInput');h.event('idle');assert.equal(h.root.dataset.voiceState,'abstain');assert.equal(h.llm,undefined);assert.equal(h.saved,undefined);cases++;
}
{
 const h=harness('Why do we choose a and an by sound?');h.event('gec-fail:'+h.gec,'Timeout');h.event('idle');assert.equal(h.root.dataset.voiceState,'failed');assert.equal(h.llm,undefined);assert.equal(h.saved,undefined);cases++;
}
{
 const h=harness('Why do we choose a and an by sound?');h.event('gec-fail:g000000000000000000000000','UnrepresentableInput');assert.equal(h.root.dataset.voiceState,'gec');h.event('gec-fail:'+h.gec,'UnrepresentableInput');h.w.WOLFIE_VOICE.cancel();h.event('idle');assert.equal(h.root.dataset.voiceState,'cancelled');assert.equal(h.llm,undefined);assert.equal(h.saved,undefined);cases++;
}
{
 const h=harness('Why do we choose a and an by sound?');h.event('gec-fail:'+h.gec,'UnrepresentableInput');h.event('idle');h.event('knowledge-start:'+h.llm.id);h.event('knowledge-token:'+h.llm.id,'{"id":"invented"}');h.event('knowledge-done:'+h.llm.id);h.event('idle');assert.equal(h.root.dataset.voiceState,'abstain');assert.equal(h.spoken,undefined);assert.equal(h.saved,undefined);cases++;
}
assert.equal(cases,6);console.log('CP98_VOICE_VOCABULARY_PASS',cases,'host JS state-machine; bridge mocked; no Android inference or independent pedagogy');
