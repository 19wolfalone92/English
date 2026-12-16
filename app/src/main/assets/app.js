(()=>{'use strict';
const lessons=Array.isArray(window.WOLFIE_LESSONS)?window.WOLFIE_LESSONS:[];
const roadmap=window.WOLFIE_ROADMAP;
const course=roadmap?roadmap.build():[];
const view=document.getElementById('view');
const all=[...lessons.flatMap(u=>u.pairs.map(p=>({...p,lessonId:u.id,level:u.level,topic:u.title}))),...(window.WOLFIE_EXTRA_PHRASES||[]),...(window.WOLFIE_WORDS||[]),...(window.WOLFIE_EXTRA_WORDS||[]),...(roadmap?roadmap.grammarPairs():[]),...(window.WOLFIE_CONTEXT?.newCards||[])];
const foundationCards=window.WOLFIE_FOUNDATIONS.cards(all);
all.push(...foundationCards.added);
const byId=Object.fromEntries(all.map(p=>[p.id,p]));
const Android=typeof window.WolfieAndroid!=='undefined'?window.WolfieAndroid:null;
let store={schemaVersion:2,items:{},finished:{},xp:0,days:{},correct:0,attempts:0,speed:false,study:{},settings:{}};
let loadError=false,storageNotice='',lastSaved=null;
function storageMessage(message){storageNotice=message;const el=document.getElementById('storage-notice');if(el){el.textContent=message;el.hidden=!message;}}
try{
 const saved=Android?Android.loadProgress():localStorage.getItem('wolfie-progress');
 if(saved!==null&&saved!==undefined){try{store=window.WOLFIE_PROGRESS.validate(saved);lastSaved=saved;}catch(e){if(Android)throw e;const previous=localStorage.getItem('wolfie-progress-prev');if(!previous)throw e;store=window.WOLFIE_PROGRESS.validate(previous);storageNotice='Восстановлена предыдущая копия прогресса.';}}
 else if(Android)throw Error('Повреждён прогресс');
 if(Android&&typeof Android.progressStatus==='function'&&Android.progressStatus().startsWith('recovered'))storageNotice='Восстановлена предыдущая копия прогресса; последние изменения могли быть потеряны.';
}catch(e){loadError=true;storageNotice='Прогресс повреждён или недоступен. Автосохранение отключено. Открой настройки и импортируй резервную копию.';console.warn('Unable to load progress',e);}
function persist(raw,restore=false){
 if(loadError&&!restore)return false;
 try{
  if(raw===lastSaved&&!restore)return true;
  if(Android){
   if(restore&&typeof Android.restoreProgress==='function'){if(!Android.restoreProgress(raw))throw Error('restore failed');}
   else if(typeof Android.saveProgressVerified==='function'){if(!Android.saveProgressVerified(raw))throw Error('save failed');}
   else {if(restore)throw Error('verified restore unavailable');Android.saveProgress(raw);}
  }else{
   const prev=localStorage.getItem('wolfie-progress');let valid=false;
   if(prev){try{window.WOLFIE_PROGRESS.validate(prev);valid=true;}catch{}}
   if(valid&&prev!==raw)localStorage.setItem('wolfie-progress-prev',prev);
   localStorage.setItem('wolfie-progress',raw);
   if(localStorage.getItem('wolfie-progress')!==raw)throw Error('write readback mismatch');
  }
  lastSaved=raw;return true;
 }catch(e){storageMessage('Не удалось сохранить прогресс. Экспортируй резервную копию перед выходом.');console.warn('Unable to save progress',e);return false;}
}
const save=()=>persist(JSON.stringify(store));
// A completed, ungraded teacher turn can offer a separately authored objective
// question. Never derive the answer key or a grade from generated model text.
function teacherPractice(turnId){
 const v=store.voiceLast,L=window.WOLFIE_LEARNER;
 if(!v||v.turnId!==turnId||!L||!/^v[0-9a-f]{24}$/.test(turnId)||store[L.FIELD]?.events.some(e=>e[0]===turnId+':practice'))return null;
 const source=window.WOLFIE_KNOWLEDGE?.corpus().find(x=>x.id===v.source);
 if(!source||source.examples[0]!==v.example)return null;
 let items=source.id.startsWith('rule:')?[source.id]:(window.WOLFIE_GRAMMAR_QUIZ?.[source.title]||[]).map(q=>'quiz:'+q.id);
 if(source.id==='rule:lex-be'){
  const proof=window.WOLFIE_LANGUAGE?.reviewCandidateEdits(v.transcript,v.proposal);
  const exact=proof?.correction===v.proposal&&proof.components?.some(e=>e.ruleId==='lex-be'&&e.replacement.toLowerCase()==='have');
  const matched=v.transcript===v.proposal&&/^(?:I|you|we|they) have\b/i.test(v.transcript);
  if(exact||matched)items=['foundation-v1-024:g'];
 }
 // Route a broad rule to the existing exercise matching the proved construction.
 if(source.id.startsWith('rule:')){
  const subtype=window.WOLFIE_KNOWLEDGE.practiceSubtype(v.transcript,v.proposal,source.id.slice(5));
  if(subtype==='depend-on')items=['mission-v2-237:g2'];
  else if(subtype)items=['rule:'+subtype];
 }
 const day=L.dayNow(),state=store[L.FIELD]?.state.items||{};
 const candidates=items.map(item=>({item,q:practiceDescriptor(item),state:state['grammar:'+item]}))
   .filter(x=>x.q?.type==='choice')
   .sort((a,b)=>{const rank=x=>x.state?.needs_recheck&&x.state.due<=day?0:!x.state?1:x.state.due<=day?2:3;return rank(a)-rank(b)||(a.state?.due??day)-(b.state?.due??day)||(a.state?.stage??0)-(b.state?.stage??0)||a.item.localeCompare(b.item);});
 const chosen=candidates[0];return chosen?{item:chosen.item,prompt:chosen.q.prompt,options:chosen.q.options.slice()}:null;
}
window.WOLFIE_LEARNER_BRIDGE={
 practiceForVoice:teacherPractice,
 recordVoicePractice(turnId,item,choice){
  const p=teacherPractice(turnId);if(!p||p.item!==item||!Number.isInteger(choice)||choice<0||choice>=p.options.length)return {saved:false};
  const correct=practiceDescriptor(item).check(choice);let rollback=()=>{};
  try{rollback=window.WOLFIE_LEARNER.fromTeacher(store,turnId,item,correct,true);if(save()===false)throw Error('Save failed');return {saved:true,correct,expected:p.options[practiceDescriptor(item).correct]};}
  catch{rollback();return {saved:false};}
 },
 recordRule(turnId,choice){const p=teacherPractice(turnId);return p?.item.startsWith('rule:')?this.recordVoicePractice(turnId,p.item,choice):{saved:false};},
 context(){
  const l=store.activeLessonV1;
  const p=l?.kind==='context'?window.WOLFIE_CONTEXT.packs.find(x=>x.id===l.id):l?.kind==='foundation'?window.WOLFIE_FOUNDATIONS.lessons.find(x=>x.id===l.id):null;
  const plan=window.WOLFIE_LEARNER.summary(store);
  return {lesson:p?{id:p.id,level:p.level,goal:String(p.goal||p.ru||p.title||'').slice(0,200)}:null,priority:plan.priority};
 }
};
function commitFields(changes,remove=[]){
 if(loadError)return false;
 const next={...store,...changes};for(const k of remove)delete next[k];
 try{const raw=JSON.stringify(next);window.WOLFIE_PROGRESS.validate(raw);if(!persist(raw))return false;}catch{return false;}
 Object.assign(store,changes);for(const k of remove)delete store[k];return true;
}
function clearLesson(){const keys=['activeLessonV1','quizResumeV1'].filter(k=>Object.prototype.hasOwnProperty.call(store,k));return !keys.length||commitFields({},keys);}
window.WOLFIE_RECOVERY={
 setLesson(kind,id,stage){const l=stage?{kind,id,stage}:{kind,id};if(JSON.stringify(store.activeLessonV1)===JSON.stringify(l))return true;return commitFields({activeLessonV1:l});},
 clearLesson,
 readVoiceDraft(){return store.voiceDraftV1?{...store.voiceDraftV1}:null;},
 beginVoice(d){return commitFields({voiceDraftV1:{id:d.id,transcript:d.transcript,topic:d.topic,digest:d.digest,locale:d.locale,at:Date.now()}});}
};
window.WOLFIE_VOICE_HISTORY={
 read(){return store.voiceLast?JSON.parse(JSON.stringify(store.voiceLast)):null;},
 save(transcript,proposal,source,example,turnId){
  if(typeof turnId!=='string'||!/^v[0-9a-f]{24}$/.test(turnId))return false;
  if(store.voiceLast?.turnId===turnId)return !store.voiceDraftV1&&store.voiceLast.transcript===transcript&&store.voiceLast.proposal===proposal&&store.voiceLast.source===source&&store.voiceLast.example===example;
  const d=store.voiceDraftV1;if(!d||d.id!==turnId||d.transcript!==transcript)return false;
  return commitFields({voiceLast:{transcript,proposal,source,example,status:'ungraded',at:Date.now(),turnId}},['voiceDraftV1']);
 }
};
// Explicit learner save only. Unverified model output is not a score.
window.WOLFIE_GEC_HISTORY={
 read(){return store.gecLast?JSON.parse(JSON.stringify(store.gecLast)):null;},
 save(original,proposal){
  if(typeof original!=='string'||typeof proposal!=='string'||!original.trim()||!proposal.trim()||original.length>500||proposal.length>1500)return false;
  const before=store.gecLast;
  store.gecLast={original,proposal,status:'unverified',at:Date.now()};
  try{window.WOLFIE_PROGRESS.validate(JSON.stringify(store));if(save())return true;}catch{}
  if(before===undefined)delete store.gecLast;else store.gecLast=before;
  return false;
 }
};
const dateKey=(d=new Date())=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
const daysAgo=n=>{const d=new Date();d.setDate(d.getDate()-n);return dateKey(d)};
const streak=()=>{let n=0,offset=(store.days[dateKey()]||0)>0?0:1;while((store.days[daysAgo(offset)]||0)>0&&n<3650){n++;offset++;}return n;};
const today=()=>store.days[dateKey()]||0;
const courseNext=()=>course.find(u=>!store.finished[u.id]?.done)||null;
// Navigation is independent of evidence of completion: unavailable audio must not block study.
const courseEligible=u=>Number.isInteger(u.index)&&u.index>=0&&u.index<course.length;
const courseDone=()=>course.reduce((sum,u)=>sum+Number(!!store.finished[u.id]?.done),0);
const eligible=(u)=>lessons.findIndex(x=>x.id===u.id)===0||!!store.finished[lessons[lessons.findIndex(x=>x.id===u.id)-1]?.id]?.done;
const due=()=>Object.entries(store.items).filter(([id,s])=>byId[id]&&Number(s.due)<=Date.now()).map(([id])=>byId[id]);
const h=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const shuffle=a=>{const r=[...a];for(let i=r.length-1;i>0;i--){let j=Math.floor(Math.random()*(i+1));[r[i],r[j]]=[r[j],r[i]];}return r;};
const selectedVoice=()=>store.settings?.voiceLocale||'en-US';
const voiceAvailable=(locale=selectedVoice())=>{try{if(Android){return typeof Android.isSpeechAvailableFor==='function'?Android.isSpeechAvailableFor(locale):Android.isSpeechAvailable();}if(!window.speechSynthesis)return false;const voices=speechSynthesis.getVoices?speechSynthesis.getVoices():[];return voices.some(v=>v.localService===true&&String(v.lang||'').toLowerCase().startsWith(String(locale).toLowerCase()));}catch{return false;}};
function speak(s,locale=selectedVoice()){try{if(Android){if(typeof Android.speakLocalized==='function')Android.speakLocalized(s,locale);else Android.speak(s);return voiceAvailable(locale);}if(!window.speechSynthesis||!voiceAvailable(locale))return false;speechSynthesis.cancel();const a=new SpeechSynthesisUtterance(s);a.lang=locale;a.rate=.9;const voice=speechSynthesis.getVoices().find(v=>v.localService===true&&String(v.lang||'').toLowerCase().startsWith(String(locale).toLowerCase()));if(voice)a.voice=voice;speechSynthesis.speak(a);return true;}catch(e){console.warn('Speech failed',e);return false;}}
function applyPreferences(){store.settings=store.settings||{};const theme=store.settings.theme==='dark'?'dark':'light';document.documentElement.dataset.theme=theme;if(Android&&typeof Android.setDarkMode==='function')Android.setDarkMode(theme==='dark');const scale=[1,1.1,1.2].includes(Number(store.settings.fontScale))?Number(store.settings.fontScale):1;document.documentElement.style.setProperty('--font-scale',String(scale));const b=document.getElementById('theme-toggle');if(b){b.textContent=theme==='dark'?'☀':'◐';b.setAttribute('aria-label',theme==='dark'?'Включить светлую тему':'Включить тёмную тему');b.title=theme==='dark'?'Светлая тема':'Тёмная тема';}}
function header(){storageMessage(storageNotice);document.getElementById('xp').textContent=`⚡ ${store.xp||0} XP`;document.getElementById('streak').textContent=`🔥 ${streak()}`;}
let tab='home',sess=null,clock=null;
function clearClock(){if(clock){clearInterval(clock);clock=null;}}
function nav(show=true){document.querySelector('.bottom').hidden=!show;document.querySelectorAll('[data-tab]').forEach(b=>b.classList.toggle('selected',b.dataset.tab===tab));}
function showHome(){clearLesson();clearClock();sess=null;tab='home';nav();header();const pending=courseNext();const required=['review','vocab','grammar','reading','listening','speaking','writing'];const goals=pending?required.filter(k=>store.study?.[pending.id]?.done?.[k]).length:7;const activePack=pending&&window.WOLFIE_CONTEXT?.get(pending);const authored=window.WOLFIE_CONTEXT?.packs||[];let out=`<section class="foundation-home course-intro"><span class="eyebrow">НОВЫЙ ОСНОВНОЙ МАРШРУТ</span><h1>Английский с нуля до B2</h1><p>60 новых начальных занятий. Старые материалы и прогресс сохранены. Новый маршрут развивается.</p><button id="open-foundations" class="primary">Открыть карту A0–B2 →</button></section><section class="hero"><img class="hero-mascot" src="wolfie_icon.webp" alt="" loading="eager"><div class="row"><span class="eyebrow">Прежний маршрут · дополнительная практика</span><span class="pill">${goals}/7 блоков</span></div><h1>${activePack?h(activePack.ru):"Продолжаем учиться?"}</h1><p>${activePack?h(activePack.goal):"7 учебных блоков и итоговый тест: повторение, лексика, грамматика, аудирование, чтение, речь и письмо."}</p><div class="bar" aria-label="Цель дня"><div style="width:${Math.round(goals/7*100)}%"></div></div><p class="muted">${goals>=7?'Учебные блоки завершены — доступен тест.':'До завершения: '+(7-goals)+' учебных блоков'}</p><button class="primary" id="quick">${pending?'▶ День '+(pending.index+1)+' из 300':'🏆 Курс пройден'}</button></section>`;
out+=`<div class="home-overview"><div class="overview-item"><strong>🔥 ${streak()}</strong><small>Дней подряд</small></div><div class="overview-item"><strong>⚡ ${store.xp||0}</strong><small>Очков опыта</small></div><div class="overview-item"><strong id="home-course-progress">${courseDone()}/${course.length}</strong><small>Дней прежней программы пройдено</small></div></div><div class="section-head"><h2>Выбери тренировку</h2><span class="pill">A2 → B2</span></div><div class="shortcut-grid"><button type="button" class="shortcut" data-go="cards-words"><span class="shortcut-icon">📖</span><strong>Слова</strong><small>Пополняй словарь</small></button><button type="button" class="shortcut" data-go="cards-phrases"><span class="shortcut-icon">💬</span><strong>Фразы</strong><small>Повседневная речь</small></button><button type="button" class="shortcut" data-go="listen"><span class="shortcut-icon">🎧</span><strong>Аудирование</strong><small>Понимай на слух</small></button><button type="button" class="shortcut" data-go="practice"><span class="shortcut-icon">🃏</span><strong>Карточки</strong><small>Запоминай легко</small></button><button type="button" class="shortcut" data-go="review"><span class="shortcut-icon">↻</span><strong>Повторение</strong><small>Закрепляй знания</small></button><button type="button" class="shortcut" data-go="stats"><span class="shortcut-icon">📊</span><strong>Мой прогресс</strong><small>Твои достижения</small></button></div>`;
if(window.WOLFIE_LEARNER){const p=window.WOLFIE_LEARNER.summary(store);out+='<section class="diagnostic-entry"><div><h2>Учебная практика</h2><p>Проверенных попыток: '+p.attempts+' · к повторению: '+p.due+' · устойчивых повторений по модели: '+p.practiceMastered+'. Не оценка уровня CEFR.</p></div><button id="open-learner-review" class="secondary">Повторить упражнения</button></section>';}
out+='<section class="diagnostic-entry"><div><span class="eyebrow">STUDY STUDIO</span><h2>Учебная библиотека и личная практика</h2><p>Чтение, словарь, грамматические сравнения, редактор и журнал реальных ошибок.</p></div><div class="shortcut-grid"><button id="open-studio" class="primary">Открыть студию</button><button id="open-studio-profile" class="secondary">Мои компетенции</button><button id="open-teacher" class="secondary">Грамматический наставник</button><button id="open-writing" class="secondary">Проверить своё сообщение</button></div></section>';
out+='<section class="diagnostic-entry"><div><h2>Профессиональный английский · РЗА</h2><p>Рабочие диалоги, документация и отчёты.</p></div><button id="open-professional" class="secondary">Открыть РЗА</button></section>';
out+='<section class="diagnostic-entry"><div><span class="eyebrow">ПРОВЕРКА ЗНАНИЙ</span><h2>Где твой уровень?</h2><p>Новые задания A2–B2, отдельно от ежедневных тренировок.</p></div><button id="open-diagnostic" class="primary">Открыть диагностику</button></section>';
out+='<section class="course-intro"><div class="row"><span class="eyebrow">ТВОЙ МАРШРУТ</span><span class="course-count">'+courseDone()+' / 300</span></div><h2>Прежний курс на 10 месяцев</h2><p>300 запланированных дней · 10 этапов · A2 → B1 → B2. 60 минут — ориентир стандартного занятия, не подтверждение его глубины.</p><div class="coverage-panel"><strong>'+authored.length+' / 300 тематических миссий</strong><small>Расширенные: '+authored.filter(p=>p.profile==="extended-v1").length+' · учебная программа развивается</small></div><div class="bar"><div style="width:'+(courseDone()/3)+'%"></div></div><p class="muted">Все дни доступны для практики. Завершение дня требует всех учебных блоков и результата теста ≥70%; это не сертификат уровня.</p></section>';
for(const m of roadmap.months){
 const start=(m.number-1)*30,end=start+30,completed=course.slice(start,end).filter(u=>store.finished[u.id]?.done).length;
 const expanded=!!pending&&pending.index>=start&&pending.index<end;const monthPacks=authored.filter(p=>p.day>start&&p.day<=end);
 out+='<details class="course-month" '+(expanded?'open':'')+'><summary><span class="month-emblem">'+m.number+'</span><span class="month-description"><strong>Месяц '+m.number+'. '+h(m.title)+'</strong><small>'+m.level+' · ' +completed+'/30 дней пройдено</small><small class="month-coverage">'+monthPacks.length+'/30 тематических · '+monthPacks.filter(p=>p.profile==="extended-v1").length+' расширенных</small></span><span class="month-chevron">⌄</span></summary><div class="course-days">';
 for(const u of course.slice(start,end)){
  const finished=!!store.finished[u.id]?.done,unlocked=courseEligible(u),mission=window.WOLFIE_CONTEXT?.get(u);
  out+='<button type="button" class="course-day '+(finished?'completed':'')+'" data-course="'+u.index+'" '+(unlocked?'':'disabled')+' aria-label="Месяц '+m.number+', день '+u.day+': '+h(u.title)+'"><span class="day-badge">'+(finished?'✓':unlocked?'▶':u.day)+'</span><span class="day-text"><strong>День '+u.day+' · '+h(window.WOLFIE_CONTEXT?.get(u)?.ru||roadmap.names[u.courseKind])+'</strong><small>'+h(mission?.grammar.title||m.grammar[Math.min(3,Math.floor((u.day-1)/7))].title)+(mission?.profile==='extended-v1'?' · расширенный':mission?' · тематический':' · базовый маршрут')+(finished?' · пройдено':'')+'</small></span></button>';
 }
 out+='</div></details>';
}
out+='<details class="legacy-lessons"><summary><strong>Дополнительные тематические уроки (25)</strong><small>Ранее созданные тренировки доступны отдельно</small></summary>';
let last='';for(const u of lessons){if(u.level!==last){last=u.level;out+=`<div class="section-head"><h2>${last} · ${last==='A2'?'Основа':last==='B1'?'Уверенная речь':'Продвинутые темы'}</h2><span class="pill">${lessons.filter(x=>x.level===last&&store.finished[x.id]?.done).length}/${lessons.filter(x=>x.level===last).length}</span></div>`;}const done=store.finished[u.id]?.done;const unlock=eligible(u);out+=`<button class="lesson ${done?'pass':''}" type="button" data-unit="${u.id}" ${unlock?'':'disabled'}><span class="symbol">${!unlock?'🔒':done?'🏆':'📚'}</span><span class="detail"><strong>${h(u.title)}</strong><small>${u.pairs.length} фраз · ${done?'Пройдено · лучший результат '+store.finished[u.id].best+'/10':unlock?'Доступно':'Открой предыдущий урок'}</small></span><span class="marker">${done?'✓':unlock?'›':'·'}</span></button>`;}
out+='</details>';view.innerHTML=out;const learnerReview=document.getElementById('open-learner-review');if(learnerReview)learnerReview.onclick=showLearnerReview;document.getElementById('open-foundations').onclick=showFoundations;document.getElementById('open-professional').onclick=()=>{clearLesson();clearClock();sess=null;tab='practice';nav();window.WOLFIE_PROFESSIONAL.mount(view,{store,save,speak,onExit:showHome});};document.getElementById('open-studio').onclick=()=>showStudio('library');document.getElementById('open-studio-profile').onclick=()=>showStudio('profile');document.getElementById('open-teacher').onclick=()=>showStudio('teacher');document.getElementById('open-writing').onclick=()=>showStudio('writing');document.getElementById('open-diagnostic').addEventListener('click',showDiagnostic);view.querySelectorAll('[data-course]').forEach(b=>b.addEventListener('click',()=>showCourseUnit(Number(b.dataset.course))));view.querySelectorAll('[data-go]').forEach(b=>b.addEventListener('click',()=>{if(b.dataset.go==='review')showReview();else if(b.dataset.go==='stats')showStats();else showPractice(b.dataset.go);}));document.getElementById('quick').addEventListener('click',()=>pending?showCourseUnit(pending.index):showStats());view.querySelectorAll('[data-unit]').forEach(b=>b.addEventListener('click',()=>startUnit(b.dataset.unit)));}
function practiceDescriptor(item){
 const parts=item.split(':');if(parts.length!==2)return null;const [lesson,key]=parts;
 const choice=(prompt,options,correct,context='')=>({type:'choice',prompt,options,correct,context,check:v=>Number.isInteger(v)&&v===correct});
 if(lesson==='rule'){
  const p=window.WOLFIE_TEACHER.rules.find(x=>x.id===key)?.practice;
  return p?choice(p.prompt,p.options,p.correct):null;
 }
 if(lesson==='quiz'){
  const hits=Object.values(window.WOLFIE_GRAMMAR_QUIZ||{}).flat().filter(q=>q.id===key);
  return hits.length===1?choice(hits[0].prompt,hits[0].options,hits[0].correct):null;
 }
 if(lesson.startsWith('foundation-v1-')){
  const p=window.WOLFIE_FOUNDATIONS.lessons.find(x=>x.id===lesson);
  const ex=p&&window.WOLFIE_FOUNDATIONS.exercises(p,foundationCards.perLesson[p.id]).find(x=>x.id===key);
  if(!ex)return null;
  if(ex.type==='choice')return choice(ex.prompt,ex.options,ex.correct,ex.stage==='reading'?[p.reading,p.readingContinuation].filter(Boolean).join('\n'):'');
  if(ex.type==='order')return {type:'order',prompt:ex.prompt,tokens:ex.tokens,check:v=>window.WOLFIE_FOUNDATIONS.answer(ex,v)};
 }
 if(lesson.startsWith('mission-v2-')){
  const p=window.WOLFIE_CONTEXT.packs.find(x=>x.id===lesson);if(!p)return null;
  if(/^g\d+$/.test(key)){
   const ex=p.grammar.exercises[Number(key.slice(1))];
   if(ex?.[0]==='choice')return choice(ex[1],ex[2],ex[3]);
   if(ex?.[0]==='order')return {type:'order',prompt:ex[1],tokens:ex[2],check:v=>window.WOLFIE_CONTEXT.answerOk(ex,v)};
  }
  if(/^r\d+$/.test(key)){const q=p.reading.questions[Number(key.slice(1))];if(q)return choice(q[0],q[1],q[2],p.reading.paragraphs.join('\n'));}
  if(key==='audio'&&Array.isArray(p.listening)){
   const q=p.listening,neural=(window.WOLFIE_MAIN_NEURAL||[]).find(x=>x.id===p.id&&x.transcript===p.dialogue.map(r=>r[1]).join('\n'));
   const fallback=(window.WOLFIE_NEURAL_DIALOGUES||[]).find(x=>x.id===p.id);
   return {...choice(q[0],q[1],q[2]),audio:neural?'main_neural/'+neural.file:fallback?'neural_dialogue/'+fallback.file:'context_audio/'+p.id+'.mp3'};
  }
 }
 return null;
}
function showLearnerReview(){
 clearLesson();clearClock();sess=null;tab='practice';nav();header();view.replaceChildren();
 const el=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;return e;};
 const back=el('button','← Главная');back.onclick=showHome;view.append(back,el('h2','Повторение проверенных упражнений'));
 const L=window.WOLFIE_LEARNER,day=L.dayNow(),rows=Object.values(store[L.FIELD]?.state.items||{}).filter(x=>x.due<=day).sort((a,b)=>a.due-b.due||a.last-b.last);
 const items=rows.map(x=>({x,q:practiceDescriptor(x.item)})).filter(r=>r.q&&r.x.last<day);
 view.append(el('p','Отложенное повторение без подсказок. Доступно: '+items.length+'. Не является оценкой CEFR.'));
 
 const {minutes,priority}=L.summary(store,day);view.append(el('p','План на 60 минут (рекомендация): '+Object.entries(minutes).map(([k,v])=>k+' '+v).join(' · ')));
 for(const {x,q} of items.slice(0,12)){
  const section=el('section','');section.className='studio-card';if(q.context)section.append(el('p',q.context));section.append(el('h3',q.prompt));
  const status=el('p','');status.setAttribute('role','status');const controls=[];let selected=[],played=!q.audio;
  if(q.audio){const audio=document.createElement('audio');audio.src=q.audio;audio.controls=true;audio.preload='metadata';let continuous=false,last=0;
   audio.onplay=()=>{if(audio.currentTime<.5){continuous=true;last=0;played=false;}};
   audio.ontimeupdate=()=>{if(audio.currentTime-last>2.5)continuous=false;last=audio.currentTime;};
   audio.onseeking=()=>{continuous=false;played=false;};audio.onended=()=>{played=continuous&&Number.isFinite(audio.duration)&&last>=audio.duration-2.5;};
   audio.onerror=()=>{played=false;status.textContent='Не удалось воспроизвести запись.';};section.append(audio);}
  const submit=v=>{
   if(!played){status.textContent='Сначала прослушай запись полностью.';return;}
   if(q.type==='order'&&v.length!==q.tokens.length){status.textContent='Используй все слова.';return;}
   const correct=q.check(v);let rollback=()=>{};
   try{rollback=L.apply(store,['review:'+x.item+':'+(x.attempts+1),x.skill,x.item,day,correct,false,L.SCOPE]);if(save()===false)throw Error('Сохранение не подтверждено.');controls.forEach(b=>b.disabled=true);status.textContent=correct?'Верно. Повторение сохранено.':'Не совпало. Повтори материал в уроке.';}
   catch(e){rollback();status.textContent=e.message;}
  };
  if(q.type==='choice'){q.options.forEach((v,i)=>{const b=el('button',v);b.onclick=()=>submit(i);controls.push(b);section.append(b);});}
  else {const chosen=el('p','');section.append(chosen);const tokens=q.tokens.map((v,i)=>{const b=el('button',v);b.onclick=()=>{selected.push(i);b.disabled=true;chosen.textContent=selected.map(j=>q.tokens[j]).join(' ');};return b;});controls.push(...tokens);section.append(...tokens);const reset=el('button','Сбросить');reset.onclick=()=>{selected=[];tokens.forEach(b=>b.disabled=false);chosen.textContent='';};const check=el('button','Проверить');check.onclick=()=>submit(selected);controls.push(reset,check);section.append(reset,check);}
  section.append(status);view.append(section);
 }
}
function showFoundations(resumeId=null){clearClock();sess=null;tab='home';nav(false);header();window.WOLFIE_FOUNDATIONS.mount(view,{store,save,score,speak,voiceAvailable,onExit:showHome,oldUnits:course,packs:window.WOLFIE_CONTEXT.packs,openOld:showCourseUnit,cardIndex:foundationCards,resumeId:typeof resumeId==='string'?resumeId:null});}
function showStudio(mode='library'){clearLesson();clearClock();sess=null;tab='practice';nav();header();window.WOLFIE_STUDIO.mount(view,{store,save,all,speak,onExit:showHome,onDay:showCourseUnit},mode);}
function showDiagnostic(){clearLesson();clearClock();sess=null;tab='home';nav();window.WOLFIE_DIAGNOSTIC.mount(view,{store,save,speak,onExit:showHome,onPractice:()=>showPractice()});}
function showPractice(mode='menu'){clearLesson();clearClock();sess=null;tab='practice';nav();header();if(window.WOLFIE_PRACTICE)window.WOLFIE_PRACTICE.mount(view,{store,save,header,score,speak,voiceAvailable},typeof mode==='string'?mode:'menu');else view.textContent='Не удалось загрузить практику.';}
function showReview(){clearLesson();clearClock();sess=null;tab='review';nav();header();let q=due();view.innerHTML=`<section class="hero"><span class="eyebrow">Интервальные повторения</span><h1>Повторение укрепляет память 🧠</h1><p>После удачного ответа слово или фраза вернётся через 1, 3, 7, 14 или 30 дней. Ошибки появляются снова в повторении.</p><div class="mini-stats"><div class="stat"><b>${q.length}</b><small>Нужно повторить</small></div><div class="stat"><b>${Object.keys(store.items).length}</b><small>Карточек в истории и очереди</small></div></div><button class="primary" id="begin-review" ${q.length?'':'disabled'}>${q.length?'Начать повторение':'Пока всё повторено ✓'}</button></section><h2>Как это работает?</h2><p>Приложение показывает перевод, обратный перевод, письмо и аудирование. Чем увереннее вспоминаешь элемент, тем реже она повторяется.</p>`;document.getElementById('begin-review').addEventListener('click',startReview);}
function showStats(){
 clearLesson();clearClock();sess=null;tab='stats';nav();header();
 const completed=lessons.filter(x=>store.finished[x.id]?.done).length,mastered=Object.values(store.items).filter(x=>(x.stage||0)>=3).length;
 const logs=Object.values(store.study||{});
 const average=key=>{const values=logs.map(x=>x.assessment?.[key]?.percent).filter(x=>Number.isFinite(x));return values.length?Math.round(values.reduce((a,b)=>a+b,0)/values.length):null;};
 const metric=(key)=>{const n=average(key);return n===null?'—':n+'%';};
 const speaking=logs.map(x=>x.assessment?.speaking).filter(x=>x&&x.responses>0);
 const speakingText=speaking.length?Math.round(speaking.reduce((n,x)=>n+x.recognised,0)/speaking.length)+' / 5':'—';
 const writing=logs.map(x=>x.assessment?.writing).filter(x=>x&&Number.isFinite(x.structuralChecks));
 const writingText=writing.length?Math.round(writing.reduce((n,x)=>n+x.structuralChecks,0)/writing.length*25)+'%':'—';
 const skill=(title,value,note,percent)=>'<div class="skill-card"><strong>'+title+' · '+value+'</strong>'+(percent===null?'':'<div class="bar"><div style="width:'+percent+'%"></div></div>')+'<small>'+note+'</small></div>';
 store.settings=store.settings||{};
 const locale=selectedVoice(),scale=Number(store.settings.fontScale)||1;
 view.innerHTML='<h1>Прогресс и навыки</h1><p>Показываются результаты выполненных проверок, а не только число пройденных дней.</p><div class="mini-stats"><div class="stat"><b>'+courseDone()+'/300</b><small>Дней большого курса</small></div><div class="stat"><b>'+roadmap.months.filter(m=>course.slice((m.number-1)*30,m.number*30).every(u=>store.finished[u.id]?.done)).length+'/10</b><small>Месяцев завершено</small></div><div class="stat"><b>'+(store.xp||0)+'</b><small>Всего XP</small></div><div class="stat"><b>'+streak()+'</b><small>Дней подряд</small></div><div class="stat"><b>'+completed+'/'+lessons.length+'</b><small>Дополнительных уроков</small></div><div class="stat"><b>'+mastered+'</b><small>Карточек с 3+ успешными повторами</small></div><div class="stat"><b>'+(store.attempts?Math.round(store.correct/store.attempts*100):0)+'%</b><small>Точность карточных тестов</small></div><div class="stat"><b>'+today()+'</b><small>Ответов сегодня</small></div></div><h2>Карта языковых навыков</h2><div class="skill-grid">'+
 skill('Vocabulary',metric('vocabulary'),'Узнавание и SRS',average('vocabulary'))+
 skill('Grammar / Use of English',metric('grammar'),'Два проверяемых задания по теме',average('grammar'))+
 skill('Reading',metric('reading'),'Понимание текста и выводы',average('reading'))+
 skill('Listening',metric('listening'),'Диктант через синтезированную речь устройства',average('listening'))+
 skill('Speaking',speakingText,'Число ответов с системной транскрипцией; произношение не оценивается',null)+
 skill('Writing',writingText,'Структурные критерии; грамматика и орфография не подтверждаются',null)+
 '</div><p class="muted">Эти показатели являются учебной аналитикой, а не официальными баллами CEFR. Для B2 необходима независимая оценка естественного аудирования, устной речи и письменных работ.</p><h2>Настройки приложения</h2><label class="toggle"><span><strong>Режим скорости</strong><br><span class="muted">20 секунд на выбор, 45 секунд на письмо</span></span><input id="speed" type="checkbox" '+(store.speed?'checked':'')+'></label><label class="field-label" for="voice-locale">Английский голос</label><select class="input" id="voice-locale"><option value="en-US" '+(locale==='en-US'?'selected':'')+'>English (United States)</option><option value="en-GB" '+(locale==='en-GB'?'selected':'')+'>English (United Kingdom)</option></select><p id="voice-status" class="muted" role="status"></p><label class="field-label" for="font-scale">Размер текста</label><select class="input" id="font-scale"><option value="1" '+(scale===1?'selected':'')+'>Стандартный</option><option value="1.1" '+(scale===1.1?'selected':'')+'>Увеличенный</option><option value="1.2" '+(scale===1.2?'selected':'')+'>Крупный</option></select><p class="muted">Прогресс хранится локально на этом устройстве. Синтезированная речь и транскрипция не заменяют аутентичные аудиоматериалы и оценку произношения.</p><section class="question-card"><h2>Резервная копия</h2><p>Файл содержит личные учебные ответы и историю. Храни его в доверенном месте. Импорт заменяет текущий прогресс только после проверки контрольной суммы и подтверждения.</p><button id="backup-export" class="primary">Экспорт прогресса</button><button id="backup-import" class="secondary">Импорт прогресса</button><input id="backup-file" type="file" accept=".json,application/json" hidden><p id="backup-status" role="status"></p></section>';
 bindBackup();
 document.getElementById('speed').addEventListener('change',e=>{store.speed=e.target.checked;save();});
 const voiceSelect=document.getElementById('voice-locale'),voiceStatus=document.getElementById('voice-status');
 const updateVoice=()=>{voiceStatus.textContent=voiceAvailable(voiceSelect.value)?'Выбранный голос доступен.':'Голос не обнаружен. Установи языковые данные TTS в Android; аудирование останется непроверенным; другие уроки доступны.';};
 voiceSelect.addEventListener('change',e=>{store.settings.voiceLocale=e.target.value;save();updateVoice();});
 updateVoice();
 document.getElementById('font-scale').addEventListener('change',e=>{store.settings.fontScale=Number(e.target.value);applyPreferences();save();});
}
function bindBackup(){
 const status=msg=>{const el=document.getElementById('backup-status');if(el)el.textContent=msg;};
 window.WOLFIE_BACKUP_STATUS=m=>{const labels={'Export saved':'Резервная копия сохранена.','Cancelled':'Операция отменена.','Export failed':'Не удалось записать файл.','Import failed or file too large':'Файл не прочитан или слишком велик.','Document picker unavailable':'Системный выбор файла недоступен.','Backup too large':'Файл слишком большой.','Export interrupted; try again':'Экспорт прерван. Повтори попытку.'};status(labels[m]||'Операция не подтверждена.');};
 const importRaw=async raw=>{
  try{
   const next=await window.WOLFIE_PROGRESS.readBackup(raw,Android);
   if(!confirm('Контрольная сумма верна. Заменить текущий прогресс содержимым резервной копии?')){status('Импорт отменён.');return;}
   if(!persist(JSON.stringify(next),true))throw Error('Не удалось подтвердить запись. Текущий прогресс оставлен в памяти.');
   store=next;loadError=false;storageNotice='';applyPreferences();showStats();status('Прогресс восстановлен.'); 
  }catch(e){status('Импорт отклонён: '+e.message);}
 };
 window.WOLFIE_BACKUP_IMPORT=importRaw;
 document.getElementById('backup-export').onclick=async()=>{
  if(loadError){status('Исходные данные повреждены. Импортируй существующую копию, не экспортируй пустой прогресс.');return;}
  try{
   const raw=await window.WOLFIE_PROGRESS.makeBackup(store,Android);
   if(Android&&typeof Android.exportProgress==='function'){Android.exportProgress(raw);status('Выбери место сохранения файла.');}
   else{const url=URL.createObjectURL(new Blob([raw],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='wolfie-progress.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status('Файл подготовлен к скачиванию.');}
  }catch(e){status('Экспорт отклонён: '+e.message);}
 };
 const file=document.getElementById('backup-file');
 document.getElementById('backup-import').onclick=()=>{if(Android&&typeof Android.importProgress==='function')Android.importProgress();else file.click();};
 file.onchange=async()=>{const f=file.files?.[0];if(!f)return;if(f.size>10000000){status('Файл слишком большой.');return;}try{await importRaw(await f.text());}catch(e){status('Файл не прочитан.');}finally{file.value='';}};
}
function showCourseUnit(index,onReturn=showHome,resume=null){
 const u=course[index];if(!u||!courseEligible(u))return;
 if(!resume)window.WOLFIE_RECOVERY.setLesson('legacy-guide',u.id);
 clearClock();sess=null;tab='home';nav(false);header();
 let intro='<section class="course-guide"><button class="secondary" id="course-back" type="button">← К программе</button><span class="eyebrow">МЕСЯЦ '+u.month+' · ДЕНЬ '+u.day+' / 30 · '+u.level+'</span><h1>'+h(window.WOLFIE_CONTEXT?.get(u)?.ru||u.title)+'</h1><p>'+h(window.WOLFIE_CONTEXT?.get(u)?.goal||u.challenge)+'</p>';
 if(u.grammar){const g=u.grammar;intro+='<div class="grammar-box"><strong>'+h(g.title)+'</strong><p>'+h(g.rule)+'</p><p class="grammar-example"><b>'+h(g.example.en)+'</b><br>'+h(g.example.ru)+'</p></div>';}
 intro+='<div class="course-rules"><strong>Сегодня: учебный маршрут</strong><p>7 учебных блоков и итоговый тест — ориентир 60 минут. Для отметки завершения нужны все блоки и минимум 7 правильных ответов из 10. Другие дни доступны независимо.</p></div><button type="button" class="primary" id="begin-course">Начать тренировку →</button></section>';
 view.innerHTML=intro;
 document.getElementById('course-back').addEventListener('click',()=>{clearLesson();(typeof onReturn==='function'?onReturn:showHome)();});
 const enterStudy=()=>window.WOLFIE_STUDY.mount(view,{unit:u,store,save,onExit:()=>{clearLesson();(typeof onReturn==='function'?onReturn:showHome)();},onExam:()=>startSession(u.pairs,u),speak,voiceAvailable,voiceLocale:selectedVoice(),getReviewItems:()=>shuffle(due()).slice(0,8),onReview:score,resumeStage:resume?.kind==='legacy-stage'?resume.stage:null,resumeContext:resume?.kind==='context'});
 document.getElementById('begin-course').addEventListener('click',enterStudy);
 if(resume&&resume.kind!=='legacy-guide')enterStudy();
}
function startUnit(id){const lesson=lessons.find(x=>x.id===id);if(!lesson||!eligible(lesson))return;startSession(shuffle(lesson.pairs),lesson);}
function startReview(){const q=shuffle(due()).slice(0,10);if(!q.length){showReview();return;}startSession(q,null);}
function startSession(items,lesson){
 const cursor={lessonId:lesson?.id||null,items:items.map(x=>x.id),index:0,correct:0};
 if(!commitFields({quizResumeV1:cursor}))return;
 openSession(items,lesson,cursor);
}
function openSession(items,lesson,cursor){clearClock();sess={items,index:cursor.index,correct:cursor.correct,lesson,wrong:false,picked:null,matched:new Set(),timer:0,feedback:false};nav(false);renderQuestion();}
function resumeStartup(){
 const q=store.quizResumeV1;
 if(q){const lesson=q.lessonId?(course.find(x=>x.id===q.lessonId)||lessons.find(x=>x.id===q.lessonId)):null;const items=q.items.map(id=>lesson?lesson.pairs.find(x=>x.id===id):byId[id]);if((!q.lessonId||lesson)&&items.every(Boolean)){openSession(items,lesson,q);return;}}
 const l=store.activeLessonV1;
 if(l?.kind==='foundation'&&window.WOLFIE_FOUNDATIONS.lessons.some(p=>p.id===l.id)){showFoundations(l.id);return;}
 if(l){const u=l.kind==='context'?course.find(x=>window.WOLFIE_CONTEXT?.get(x)?.id===l.id):course.find(x=>x.id===l.id);if(u){showCourseUnit(u.index,showHome,l);return;}}
 showHome();
}
function optionsFor(item,field){const pool=sess.lesson?sess.lesson.pairs:all;const nearby=pool.filter(p=>p.id!==item.id&&p[field]!==item[field]&&p.level===item.level&&p.topic===item.topic);const sameLevel=pool.filter(p=>p.id!==item.id&&p[field]!==item[field]&&p.level===item.level);const others=shuffle([...nearby,...shuffle(sameLevel),...shuffle(pool)]).filter((p,i,a)=>p.id!==item.id&&p[field]!==item[field]&&a.findIndex(x=>x[field]===p[field])===i).slice(0,3);return shuffle([item,...others]).map(p=>({id:p.id,label:p[field]}));}
function current(){return sess?.items[sess.index];}
function renderQuestion(){clearClock();if(!sess)return;if(sess.index>=sess.items.length){finish();return;}sess.wrong=false;sess.picked=null;sess.matched=new Set();sess.feedback=false;const item=current();const patterns={grammar:['choice-en','type','choice-ru','match','listen'],words:['choice-en','choice-ru','match','type','choice-ru'],phrases:['choice-en','choice-ru','listen','match','type'],listening:['listen','listen','choice-ru','listen','choice-en'],writing:['type','choice-en','type','choice-ru','type'],mixed:['match','choice-en','listen','type','choice-ru'],review:['choice-ru','match','type','listen','choice-en'],final:['type','listen','choice-en','match','choice-ru']};const kind=(patterns[sess.lesson?.courseKind]||['match','choice-en','choice-ru','type','listen'])[sess.index%5];sess.kind=(kind==='listen'&&!voiceAvailable())?'choice-ru':kind;const n=sess.items.length;view.innerHTML=`<div class="top-actions"><button class="secondary" id="exit">✕ Завершить</button><span class="question-progress">${sess.index+1} / ${n}</span><span class="timer" id="timer"></span></div><div class="bar"><div style="width:${Math.round(sess.index/n*100)}%"></div></div><section class="question-card" id="task"></section><div id="notice" aria-live="polite"></div>`;document.getElementById('exit').addEventListener('click',()=>{if(confirm('Завершить тренировку? Текущий прогресс сохранён.'))showHome();});const task=document.getElementById('task');const kindName={'match':'Соедини пары','choice-en':'Выбери английский перевод','choice-ru':'Выбери русский перевод','type':'Напиши перевод по-английски','listen':'Послушай и выбери перевод'}[sess.kind];let inner=`<div class="question-label">${kindName}</div>`;
if(sess.kind==='match'){const matches=shuffle([item,...shuffle((sess.lesson?sess.lesson.pairs:all).filter(x=>x.id!==item.id&&x.level===item.level&&x.ru!==item.ru&&x.en!==item.en)).slice(0,2)]);const ru=shuffle(matches),en=shuffle(matches);inner+=`<p class="muted">Нажми на фразу слева, затем на её перевод справа.</p><div class="match-grid"><div class="match-col">${ru.map(p=>`<button class="match-token" data-side="ru" data-id="${p.id}">${h(p.ru)}</button>`).join('')}</div><div class="match-col">${en.map(p=>`<button class="match-token" data-side="en" data-id="${p.id}">${h(p.en)}</button>`).join('')}</div></div>`;}
else if(sess.kind==='type'){inner+=`<div class="prompt">${h(item.ru)}</div><form id="typing"><label class="muted" for="answer-input">Точный английский вариант из урока</label><input autocomplete="off" spellcheck="false" class="input" id="answer-input" placeholder="Напиши на английском" required><button class="primary" style="margin-top:12px" type="submit">Проверить</button></form>`;}
else if(sess.kind==='listen'){inner+=`<p class="muted">Слушай английское предложение и выбирай русский смысл.</p><button class="speak" type="button" id="play-voice" aria-label="Произнести фразу">🔊</button><div class="answers">${optionsFor(item,'ru').map(o=>`<button class="answer" data-id="${o.id}" type="button">${h(o.label)}</button>`).join('')}</div>`;}
else{const fld=sess.kind==='choice-en'?'en':'ru';const hint=fld==='en'?item.ru:item.en;inner+=`<div class="prompt">${h(hint)}</div><div class="answers">${optionsFor(item,fld).map(o=>`<button class="answer" data-id="${o.id}" type="button">${h(o.label)}</button>`).join('')}</div>`;}
task.innerHTML=inner;
if(sess.kind==='match'){task.querySelectorAll('.match-token').forEach(b=>b.addEventListener('click',onMatch));}
else if(sess.kind==='type'){document.getElementById('typing').addEventListener('submit',e=>{e.preventDefault();const answer=document.getElementById('answer-input').value;if(answer.trim())respond(norm(answer)===norm(item.en),item.en,true);});}
else{task.querySelectorAll('.answer').forEach(b=>b.addEventListener('click',()=>respond(b.dataset.id===item.id,item.en)));if(sess.kind==='listen'){document.getElementById('play-voice').addEventListener('click',()=>speak(item.en));setTimeout(()=>{if(sess&&!sess.feedback&&current()?.id===item.id)speak(item.en);},220);}}
if(store.speed){sess.timer=sess.kind==='type'?45:20;const el=document.getElementById('timer');el.textContent=`⏱ ${sess.timer}`;clock=setInterval(()=>{if(!sess||sess.feedback){clearClock();return;}sess.timer--;el.textContent=`⏱ ${Math.max(0,sess.timer)}`;if(sess.timer<=0){clearClock();respond(false,item.en);}},1000);}}
function norm(s){return String(s).toLowerCase().replace(/[‘’]/g,"'").replace(/\bi'm\b/g,'i am').replace(/\bwe're\b/g,'we are').replace(/\byou're\b/g,'you are').replace(/\bthey're\b/g,'they are').replace(/\bhe's\b/g,'he is').replace(/\bshe's\b/g,'she is').replace(/\bit's\b/g,'it is').replace(/\bcan't\b/g,'cannot').replace(/\bwon't\b/g,'will not').replace(/\bdon't\b/g,'do not').replace(/\bdoesn't\b/g,'does not').replace(/\bdidn't\b/g,'did not').replace(/[^a-z0-9 ]+/g,' ').replace(/\s+/g,' ').trim();}
function onMatch(e){if(!sess||sess.feedback)return;const b=e.currentTarget,id=b.dataset.id,side=b.dataset.side;if(sess.matched.has(id)||sess.picked?.element===b)return;if(!sess.picked){sess.picked={id,side,element:b};b.classList.add('picked');return;}if(sess.picked.side===side){sess.picked.element.classList.remove('picked');sess.picked={id,side,element:b};b.classList.add('picked');return;}const previous=sess.picked;sess.picked=null;previous.element.classList.remove('picked');if(id===previous.id){sess.matched.add(id);taskDisable(id);if(sess.matched.size>=3){respond(!sess.wrong,current().en);}}else{sess.wrong=true;b.classList.add('bad');previous.element.classList.add('bad');setTimeout(()=>{b.classList.remove('bad');previous.element.classList.remove('bad');},450);document.getElementById('notice').textContent='Попробуй другую пару — ошибки попадут в повторение.';}}
function taskDisable(id){document.querySelectorAll(`.match-token[data-id="${id}"]`).forEach(b=>{b.classList.add('good');b.disabled=true;});}
function respond(ok,answer,isTyped=false){if(!sess||sess.feedback)return;clearClock();sess.feedback=true;document.querySelectorAll('#task button,#task input').forEach(b=>b.disabled=true);const note=document.getElementById('notice');const item=current();note.innerHTML=`<div class="feedback ${ok?'':'bad'}"><strong>${ok?'Верно! +10 XP':'Ничего страшного — повторим!'}</strong><p><b>${h(item.en)}</b><br><span class="muted">${h(item.ru)}</span></p>${isTyped&&!ok?'<p class="muted">Допустимы другие переводы. Система не может проверить их смысл: отметка сохраняется как самооценка, без начисления балла.</p><button type="button" class="secondary" id="self-check">Мой вариант тоже верен</button>':''}<button type="button" class="primary" id="continue">Продолжить →</button></div>`;let awarded=ok;if(isTyped&&!ok)document.getElementById('self-check').addEventListener('click',()=>{store.selfReviews=store.selfReviews||{};store.selfReviews[item.id]={answer:document.getElementById('answer-input')?.value||'',at:Date.now(),status:'unverified'};save();note.querySelector('strong').textContent='Самооценка сохранена. Ответ не подтверждён автоматически.';document.getElementById('self-check').disabled=true;});const continuation=document.getElementById('continue');continuation.addEventListener('click',()=>{if(!sess||!sess.feedback||continuation.disabled)return;continuation.disabled=true;
 const cursor=store.quizResumeV1;if(!cursor||cursor.index!==sess.index||cursor.items[sess.index]!==item.id){storageMessage('Состояние теста изменилось. Перезапусти урок.');return;}
 const next={...cursor,index:sess.index+1,correct:sess.correct+Number(awarded)};
 if(!commitFields({...scoreFields(item,awarded),quizResumeV1:next})){continuation.disabled=false;return;}
 sess.correct=next.correct;sess.index=next.index;header();renderQuestion();});}
function scoreFields(item,ok){const previous=store.items[item.id]||{stage:0};const stages=[1,3,7,14,30];const now=Date.now(),early=ok&&previous.stage>0&&Number(previous.due)>now;const stage=ok?(early?previous.stage:Math.min(5,(previous.stage||0)+1)):0;const dueAt=early?previous.due:ok?now+stages[stage-1]*86400000:now;return {items:{...store.items,[item.id]:{stage,due:dueAt,last:now}},attempts:(store.attempts||0)+1,correct:(store.correct||0)+Number(ok),xp:(store.xp||0)+(ok?10:0),days:{...store.days,[dateKey()]:today()+1}};}
function score(item,ok){Object.assign(store,scoreFields(item,ok));save();header();}
function finish(){clearClock();const n=sess.items.length,correct=sess.correct,lesson=sess.lesson;let passed=false;const changes={};if(lesson){const rec=store.finished[lesson.id]||{best:0,done:false};const requiredStages=['review','vocab','grammar','reading','listening','speaking','writing'];passed=correct>=Math.ceil(n*.7)&&(lesson.index===undefined||requiredStages.every(key=>store.study?.[lesson.id]?.done?.[key]));if(passed&&lesson.index!==undefined){const log=store.study[lesson.id]||{done:{},answers:{},time:{},assessment:{}};changes.study={...store.study,[lesson.id]:{...log,done:{...log.done,exam:true},answers:{...log.answers,exam:{correct,total:n,percent:Math.round(correct/n*100)}}}};}changes.finished={...store.finished,[lesson.id]:{best:Math.max(rec.best,correct),done:rec.done||passed}};}
 if(!commitFields(changes,['quizResumeV1','activeLessonV1'])){view.innerHTML='<p>Результат не сохранён. Уже сохранённые ответы не будут начислены повторно.</p><button id="retry-finish" class="primary">Повторить сохранение</button>';document.getElementById('retry-finish').onclick=finish;return;}sess=null;view.innerHTML=`<section class="hero" style="text-align:center"><div style="font-size:55px">${correct===n?'🏆':passed?'🎉':'💪'}</div><h1>${correct===n?'Идеально!':passed?'Учебный день завершён!':lesson?'Хорошая тренировка!':'Повторение завершено!'}</h1><p>Верных ответов: <b style="color:var(--accent)">${correct} из ${n}</b></p><p>${lesson?(passed?'Все семь блоков и итоговый тест пройдены. Это завершение практики, не подтверждение CEFR.':'Для завершения дня нужны все семь учебных блоков и минимум 70% правильных ответов в тесте.'): 'Результаты сохранены; карточки вернутся в повторение по расписанию.'}</p><button class="primary" id="back-home">К урокам</button>${lesson&&!passed?'<button class="secondary" style="margin-top:10px;width:100%" id="again">Повторить урок</button>':''}</section>`;document.getElementById('back-home').addEventListener('click',showHome);if(lesson&&!passed)document.getElementById('again').addEventListener('click',()=>lesson.index===undefined?startUnit(lesson.id):showCourseUnit(lesson.index));}
document.querySelectorAll('.bottom [data-tab]').forEach(b=>b.addEventListener('click',()=>{const next=b.dataset.tab;if(sess){if(!confirm('Завершить тренировку?'))return;clearClock();sess=null;}if(next==='practice')showPractice();else if(next==='review')showReview();else if(next==='stats')showStats();else showHome();}));
const themeToggle=document.getElementById('theme-toggle');if(themeToggle)themeToggle.addEventListener('click',()=>{store.settings=store.settings||{};store.settings.theme=document.documentElement.dataset.theme==='dark'?'light':'dark';applyPreferences();save();});
if(typeof window.addEventListener==='function')window.addEventListener('pagehide',save);if(typeof document.addEventListener==='function')document.addEventListener('visibilitychange',()=>{if(document.hidden)save();});
applyPreferences();
resumeStartup();
})();
