(()=>{'use strict';
const LIMIT=5000000;
const map=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const integer=x=>Number.isSafeInteger(x)&&x>=0;
const bytes=s=>new TextEncoder().encode(s);
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
function validate(raw){
 if(typeof raw!=='string'||bytes(raw).length>LIMIT)throw Error('Размер прогресса превышает 5 МБ.');
 const v=JSON.parse(raw);
 if(!map(v))throw Error('Некорректный формат прогресса.');
 let count=0;
 function safe(x,depth=0){if(depth>32||++count>300000)throw Error('Слишком сложная структура.');if(x!==null&&typeof x==='object'){for(const k of Object.keys(x)){if(['__proto__','constructor','prototype'].includes(k))throw Error('Недопустимый ключ.');safe(x[k],depth+1);}}}
 safe(v);
 if(own(v,'voiceLast')){const g=v.voiceLast;if(!map(g)||!['at,example,proposal,source,status,transcript','at,example,proposal,source,status,transcript,turnId'].includes(Object.keys(g).sort().join(','))||(own(g,'turnId')&&(typeof g.turnId!=='string'||!/^v[0-9a-f]{24}$/.test(g.turnId)))||typeof g.transcript!=='string'||!g.transcript.trim()||g.transcript.length>500||typeof g.proposal!=='string'||!g.proposal.trim()||g.proposal.length>1500||typeof g.source!=='string'||g.source.length>150||!g.source.match(/^(rule|course):.+$/)||typeof g.example!=='string'||!g.example.trim()||g.example.length>500||g.status!=='ungraded'||!integer(g.at))throw Error('Некорректный сохранённый голосовой разбор.');}
 if(own(v,'gecLast')){const g=v.gecLast;if(!map(g)||Object.keys(g).sort().join(',')!=='at,original,proposal,status'||typeof g.original!=='string'||!g.original.trim()||g.original.length>500||typeof g.proposal!=='string'||!g.proposal.trim()||g.proposal.length>1500||g.status!=='unverified'||!integer(g.at))throw Error('Некорректный сохранённый разбор GEC.');}
 if(own(v,'voiceDraftV1')){const d=v.voiceDraftV1;if(!map(d)||Object.keys(d).sort().join(',')!=='at,digest,id,locale,topic,transcript'||typeof d.id!=='string'||!/^v[0-9a-f]{24}$/.test(d.id)||typeof d.transcript!=='string'||!d.transcript.trim()||d.transcript.length>500||typeof d.topic!=='string'||d.topic.length>300||typeof d.digest!=='string'||! /^[0-9a-f]{64}$/.test(d.digest)||!['en-US','en-GB'].includes(d.locale)||!integer(d.at)||v.voiceLast?.turnId===d.id)throw Error('Некорректный черновик голосового разбора.');}
 if(own(v,'activeLessonV1')){const l=v.activeLessonV1;if(!map(l)||typeof l.id!=='string'||!['foundation','legacy-guide','legacy-study','legacy-stage','context'].includes(l.kind))throw Error('Некорректный курс восстановления.');const stage=l.kind==='legacy-stage';if(Object.keys(l).sort().join(',')!==(stage?'id,kind,stage':'id,kind')||(stage&&!['review','vocab','grammar','listening','reading','speaking','writing'].includes(l.stage))||(l.kind==='foundation'?!/^foundation-v1-(?:00[1-9]|0[1-5][0-9]|060)$/.test(l.id):l.kind==='context'?!/^mission-v2-(?:00[1-9]|0[1-9][0-9]|[12][0-9]{2}|300)$/.test(l.id):!/^course-(?:00[1-9]|0[1-9][0-9]|[12][0-9]{2}|300)$/.test(l.id)))throw Error('Некорректный курс восстановления.');}
 if(own(v,'quizResumeV1')){const q=v.quizResumeV1;if(!map(q)||Object.keys(q).sort().join(',')!=='correct,index,items,lessonId'||!(q.lessonId===null||typeof q.lessonId==='string'&&/^[a-zA-Z0-9_-]{1,120}$/.test(q.lessonId))||!Array.isArray(q.items)||q.items.length<1||q.items.length>100||q.items.some(x=>typeof x!=='string'||! /^[a-zA-Z0-9_-]{1,160}$/.test(x))||!integer(q.index)||q.index>q.items.length||!integer(q.correct)||q.correct>q.index)throw Error('Некорректное состояние незавершённого теста.');}
 if(own(v,'schemaVersion')&&![1,2].includes(v.schemaVersion))throw Error('Неподдерживаемая версия прогресса.');
 for(const k of ['items','finished','days','study','settings','selfReviews','contextLessons'])if(own(v,k)&&!map(v[k]))throw Error('Некорректный раздел '+k);
 for(const k of ['xp','correct','attempts'])if(own(v,k)&&!integer(v[k]))throw Error('Некорректный счётчик '+k);
 if((v.correct||0)>(v.attempts||0))throw Error('Некорректное число правильных ответов.');
 for(const [id,x] of Object.entries(v.items||{}))if(!map(x)||!integer(x.stage)||x.stage>5||!integer(x.due))throw Error('Некорректная карточка '+id);
 for(const [id,x] of Object.entries(v.finished||{}))if(!map(x)||typeof x.done!=='boolean'||!integer(x.best))throw Error('Некорректный результат '+id);
 for(const x of Object.values(v.days||{}))if(!integer(x))throw Error('Некорректная дневная статистика.');
 for(const [id,x] of Object.entries(v.study||{})){if(!map(x))throw Error('Некорректный урок '+id);for(const k of ['done','answers','time','assessment','completedAt','activeTimeMsV1'])if(own(x,k)&&!map(x[k]))throw Error('Некорректный раздел урока '+k);if(own(x,'activeTimeMsV1'))for(const [k,ms] of Object.entries(x.activeTimeMsV1)){if(!['review','vocab','grammar','listening','reading','speaking','writing','exam'].includes(k)||!integer(ms))throw Error('Некорректное активное время урока '+id);}}
 if(own(v,'contextLessons'))for(const [id,x] of Object.entries(v.contextLessons)){
  if(!/^mission-v2-\d{3}$/.test(id)||!map(x)||!integer(x.version)||!['overview','review','vocab','grammar','reading','audio','speaking','writing','final','result'].includes(x.tab))throw Error('Некорректная тематическая миссия.');
  if(own(x,'activeTimeMsV1')&&(!map(x.activeTimeMsV1)||Object.entries(x.activeTimeMsV1).some(([k,ms])=>!['review','vocab','grammar','reading','audio','speaking','writing','final'].includes(k)||!integer(ms))))throw Error('Некорректное активное время миссии.');
  for(const k of ['answers','drafts','checks'])if(!map(x[k]))throw Error('Некорректный раздел миссии.');
  for(const [k,a] of Object.entries(x.answers))if(!/^(v\d+|g\d+|r\d+|rev\d+|f\d+|audio)$/.test(k)||!(typeof a==='string'||integer(a)||Array.isArray(a)&&a.every(integer)))throw Error('Некорректный ответ миссии.');
  for(const a of Object.values(x.drafts))if(typeof a!=='string')throw Error('Некорректный черновик миссии.');
  if(own(x,'translationRevealedV1')&&(!map(x.translationRevealedV1)||Number(id.slice(-3))<61||Number(id.slice(-3))>300||Object.entries(x.translationRevealedV1).some(([k,v])=>!['translationV1_en_ru','translationV1_ru_en'].includes(k)||v!==true)))throw Error('Некорректная отметка перевода.');
  for(const a of Object.values(x.checks))if(!map(a)||typeof a.ok!=='boolean')throw Error('Некорректная проверка миссии.');
  if(own(x,'dialogueVoice')&&!['kokoro','espeak'].includes(x.dialogueVoice))throw Error('Некорректный источник озвучивания.');
  if(own(x,'mode')&&!['quick','short','standard','intensive','free'].includes(x.mode))throw Error('Некорректный режим миссии.');
  if(own(x,'finalSubmitted')&&typeof x.finalSubmitted!=='boolean')throw Error('Некорректный итог миссии.');
  if(own(x,'reviewItems')&&(!Array.isArray(x.reviewItems)||x.reviewItems.length>8||x.reviewItems.some(r=>!map(r)||typeof r.id!=='string'||typeof r.en!=='string'||typeof r.ru!=='string')))throw Error('Некорректное повторение миссии.');
  if(own(x,'writingIndex')&&(!integer(x.writingIndex)||x.writingIndex>2))throw Error('Некорректный вариант письма.');
 }
 if(own(v,'foundations')){if(!map(v.foundations)||Object.keys(v.foundations).length>60)throw Error('Некорректный начальный курс.');for(const [id,f] of Object.entries(v.foundations)){if(!/^foundation-v1-(00[1-9]|0[1-5][0-9]|060)$/.test(id)||!map(f)||f.version!==1||!['review','vocab','grammar','reading','listening','speaking','writing','final'].includes(f.stage)||!map(f.answers)||!map(f.drafts)||!map(f.practice)||typeof f.audioRequested!=='boolean'||!integer(f.activeMs)||!integer(f.reviewedAt))throw Error('Некорректный прогресс начального курса.');if(own(f,'stageActiveMs')&&(!map(f.stageActiveMs)||Object.entries(f.stageActiveMs).some(([k,n])=>!['review','vocab','grammar','reading','listening','speaking','writing','final'].includes(k)||!integer(n)||!Number.isSafeInteger(n))||Object.values(f.stageActiveMs).reduce((a,b)=>a+b,0)>f.activeMs))throw Error('Некорректная разбивка активного времени.');for(const [k,r] of Object.entries(f.answers)){if(!/^(v[0-7]|p[0-3]|g|r|r2|r3|d|xG|xL|xD|xC|xO|role[01]|tr[01]|t[0-2])$/.test(k)||!map(r)||typeof r.firstCorrect!=='boolean'||typeof r.lastCorrect!=='boolean'||!integer(r.at)||!integer(r.attempts)||r.attempts<1||r.attempts>1000000)throw Error('Некорректный ответ начального курса.');}if(f.answers.d&&!f.audioRequested)throw Error('Диктант без запроса TTS.');if(own(f,'extraAudio')&&(!map(f.extraAudio)||Object.entries(f.extraAudio).some(([k,v])=>!['xL','xD'].includes(k)||typeof v!=='boolean')))throw Error('Некорректное дополнительное аудирование.');if(own(f,'extraTranscriptSeen')&&typeof f.extraTranscriptSeen!=='boolean')throw Error('Некорректная отметка подсказки.');for(const k of ['xL','xD'])if(f.answers[k]&&!f.extraAudio?.[k])throw Error('Дополнительный ответ без запроса аудио.');if(f.answers.xL&&(typeof f.answers.xL.firstAssisted!=='boolean'||typeof f.answers.xL.lastAssisted!=='boolean'))throw Error('Нет признака подсказки.');for(const [k,r] of Object.entries(f.drafts))if(!['speaking','writing','transfer','extraSpeaking','extraWriting','roleplay','revision'].includes(k)||typeof r!=='string'||r.length>4000)throw Error('Некорректный черновик начального курса.');for(const [k,r] of Object.entries(f.practice))if(!['speaking','writing','transfer','extraSpeaking','extraWriting','roleplay','revision'].includes(k)||typeof r!=='boolean'||(r&&!f.drafts[k]?.trim()))throw Error('Некорректная самооценка начального курса.');}}
 if(own(v,'professional')){const p=v.professional;if(!map(p))throw Error('Некорректный раздел РЗА.');for(const [id,r] of Object.entries(p)){if(!/^RZA-(0[1-9]|[12][0-9]|30)$/.test(id)||!map(r)||Object.keys(r).some(k=>!['reviewed','draft','activeMs','check'].includes(k))||typeof r.reviewed!=='boolean'||typeof r.draft!=='string'||r.draft.length>4000||!integer(r.activeMs)||(own(r,'check')&&(!map(r.check)||!integer(r.check.attempts)||r.check.attempts<1||r.check.attempts>1000000||typeof r.check.firstCorrect!=='boolean'||typeof r.check.lastCorrect!=='boolean'||Object.keys(r.check).some(k=>!['attempts','firstCorrect','lastCorrect'].includes(k)))))throw Error('Некорректный прогресс РЗА.');}}
 if(own(v,'studio')){
  const s=v.studio;
  if(!map(s)||!map(s.saved)||!map(s.corrections)||!map(s.charts)||typeof s.draft!=='string'||s.draft.length>4000||!Array.isArray(s.versions)||s.versions.length>20)throw Error('Некорректная учебная студия.');
  if(own(s,'activeTimeMsV1')&&(!map(s.activeTimeMsV1)||Object.entries(s.activeTimeMsV1).some(([k,ms])=>!['library','words','grammar','writing','teacher','errors'].includes(k)||!integer(ms))))throw Error('Некорректное активное время студии.');
  for(const [id,value] of Object.entries(s.saved))if(typeof id!=='string'||id.length>128||value!==true)throw Error('Некорректная сохранённая карточка.');
  if(own(s,'teacher')){const t=s.teacher;if(!map(t)||typeof t.draft!=='string'||t.draft.length>500||!map(t.rules)||Object.keys(t.rules).length>64)throw Error('Некорректный профиль наставника.');for(const [id,r] of Object.entries(t.rules))if(!/^[a-z][a-z-]{1,39}$/.test(id)||!map(r)||!['pending','correct','incorrect'].includes(r.practice))throw Error('Некорректный результат наставника.');}
  for(const v of s.versions)if(!map(v)||!integer(v.at)||typeof v.text!=='string'||v.text.length>4000)throw Error('Некорректная версия текста.');
  for(const [id,v] of Object.entries(s.corrections))if(!/^mission-v2-\d{3}:(?:g\d+|v\d+|r\d+|f\d+|rev\d+|audio)$/.test(id)||!map(v)||typeof v.ok!=='boolean'||!integer(v.at))throw Error('Некорректное исправление.');
  for(const [id,v] of Object.entries(s.charts))if(!['present','past','future','passive','condition'].includes(id)||!map(v)||!integer(v.answer)||v.answer>2||typeof v.ok!=='boolean')throw Error('Некорректная грамматическая проверка.');
 }
 if(own(v,'diagnostic')){
  const d=v.diagnostic;if(!map(d)||!Array.isArray(d.history)||!(d.active===null||map(d.active)))throw Error('Некорректная диагностика.');
  const forms=[...(window.WOLFIE_DIAGNOSTIC_FORMS||[]),...(window.WOLFIE_DIAGNOSTIC_EXTENDED||[]),...(window.WOLFIE_DIAGNOSTIC_EXAMS||[])];
  const form=id=>forms.find(f=>f.id===id);
  // A digest detects corruption, not authenticity. Validate legacy AND current
  // diagnostic records before any user-controlled value reaches the result UI.
  function same(a,b){
   if(a===b)return true;
   if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>same(x,b[i]));
   if(!map(a)||!map(b))return false;
   const keys=Object.keys(a);return keys.length===Object.keys(b).length&&keys.every(k=>own(b,k)&&same(a[k],b[k]));
  }
  function verifyAttempt(r,f,complete){
   const byId=new Map(f.items.map(q=>[q.id,q]));
   if(typeof r.writing!=='string'||typeof r.speaking!=='string'||typeof r.seen!=='boolean'||(f.listeningScript&&(r.writing.length>4000||r.speaking.length>4000)))throw Error('Некорректная диагностика.');
   if(own(r,'audioRequested')&&(!map(r.audioRequested)||Object.entries(r.audioRequested).some(([k,v])=>byId.get(k)?.skill!=='Listening'||v!==true)))throw Error('Некорректный запрос аудио диагностики.');
   for(const [k,v] of Object.entries(r.answers)){
    const q=byId.get(k);
    if(!q||(v!==null&&(q.options?(!integer(v)||v>=q.options.length):typeof v!=='string'||(f.listeningScript&&v.length>500))))throw Error('Некорректный ответ диагностики.');
   }
   const advanced=complete?f.items.length:r.index;
   for(const q of f.items.slice(0,advanced))if(!own(r.answers,q.id)||(q.skill==='Listening'&&r.answers[q.id]!==null&&!r.audioRequested?.[q.id]))throw Error('Незавершённый или неподтверждённый ответ диагностики.');
   if(complete){
    const evaluator=window.WOLFIE_DIAGNOSTIC?.evaluate;
    if(typeof evaluator!=='function'||!same(r.report,evaluator(f,r.answers,r.audioRequested)))throw Error('Некорректная оценка диагностики.');
   }
  }
  if(d.active){const f=form(d.active.formId);if(!f||!integer(d.active.index)||d.active.index>f.items.length||!map(d.active.answers)||typeof d.active.writing!=='string'||typeof d.active.speaking!=='string')throw Error('Некорректный черновик диагностики.');verifyAttempt(d.active,f,false);}
  for(const h of d.history){if(!map(h)||!form(h.formId)||!map(h.answers)||!map(h.report)||!integer(h.at))throw Error('Некорректный результат диагностики.');verifyAttempt(h,form(h.formId),true);}
 }
 if(own(v,"learnerPracticeV1"))window.WOLFIE_LEARNER.validate(v.learnerPracticeV1);
 return {...{items:{},finished:{},xp:0,days:{},correct:0,attempts:0,speed:false,study:{},settings:{}},...v,schemaVersion:2};
}
async function hash(raw,android){
 if(android&&typeof android.progressHash==='function'){const h=android.progressHash(raw);if(!/^[a-f0-9]{64}$/.test(h))throw Error('Не удалось вычислить контрольную сумму.');return h;}
 if(!globalThis.crypto?.subtle)throw Error('Контрольная сумма недоступна на этом устройстве.');
 const d=await globalThis.crypto.subtle.digest('SHA-256',bytes(raw));return [...new Uint8Array(d)].map(n=>n.toString(16).padStart(2,'0')).join('');
}
async function makeBackup(store,android){const payload=JSON.stringify(store);validate(payload);return JSON.stringify({format:'wolfie-progress',schema:1,sha256:await hash(payload,android),payload});}
async function readBackup(raw,android){
 if(typeof raw!=='string'||bytes(raw).length>10000000)throw Error('Файл резервной копии слишком большой.');
 const e=JSON.parse(raw);if(!map(e)||e.format!=='wolfie-progress'||e.schema!==1||typeof e.payload!=='string'||!/^[a-f0-9]{64}$/.test(e.sha256||''))throw Error('Неподдерживаемый формат резервной копии.');
 const v=validate(e.payload);if(await hash(e.payload,android)!==e.sha256)throw Error('Контрольная сумма не совпадает.');return v;
}
window.WOLFIE_PROGRESS={validate,makeBackup,readBackup};
})();
