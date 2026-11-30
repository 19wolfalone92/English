(()=>{'use strict';
const original=window.WOLFIE_DIAGNOSTIC_FORMS||[],extended=window.WOLFIE_DIAGNOSTIC_EXTENDED||[],exams=window.WOLFIE_DIAGNOSTIC_EXAMS||[],forms=[...original,...extended,...exams];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm=s=>String(s??'').toLowerCase().trim().replace(/[’‘]/g,"'").replace(/\s+/g,' ').replace(/[.!?]$/,'');
const getForm=id=>forms.find(f=>f.id===id);
function evaluate(form,answers,audioRequested={}){
 const stats={Vocabulary:{correct:0,total:0},Grammar:{correct:0,total:0},Reading:{correct:0,total:0}};
 if(form.listeningScript)stats.Listening={correct:0,total:0};
 const results=form.items.map(q=>{const a=answers[q.id];const ok=(q.skill!=='Listening'||audioRequested[q.id]===true)&&(q.options?Number.isInteger(a)&&a===q.correct:typeof a==='string'&&q.answers.some(x=>norm(x)===norm(a)));stats[q.skill].total++;stats[q.skill].correct+=Number(ok);return {id:q.id,skill:q.skill,ok};});
 return {stats,results,unassessed:form.listeningScript?['Speaking','Writing']:['Listening','Speaking','Writing'],qualification:form.examProfile==='authored-v3'?'authored-practice-exam-not-CEFR':form.listeningScript?'extended-diagnostic-not-CEFR':'screening-only',...(form.listeningScript?{listeningRequested:form.items.filter(q=>q.skill==='Listening'&&audioRequested[q.id]===true).length}:{} )};
}
const exposed=(f,history)=>history.some(h=>h.formId===f.id||h.formId===f.originalId);
function chooseForm(level,history){const options=(exams.length?exams:extended.length?extended:original).filter(f=>f.level===level);return options.find(f=>!exposed(f,history))||options.find(f=>!history.some(h=>h.formId===f.id))||options.slice().sort((a,b)=>(history.filter(h=>h.formId===a.id).at(-1)?.at||0)-(history.filter(h=>h.formId===b.id).at(-1)?.at||0))[0];}
function recommend(level,stats){const gaps=Object.entries(stats).filter(([,v])=>v.correct/v.total<.75).map(([k])=>k);return gaps.length?'Повтори '+gaps.join(', ')+' на уровне '+level+'.':'Можно попробовать следующий уровень диагностики. Это не подтверждает CEFR.';}
function mount(view,{store,save,onExit,onPractice,speak=()=>false}){
 const model=store.diagnostic||(store.diagnostic={history:[],active:null});
 model.history=Array.isArray(model.history)?model.history:[];
 const node=s=>view.querySelector(s);
 const draw=html=>{view.innerHTML='<section class="diagnostic-shell"><button id="diag-back" class="secondary" type="button">← К курсу</button>'+html+'</section>';node('#diag-back').onclick=onExit;if(typeof window.scrollTo==='function')window.scrollTo(0,0);};
 function menu(){
  const last=model.history.at(-1);
  draw('<span class="eyebrow">WOLFIE · CHECKPOINT</span><h1>Диагностика знаний</h1><p>Внутренние тренировочные формы: словарь, грамматика, чтение и аудирование (локальный TTS). Открытые ответы требуют преподавателя. Не официальный экзамен CEFR; ключи встроены в офлайн-приложение.</p><div class="diag-levels">'+['A1','A2','B1','B2'].map(l=>'<button class="secondary" data-diag-level="'+l+'">'+l+' · начать</button>').join('')+'</div>'+(model.active?'<button class="primary" id="diag-resume">Продолжить незавершённый тест</button>':'')+(last?'<div class="question-card"><h2>Последний результат · '+esc(getForm(last.formId)?.level||'')+'</h2>'+scoreHtml(last.report)+'<button id="diag-last" class="secondary">Разбор ответов</button></div>':'')+'<p class="muted">Устная и письменная речь требуют независимой оценки. Локальный TTS не подтверждает качество аудирования.</p>');
  view.querySelectorAll('[data-diag-level]').forEach(b=>b.onclick=()=>{if(model.active){node('#diag-resume').focus();return;}const f=chooseForm(b.dataset.diagLevel,model.history);model.active={formId:f.id,index:0,answers:{},writing:'',speaking:'',seen:exposed(f,model.history)};save();render();});
  if(model.active)node('#diag-resume').onclick=render;
  if(last)node('#diag-last').onclick=()=>result(last);
 }
 function scoreHtml(report){return Object.entries(report.stats).map(([k,v])=>'<p><b>'+esc(k)+'</b> '+esc(v.correct)+'/'+esc(v.total)+'</p>').join('')+'<p>'+esc((report.unassessed||['Listening','Speaking','Writing']).join(' · '))+' — не оценены</p>';}
 function render(){
  const s=model.active,f=getForm(s?.formId);if(!f){model.active=null;save();menu();return;}
  if(s.index>=f.items.length){production(s,f);return;}
  const q=f.items[s.index],a=s.answers[q.id];
  draw('<p class="muted">'+f.level+' · '+(s.index+1)+'/'+f.items.length+(s.seen?' · повторная форма':' · новая форма')+'</p><div class="bar"><div style="width:'+Math.round(s.index/f.items.length*100)+'%"></div></div>'+(q.skill==='Reading'?'<article class="study-reading"><h2>'+esc(f.title)+'</h2><p>'+esc(f.passage)+'</p></article>':'')+(q.skill==='Listening'?'<button class="secondary" id="diag-listen">Прослушать · локальный TTS</button>':'')+'<h1>'+esc(q.skill)+'</h1><p>'+esc(q.prompt)+'</p>'+(q.options?'<fieldset class="study-questions"><legend>Выбери ответ</legend>'+q.options.map((x,i)=>'<label><input type="radio" name="diag-choice" value="'+i+'" '+(a===i?'checked':'')+'> '+esc(x)+'</label>').join('')+'</fieldset>':'<label for="diag-answer">Ответ</label><input id="diag-answer" class="study-input" type="text" autocomplete="off" maxlength="500" value="'+esc(a)+'">')+'<p id="diag-error" role="status"></p><button id="diag-next" class="primary">Далее</button><button id="diag-skip" class="secondary">Не знаю / пропустить</button>');
  if(q.skill==='Listening')node('#diag-listen').onclick=()=>{if(speak(f.listeningScript)){(s.audioRequested||(s.audioRequested={}))[q.id]=true;save();node('#diag-error').textContent='Запрос озвучки выполнен. Восприятие звука не проверено.';}else node('#diag-error').textContent='Локальный голос недоступен. Можно пропустить.';};
  if(q.options)view.querySelectorAll('[name="diag-choice"]').forEach(b=>b.onchange=()=>{s.answers[q.id]=Number(b.value);save();});
  else node('#diag-answer').oninput=e=>{s.answers[q.id]=e.target.value;save();};
  let advanced=false;const advance=skip=>{if(advanced||model.active!==s)return;const value=s.answers[q.id];if(!skip&&q.skill==='Listening'&&!s.audioRequested?.[q.id]){node('#diag-error').textContent='Сначала запроси озвучку или пропусти.';return;}if(!skip&&(value==null||(q.options?(!Number.isInteger(value)||value<0||value>=q.options.length):typeof value!=='string'||!value.trim()||value.length>500))){node('#diag-error').textContent='Введи ответ или выбери «Не знаю».';return;}advanced=true;if(skip)s.answers[q.id]=null;s.index++;save();render();};
  node('#diag-next').onclick=()=>advance(false);node('#diag-skip').onclick=()=>advance(true);
 }
 function production(s,f){
  draw('<h1>Свободные ответы</h1><p>Объективный тест завершён. Для полноценной проверки нужны оба открытых ответа и преподаватель. Пропущенные ответы сохраняются как незавершённые компетенции; балл CEFR не присваивается.</p><label for="diag-writing">Writing · '+esc(f.writing)+'</label><textarea id="diag-writing" class="study-input" rows="6" maxlength="4000">'+esc(s.writing)+'</textarea><label for="diag-speaking">Speaking · '+esc(f.speaking)+'</label><textarea id="diag-speaking" class="study-input" rows="4" maxlength="4000" placeholder="Заметки к устному ответу">'+esc(s.speaking)+'</textarea><button class="primary" id="diag-finish">Завершить и показать результат</button>');
  if(f.rubric){const rubric=view.ownerDocument?.createElement('p');if(rubric){rubric.textContent='Speaking: '+f.rubric.speaking.join('; ')+'. Writing: '+f.rubric.writing.join('; ')+'. '+f.rubric.scale;node('#diag-finish').before(rubric);}}
  node('#diag-writing').oninput=e=>{s.writing=e.target.value;save();};node('#diag-speaking').oninput=e=>{s.speaking=e.target.value;save();};
  node('#diag-finish').onclick=()=>{if(model.active!==s)return;const rec={formId:f.id,at:Date.now(),seen:s.seen,answers:{...s.answers},writing:s.writing,speaking:s.speaking,...(f.listeningScript?{audioRequested:{...s.audioRequested}}:{}),report:evaluate(f,s.answers,s.audioRequested)};model.history.push(rec);model.active=null;save();result(rec);};
 }
 function result(rec){const f=getForm(rec.formId);if(!f){menu();return;}const coverage=f.examProfile==='authored-v3'?'<p>Отвечено объективных заданий: '+f.items.filter(q=>rec.answers[q.id]!==null&&rec.answers[q.id]!==undefined).length+'/'+f.items.length+'; письменный ответ: '+(rec.writing.trim()?'сохранён, не оценён':'нет')+'; заметки к устному ответу: '+(rec.speaking.trim()?'сохранены, не оценены':'нет')+'. Независимая квалификация не выполнена.</p>':'';draw('<h1>Результат · '+f.level+'</h1><p>'+(rec.seen?'Повторная форма: возможен эффект запоминания.':'Первая попытка на этой форме.')+'</p>'+scoreHtml(rec.report)+coverage+'<p>'+esc(recommend(f.level,rec.report.stats))+'</p>'+(f.listeningScript?'<p>Запрос озвучки: '+Number(rec.report.listeningRequested||0)+'/'+f.items.filter(q=>q.skill==='Listening').length+'. Это не доказательство восприятия звука.</p>':'')+'<details class="question-card"><summary>Разбор заданий</summary>'+f.items.map((q,i)=>'<p><b>'+(i+1)+'. '+esc(q.prompt)+'</b><br>Твой ответ: '+esc(q.options?q.options[rec.answers[q.id]]??'—':rec.answers[q.id]??'—')+'<br>Ожидаемый ответ: '+esc(q.options?q.options[q.correct]:q.answers.join(' / '))+'<br>'+ (rec.report.results[i].ok?'Верно':'Повторить')+'</p>').join('')+'</details><button class="primary" id="diag-menu">Другой тест</button><button class="secondary" id="diag-practice">Практика курса</button>');
  node('#diag-menu').onclick=menu;node('#diag-practice').onclick=onPractice;
 }
 menu();
}
window.WOLFIE_DIAGNOSTIC={forms,evaluate,chooseForm,recommend,mount};
})();
