(()=>{'use strict';
// A single bounded turn. Learner confirms recognition before GEC; no automatic grades.
let root=null,panel=null,turn=null,locked=[],followup=false;
const b=()=>window.WolfieLocal,q=id=>root.querySelector('#'+id);
const id=p=>p+Array.from(crypto.getRandomValues(new Uint8Array(12)),x=>x.toString(16).padStart(2,'0')).join('');
const txt=(tag,s)=>{const e=document.createElement(tag);e.textContent=s;return e;};
function state(s,message){root.dataset.voiceState=s;q('voice-status').textContent=message;
 const active=['recording','recognizing','gec','gec-idle','llm','llm-idle','tts','playing'].includes(s);
 if(active&&!locked.length){for(const x of panel.querySelectorAll('button'))if(!root.contains(x)&&!['local-close','local-cancel'].includes(x.id)){locked.push([x,x.disabled]);x.disabled=true;}}else if(!active&&locked.length){for(const [x,old] of locked)x.disabled=old;locked=[];}
 q('voice-followup').disabled=active||!window.WOLFIE_VOICE_HISTORY?.read();q('voice-record').disabled=active;q('voice-process').disabled=active;q('voice-end').disabled=s!=='recording';}
function finish(message,s='failed'){turn=null;state(s,message);}
function cancel(){if(!root)return;followup=false;turn=null;b()?.cancel();state('cancelled','Диалог остановлен. Неполный результат не сохранён.');}
function readiness(){
 const api=b(),digest=panel?.querySelector('#local-model-select')?.value||'';let inv={};
 try{inv=JSON.parse(api?.inventory?.()||'{}');}catch{}
 if(!api||!inv.native)return {ok:false,reason:'Локальный движок Qwen недоступен.'};
 if(!api.gecAvailable?.())return {ok:false,reason:'Локальная модель T5 недоступна.'};
 if(!api.speechPackReady?.())return {ok:false,reason:'Установи проверенный речевой пакет Whisper/Piper.'};
 if(!/^[0-9a-f]{64}$/.test(digest)||!inv.models?.some(m=>m.digest===digest))return {ok:false,reason:'Выбери установленную модель Qwen в списке.'};
 if(api.operationBusy?.())return {ok:false,reason:'Предыдущая операция ещё выполняется. Дождись её завершения.'};
 return {ok:true,reason:''};
}
function refreshReadiness(){if(!root||turn)return;const r=readiness();q('voice-readiness').textContent=r.ok?'Модели готовы. Новый разбор запускается только после подтверждения.':r.reason;}
function prerequisite(){const r=readiness();if(!r.ok){q('voice-readiness').textContent=r.reason;return false;}return true;}
function mount(p){if(root)return;panel=p;root=document.createElement('section');root.id='voice-tutor';root.innerHTML='<h3>Голосовой преподаватель · локальный режим</h3><p>Whisper распознаёт речь. Подтверди текст, затем T5 предложит исправление, Qwen выберет источник, Piper озвучит английский пример. Русское объяснение отображается текстом. Результат не является оценкой.</p><button id="voice-record" type="button" class="primary">Записать</button><button id="voice-end" type="button" class="secondary">Закончить запись</button><textarea id="voice-transcript" class="study-input" rows="3" maxlength="500" placeholder="Распознанный текст"></textarea><label for="voice-topic">Вопрос или тема урока (при необходимости)</label><input id="voice-topic" class="study-input" maxlength="300"><button id="voice-followup" class="secondary" type="button">Продолжить предыдущую тему</button><button id="voice-process" class="primary" type="button">Подтвердить текст и разобрать</button><button id="voice-cancel" class="secondary" type="button">Отменить</button><div id="voice-readiness" role="status"></div><div id="voice-status" role="status"></div><div id="voice-answer" aria-live="polite"></div><p id="voice-history"></p>';p.append(root);
 const saved=window.WOLFIE_VOICE_HISTORY?.read();if(saved)q('voice-history').textContent='Последний сохранённый разбор (без оценки): '+saved.transcript+' — '+saved.source;
 const draft=window.WOLFIE_RECOVERY?.readVoiceDraft();if(draft){q('voice-transcript').value=draft.transcript;q('voice-topic').value=draft.topic;panel.querySelector('#local-speech-lang').value=draft.locale;state('recovered','Восстановлен незавершённый разбор. Подтверди текст для новой попытки; баллы не начислялись.');}else state('ready','Установи речевой пакет и Qwen.');if(!draft&&saved?.turnId)renderPractice({id:saved.turnId,original:saved.transcript,proposal:saved.proposal,rule:null});
 q('voice-record').onclick=()=>{if(!prerequisite())return;turn={id:id('v'),stage:'recording'};q('voice-transcript').value='';q('voice-answer').replaceChildren();state('recording','Запуск микрофона…');b().whisperStartFor(turn.id);};
 q('voice-end').onclick=()=>{if(turn?.stage!=='recording')return;turn.stage='recognizing';state('recognizing','Распознавание Whisper…');b().whisperStop();};
 q('voice-process').onclick=()=>{if(!prerequisite())return;const original=q('voice-transcript').value.trim(),topic=q('voice-topic').value.trim();if(!original||original.length>500||topic.length>300){finish('Подтверди текст до 500 символов.');return;}turn={id:id('v'),gec:id('g'),llm:id('k'),stage:'gec',original,topic,digest:panel.querySelector('#local-model-select').value,locale:panel.querySelector('#local-speech-lang').value,raw:'',started:false,followup:followup?window.WOLFIE_VOICE_HISTORY?.read():null,lessonContext:window.WOLFIE_LEARNER_BRIDGE?.context()};followup=false;if(!window.WOLFIE_RECOVERY?.beginVoice({id:turn.id,transcript:original,topic,digest:turn.digest,locale:turn.locale})){finish('Не удалось сохранить черновик. Нейросети не запущены.');return;}q('voice-answer').replaceChildren(txt('p','Исходный текст: '+original));delete q('voice-answer').dataset.teacherFocus;delete q('voice-answer').dataset.topicFocus;delete q('voice-answer').dataset.clarification;const ambiguity=!topic&&window.WOLFIE_HYBRID.clarification(original);if(ambiguity){clarifyTurn(ambiguity);return;}state('gec','T5 выполняет коррекцию…');b().reviewGec(original,turn.gec);};
 q('voice-followup').onclick=()=>{
  const prior=window.WOLFIE_VOICE_HISTORY?.read(),source=window.WOLFIE_KNOWLEDGE.corpus().find(x=>x.id===prior?.source);
  if(!source)return;
  followup=true;q('voice-topic').value=source.title;q('voice-transcript').value='';q('voice-answer').replaceChildren();
  state('ready','Предыдущая тема восстановлена. Задай новый вопрос или ответь голосом; старый ответ не будет оценён повторно.');
 };
 q('voice-cancel').onclick=()=>{followup=false;cancel();};p.querySelector('#local-close').addEventListener('click',cancel);
 p.querySelector('#local-cancel').addEventListener('click',cancel);
}
function renderPractice(t){
 const p=window.WOLFIE_LEARNER_BRIDGE?.practiceForVoice(t.id),out=q('voice-answer');
 if(t.proposal!==t.original&&t.rule&&window.WOLFIE_TEACHER.validateProposal(t.rule,{rule_id:t.rule.ruleId,correction:t.proposal})){
  const retry=txt('button','Повторить исправленную фразу');retry.type='button';retry.className='secondary';
  retry.onclick=()=>{q('voice-record').click();};
  out.append(txt('p','Новая самостоятельная попытка: '+t.proposal),retry);
 }
 if(!p)return;
 const box=txt('section','');box.id='voice-objective-practice';box.append(txt('h4','Закрепи выбранную тему'),txt('p',p.prompt));const status=txt('p','');status.setAttribute('role','status');
 const buttons=p.options.map((o,i)=>{const b=txt('button',o);b.type='button';b.className='secondary';b.onclick=()=>{const r=window.WOLFIE_LEARNER_BRIDGE?.recordVoicePractice(t.id,p.item,i);if(!r?.saved){status.textContent='Ответ не сохранён.';return;}buttons.forEach(x=>x.disabled=true);status.textContent=(r.correct?'Верно. ':'Ожидаемый вариант: '+r.expected+'. ')+'Записано как практика с подсказкой, не оценка речи.';};return b;});
 box.append(...buttons,status);
 const explanation=out.querySelector('#voice-verified-explanation');
 if(t.focus?.choice===2&&explanation)out.insertBefore(box,explanation);else out.append(box);
}
function clarifyTurn(ambiguity){
 const out=q('voice-answer');out.dataset.clarification=ambiguity.kind;
 out.append(txt('h4','Уточнение смысла'),txt('p',ambiguity.question),txt('p','Исходная фраза не исправлена и не оценена. Переформулируй её в поле текста или запиши заново и подтверди.'));
 finish(ambiguity.question,'abstain');
}
function deliverSource(selected,focus,grounded=false,topicFocus=null){
  turn.source=selected;const out=q('voice-answer');out.append(txt('h4',selected.title));
  if(focus){
   const a=focus.authority,feedback=txt('p',a.kind==='retry'?'Повторная попытка совпадает с ранее проверенным исправлением: '+a.correction:'Исправленный вариант: '+a.correction);
   const explanation=txt('p',a.rule);explanation.id='voice-verified-explanation';turn.focus=focus;out.dataset.teacherFocus=focus.modelAbstained?'0':String(focus.choice);
   if(focus.choice===1)out.append(explanation,feedback);else out.append(feedback,explanation);
   out.append(txt('small',focus.modelAbstained?'Qwen воздержалась; показан независимо подтверждённый локальный разбор без оценки.':'Qwen выбрала порядок учебной обратной связи; правило проверено отдельно.'));
  }else {const explanation=txt('p',selected.explanation),example=txt('p',selected.examples[0]);if(topicFocus?.choice===2)out.append(example,explanation);else out.append(explanation,example);if(grounded){out.dataset.topicFocus=String(topicFocus.choice);out.append(txt('small',(topicFocus.modelAbstained?'Qwen воздержалась; ':'Qwen выбрала порядок объяснения; ')+'учебный источник подтверждён по явно названной грамматической теме; это не проверка всей фразы.'));}}
  out.append(txt('small','Источник: '+selected.source));
  // Read the actual independently verified correction, not an unrelated source example.
  const spoken=focus?focus.authority.correction:window.WOLFIE_KNOWLEDGE.spokenExample(selected,turn.original,turn.proposal,turn.rule);
  turn.stage='tts';state('tts','Piper синтезирует английский пример…');b().piperSpeakFor(spoken,turn.locale,turn.id);
}
function advance(){if(!turn||b()?.operationBusy?.())return;
 if(turn.stage==='gec-idle'){
  const ambiguity=!turn.topic&&window.WOLFIE_HYBRID.clarification(turn.original);
  if(ambiguity){clarifyTurn(ambiguity);return;}
  const r=window.WOLFIE_TEACHER.analyze(turn.original);turn.rule=r.status==='supported-pattern'?r:null;
  // Explicit learner topic is the retrieval question; unrelated transcript words must not distort it.
  const question=turn.topic||turn.original+(turn.rule?'\n'+turn.rule.title:'');
  const context=!turn.topic&&turn.rule?{topic:turn.rule.title,level:turn.rule.level,verifiedRule:turn.rule.ruleId,verifiedSentence:turn.original}:{};
  if(!turn.followup&&(turn.topic||!turn.rule&&/^\s*(?:please\s+)?(?:explain|tell me|help me|what|why|how|which|when|where|can you|could you)\b/iu.test(turn.original)))context.explicitTopic=true;
  if(turn.followup)context.retry={prior:turn.followup,current:turn.original,topic:turn.topic};
  if(turn.followup)context.conversation={previous:turn.followup.transcript,previousSource:turn.followup.source,current:turn.original};
  if(turn.lessonContext?.lesson)context.lesson=turn.lessonContext.lesson;
  if(turn.lessonContext?.priority)context.priority=turn.lessonContext.priority;
  if(!turn.topic&&!turn.rule&&turn.proposal===turn.original&&!/\?\s*$/.test(turn.original)&&!/^\s*(?:please\s+)?(?:explain|tell me|help me|what|why|how|which|when|where|can you|could you)\b/iu.test(turn.original)){
   finish('Нет подтверждённого исправления. Уточни, какой смысл или грамматическую конструкцию нужно проверить.','abstain');return;
  }
  context.requireNeuralTopic=true;
  const session=window.WOLFIE_KNOWLEDGE.prepare(question,context);
  if(session.status==='clarify'){clarifyTurn(session.clarification);return;}
  // Named topics remain independently grounded, but the voice route must
  // complete the real Qwen bridge before TTS or persistence.
  if(session.grounded)turn.proposal=turn.original;
  if(session.status!=='ready'){finish(session.reason||'Недостаточно проверенных материалов. Уточни тему.','abstain');return;}
  if(session.focus&&turn.proposal!==session.focus.authority.correction){finish('Исправление и проверенный учебный контекст не совпали.','abstain');return;}
  turn.session=session;turn.question=question;turn.stage='llm';
  if(session.focus||session.topicFocus){
   if(typeof b().generateTeacherFocus!=='function'){finish('Локальный режим педагогического выбора недоступен.');return;}
   state('llm','Qwen выбирает следующий учебный шаг…');b().generateTeacherFocus(turn.digest,(session.focus||session.topicFocus).prompt,turn.llm);
  }else{state('llm','Qwen выбирает учебный источник…');b().generateTutor(turn.digest,session.prompt,turn.llm);}
 }else if(turn.stage==='llm-idle'){
  const focus=turn.session.focus?(window.WOLFIE_KNOWLEDGE.selectFocus(turn.session,turn.raw)||window.WOLFIE_KNOWLEDGE.verifiedFallback(turn.session,turn.raw,turn.proposal)):null;
  const topicFocus=turn.session.topicFocus?window.WOLFIE_KNOWLEDGE.selectGroundedFocus(turn.session,turn.raw,turn.question):null;
  const selected=turn.session.topicFocus?topicFocus?.source:turn.session.focus?focus?.source:window.WOLFIE_KNOWLEDGE.select(turn.session,turn.raw);
  if(!selected||!selected.examples?.[0]||selected.examples[0].length>500){finish('Модель не выбрала допустимый источник. Уточни тему.','abstain');return;}
  if(!turn.topic&&turn.rule&&selected.id!=='rule:'+turn.rule.ruleId){finish('Выбранный источник не подтверждает обнаруженное правило.','abstain');return;}
  deliverSource(selected,focus,!!turn.session.grounded,topicFocus);
 }
}
function event(type,value){if(!root)return false;if(type==='voice-abort'){if(turn)finish('Диалог прерван при переходе в фон.','cancelled');return true;}
 if(type==='idle'){advance();refreshReadiness();return false;}
 if(!turn)return /^voice-(?:asr|tts)-/.test(type);
 const t=turn;
 if(type==='voice-asr-recording:'+t.id){state('recording','Идёт запись Whisper…');return true;}
 if(type==='voice-asr-done:'+t.id){if(typeof value!=='string'||!value.trim()||value.length>500){finish('Распознанный текст пуст или превышает лимит.');return true;}q('voice-transcript').value=value;finish('Проверь распознанный текст и подтверди его.','recognized');return true;}
 if(type==='voice-asr-fail:'+t.id||type==='voice-tts-fail:'+t.id){finish(value==='No speech'?'Речь не обнаружена. Проверь микрофон и повтори запись.':'Речевая операция не завершена.');return true;}
 if(type==='gec-done:'+t.gec&&t.stage==='gec'){if(typeof value!=='string'||!value.trim()||value.length>1500){finish('Недопустимый результат T5.');return true;}const review=window.WOLFIE_HYBRID.reviewVoiceGec(t.original,value);if(review.status==='invalid'){finish('Недопустимый результат T5.');return true;}t.proposal=review.proposal;if(review.status==='clarify'&&!t.topic){clarifyTurn(review.clarification);return true;}const out=q('voice-answer');if(review.rule){out.append(txt('p','Проверяемое правило: '+review.proposal),txt('p',window.WOLFIE_KNOWLEDGE.explainRule(review.rule)));if(review.status==='rule-supported')out.append(txt('p','Вариант T5 не подтверждён правилом.'));if(review.status==='partial-rule-supported')out.append(txt('p','Подтверждена только часть изменений T5. Другие изменения не внесены; это не полная проверка грамматики или смысла.'));}else{out.append(txt('p',review.status==='semantic-risk'?'Предложение T5 отклонено: возможно изменение смысла.':review.status==='unchanged'?'T5 не предложила изменения. Это не гарантия правильности.':'Предложение T5 не подтверждено; для отдельной проверки используй текстовый разбор.'));out.append(txt('p','Исходная фраза сохранится без автоматического исправления.'));}t.stage='gec-idle';state('gec-idle','Грамматический результат получен.');return true;}
 if(type==='gec-fail:'+t.gec&&t.stage==='gec'){
  if(value!=='UnrepresentableInput'&&value!=='UnrepresentableOutput'){finish('T5 не завершила коррекцию.');return true;}
  // Vocabulary failure is not evidence that the sentence is correct or incorrect.
  // An explicit lesson question can still receive source-backed, ungraded assistance.
  t.proposal=t.original;
  q('voice-answer').append(txt('p','Словарь T5 не поддерживает часть фразы или результата. Грамматическая проверка не завершена; исходная фраза не изменена, оценка не выставлена.'));
  if(!t.topic){finish('Уточни фразу или отдельно укажи грамматическую тему.','abstain');return true;}
  t.stage='gec-idle';state('gec-idle','Грамматическая проверка недоступна. Продолжаем только разбор указанной темы.');return true;
 }
 if(type==='knowledge-start:'+t.llm&&t.stage==='llm'){t.started=true;return true;}
 if(type==='knowledge-token:'+t.llm&&t.stage==='llm'){if(t.started&&t.raw.length+value.length<=500)t.raw+=value;else{t.started=false;t.raw='';}return true;}
 if(type==='knowledge-fail:'+t.llm&&t.stage==='llm'){finish('Qwen не завершила выбор.');return true;}
 if(type==='knowledge-done:'+t.llm&&t.stage==='llm'){if(!t.started){finish('Недопустимый ответ модели.');return true;}t.stage='llm-idle';state('llm-idle','Источник получен; проверка…');return true;}
 if(type==='voice-tts-playing:'+t.id&&t.stage==='tts'){t.stage='playing';state('playing','Воспроизводится синтезированный Piper пример.');return true;}
 if(type==='voice-tts-done:'+t.id&&t.stage==='playing'){const ok=window.WOLFIE_VOICE_HISTORY?.save(t.original,t.proposal,t.source.id,t.source.examples[0],t.id);if(ok){q('voice-history').textContent='Последний сохранённый разбор (без оценки): '+t.original+' — '+t.source.id;renderPractice(t);}finish(ok?'Диалог завершён, разбор сохранён.':'Диалог завершён, сохранение не подтверждено.',ok?'complete':'save-failed');return true;}
 return /^voice-(?:asr|tts)-/.test(type);
}
window.WOLFIE_VOICE={mount,event,cancel,refreshReadiness};
})();
