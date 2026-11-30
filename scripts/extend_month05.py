#!/usr/bin/env python3
"""Append authored B1 material to existing day 122–128 packs; preserve card slots."""
import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]; A=ROOT/'app/src/main/assets'; D=ROOT/'data/curriculum'
P='window.WOLFIE_CONTEXT_PACKS=(window.WOLFIE_CONTEXT_PACKS||[]).concat('; C='window.WOLFIE_CONTEXT_CHECKS=Object.assign(window.WOLFIE_CONTEXT_CHECKS||{},'
def read(f,prefix):
 s=f.read_text();assert s.startswith(prefix) and s.endswith(');\n');return json.loads(s[len(prefix):-3])
def encode(x,p):return p+json.dumps(x,ensure_ascii=False,separators=(',',':'))+');\n'
def rows(s):return [r.strip().split('|') for r in s.strip().splitlines()]
def add(words,phrases,dialogue,reading,question,grammar,ex,can,pron,dictation):
 def exercise(x):
  k,p,a,b,why=x.split('|')
  if k=='C':return ['choice',p,[a]+b.split(';'),0,why]
  if k=='T':return ['type',p,[a]+(b.split(';') if b else []),why]
  if k=='O':return ['order',p,a.split()[::-1],a,why]
 q=question.split('|')
 return dict(words=rows(words),phrases=rows(phrases),dialogue=rows(dialogue),reading=reading,question=[q[0],q[1:],0],grammar=grammar,ex=[exercise(x) for x in ex.strip().splitlines()],can=can,pron=pron,dictation=dictation)
content={
122:add('''a shift-transfer checklist|контрольный список передачи смены
an unresolved discrepancy|неустранённое расхождение
an escalation contact|контакт для эскалации
a documented decision|задокументированное решение''','''By noon, the team had already checked the records.|К полудню команда уже проверила записи.
The request was still awaiting approval.|Заявка всё ещё ожидала согласования.
We need to establish who made that decision.|Нужно установить, кто принял это решение.
Please record the outstanding discrepancy separately.|Пожалуйста, зафиксируйте оставшееся расхождение отдельно.
I will acknowledge receipt of the handover.|Я подтвержу получение информации о передаче смены.''','''Ben|Had anyone contacted the approval team before lunch?|Кто-нибудь связался с группой согласования до обеда?
Colleague|Yes, but they had not replied when we left.|Да, но они не ответили к моменту нашего ухода.
Ben|Then I will keep the request open in the record.|Тогда я оставлю заявку открытой в журнале.
Colleague|Thanks. Please note that the inspection itself is complete.|Спасибо. Отметьте, что сама диагностика завершена.''','Before signing the handover, Ben compares the timestamps in both records. He finds that the inspection note had been entered an hour before the approval request. He adds a separate contact for the unresolved decision and asks the coordinator to acknowledge receipt. The record now shows the evidence for each status rather than a single vague label.','What helps Ben establish the order of events?|The recorded timestamps|A guess from the next shift|The name of the equipment','В вопросах had ставится перед подлежащим: Had anyone contacted the team? В отрицании — had not + V3. Past Perfect нужен для связи с другой точкой в прошлом; он не обязателен, если последовательность уже ясна.','''C|At three o'clock the supervisor discovered that nobody ___ the form.|had signed|has signed;signing|Подпись относится к более раннему прошлому.
T|Use past perfect negative: We ___ (not receive) a reply when we left.|had not received|hadn't received|Had not + V3.
O|Собери: К обеду группа уже записала результаты.|By lunch the team had already recorded the results||By lunch задаёт границу в прошлом.''','Различать подтверждённое завершение, ожидание согласования и владельца следующего действия.','handover /ˈhændəʊvə/; discrepancy /dɪˈskrepənsi/','By noon, the team had checked the records, but approval was still pending.'),
123:add('''a measurable improvement|измеримое улучшение
a concrete illustration|конкретный пример
a lessons-learned review|анализ извлечённых уроков
a source-validation step|этап проверки''','''I learned from reviewing my own work.|Я извлёк урок из проверки собственной работы.
Instead of blaming a colleague, I checked the original record.|Вместо обвинения коллеги я проверил исходную запись.
I am comfortable with receiving constructive feedback.|Я спокойно воспринимаю конструктивную обратную связь.
We reduced errors by checking the figures twice.|Мы сократили число ошибок, дважды проверяя цифры.
Thank you for asking about a specific example.|Спасибо за вопрос о конкретном примере.''','''Interviewer|What did you do after discovering the mistake?|Что вы сделали после обнаружения ошибки?
Mila|I notified the coordinator before issuing a corrected report.|Я уведомила координатора до выпуска исправленного отчёта.
Interviewer|How do you prevent similar mistakes now?|Как вы сейчас предотвращаете похожие ошибки?
Mila|By comparing important figures with the source record.|Сравнивая важные цифры с исходной записью.''','Mila prepares a second example before her next interview. She describes the situation, her responsibility, the action she took and the observed result. Instead of inventing a percentage, she explains exactly what changed in the checking process. She practises answering follow-up questions without memorising a complete script.','Why does Mila avoid inventing a percentage?|She wants to report an observed result accurately|She cannot remember her employer’s name|She wants to avoid answering','После by, before, after, without и instead of, если далее следует действие, используется V-ing. Предлог to в be used to / look forward to также требует герундий, но infinitive to — другая конструкция.','''C|She improved the process by ___ the figures.|checking|check;to check|После by нужен герундий.
T|Complete: He left without ___ (sign) the form.|signing||Without + V-ing.
O|Собери: Я проверил файл перед отправкой отчёта.|I checked the file before sending the report||Before + V-ing.''','Описать конкретный опыт без преувеличения, назвать проверяемый результат и действие.','constructive /kənˈstrʌktɪv/; measurable /ˈmeʒərəbl/','I reduced the chance of an error by comparing the figures with the source record.'),
124:add('''a complaint reference|номер обращения
a replacement offer|предложение замены
a service recovery|восстановление качества обслуживания
a promised update|обещанное обновление статуса''','''I will acknowledge your complaint today.|Я подтвержу получение вашей жалобы сегодня.
We will not close the case without your confirmation.|Мы не закроем обращение без вашего подтверждения.
I can confirm receipt, but not the final decision.|Я могу подтвердить получение, но не окончательное решение.
You will receive an update even if the case is still open.|Вы получите информацию, даже если обращение ещё открыто.
Please keep your complaint reference for future messages.|Сохраните номер обращения для дальнейшей переписки.''','''Customer|Will you let me know if the review takes longer?|Вы сообщите мне, если рассмотрение займёт больше времени?
Mila|Yes, I will send an update on Thursday regardless.|Да, в любом случае я сообщу новости в четверг.
Customer|Do I need to contact you again first?|Мне нужно сначала связаться с вами ещё раз?
Mila|No, we will contact you using the details you provided.|Нет, мы свяжемся с вами по предоставленным контактам.''','On Thursday Mila still does not have a final decision, so she sends a short update as promised. It confirms which details have been checked and explains that a replacement has to be authorised by another department. The customer is not asked to repeat information already supplied. A new review date is recorded.','What does Mila do before a final decision is available?|Sends the promised update|Closes the complaint|Asks the customer to start a new case','Will + базовая форма подходит для обещания или решения, принятого сейчас. Уточняй, что именно обещано: I will investigate — обещание действия, не результата. В отрицании will not / won’t.','''C|I ___ contact you by Friday, even if the issue is not resolved.|will|am;will to|Will + bare infinitive.
T|Complete the promise: We ___ (not / close) the case today.|will not close|won't close|Отрицательное обещание.
O|Собери: Я сообщу вам о решении завтра.|I will inform you of the decision tomorrow||Will + base form.''','Сформулировать сочувствие, обещание действия, срок обновления и границы полномочий.','complaint /kəmˈpleɪnt/; regardless /rɪˈɡɑːdləs/','I will send an update on Thursday, even if the case is still open.'),
125:add('''a delivery dependency|зависимость от поставки
a contingency plan|резервный план
a revised milestone|пересмотренный этап
an early warning|раннее предупреждение''','''If the attachment arrives by noon, we will include it.|Если вложение придёт к полудню, мы включим его.
Unless the supplier replies, the section will remain open.|Если поставщик не ответит, раздел останется открытым.
We can prepare a contingency plan in parallel.|Мы можем параллельно подготовить резервный план.
The revised milestone depends on confirmation.|Пересмотренный срок зависит от подтверждения.
I will flag the risk before it affects the delivery.|Я обозначу риск до того, как он повлияет на сдачу.''','''Coordinator|What will happen if the file arrives tomorrow?|Что произойдёт, если файл придёт завтра?
Mila|We will review the missing section in the morning.|Утром мы рассмотрим недостающий раздел.
Coordinator|And if it does not arrive?|А если он не придёт?
Mila|Unless we receive it, we will deliver only the confirmed sections.|Если мы его не получим, сдадим только подтверждённые разделы.''','The coordinator writes two possible outcomes into the schedule. If the attachment arrives, the team can review it during the reserved time. Otherwise the completed sections will be delivered with a clear note about the dependency. The supplier is asked to confirm an expected date, not to promise an impossible deadline.','Why does the schedule contain two outcomes?|The attachment may or may not arrive|The whole report is already complete|The supplier has cancelled the project','Unless означает if not: Unless we receive it = If we do not receive it. Не добавляй not, если не намерен изменить смысл. После if/unless в обычном будущем условии ставится Present Simple, в главной части — will или can.','''C|Unless the approval ___ today, we will revise the plan.|arrives|will arrive;arrived|Present Simple в условии.
T|Complete: If the file arrives, we ___ (send) the full report.|will send|'ll send|Реальный будущий результат.
O|Собери: Если ответа не будет, мы перенесём встречу.|Unless we receive a reply we will postpone the meeting||Unless + настоящее; will + глагол.''','Описать зависимость и две возможные реакции без ложного обещания.','dependency /dɪˈpendənsi/; contingency /kənˈtɪndʒənsi/','Unless the supplier replies, we will deliver the confirmed sections first.'),
126:add('''a feedback criterion|критерий обратной связи
a practice segment|практический фрагмент
a learner response|ответ учащегося
a revised explanation|переработанное объяснение''','''I used to speak for too long without a pause.|Раньше я слишком долго говорил без паузы.
I am getting used to asking more questions.|Я привыкаю задавать больше вопросов.
The learners are used to short practical examples.|Учащиеся привыкли к коротким практическим примерам.
Could you comment on the clarity of this explanation?|Можете оценить ясность этого объяснения?
We will review the same criterion next time.|В следующий раз проверим тот же критерий.''','''Colleague|Are you used to teaching small groups?|Вы привыкли обучать небольшие группы?
Ben|Yes, but I used to give them too much information at once.|Да, но раньше я давал им слишком много информации сразу.
Colleague|How are you changing the next session?|Как вы меняете следующее занятие?
Ben|I am getting used to leaving time for a learner response.|Я привыкаю оставлять время для ответа учащегося.''','At the next session Ben gives the group a brief example, then asks each learner to explain one part in their own words. He notes which questions are difficult and adjusts the next example. Afterwards his colleague uses the same feedback criteria as before. Ben treats the comparison as evidence rather than a personal judgement.','What makes the second feedback session comparable?|The same criteria are used|The colleague asks no questions|The lesson is cancelled','Used to + начальная форма описывает прежнюю привычку. Be used to + noun/V-ing означает «быть привыкшим»; get used to — процесс привыкания. В вопросе Did you use to…? после did пишется use.','''C|She is used to ___ small teams.|training|train;trained|Be used to + gerund.
T|Complete: Did you ___ (use to) work alone?|use to||После did — use.
O|Собери: Я привыкаю к работе с новой программой.|I am getting used to working with the new software||Get used to + V-ing.''','Различить прежнюю привычку, привычное действие сейчас и процесс привыкания.','criterion /kraɪˈtɪəriən/; feedback /ˈfiːdbæk/','I used to give long explanations, but now I am getting used to asking more questions.'),
127:add('''a revised invitation|обновлённое приглашение
an agenda item|пункт повестки
a decision deadline|срок принятия решения
a scheduling conflict|конфликт расписания''','''We are meeting the design team on Thursday.|В четверг мы встречаемся с проектной группой.
I am going to circulate the revised agenda.|Я собираюсь разослать обновлённую повестку.
We have not confirmed the budget decision yet.|Мы ещё не подтвердили решение по бюджету.
Could you flag any scheduling conflicts?|Можете указать возможные конфликты расписания?
I will send the updated invitation now.|Я сейчас отправлю обновлённое приглашение.''','''Participant|Are we discussing the figures this afternoon?|Мы обсуждаем цифры сегодня днём?
Coordinator|No, we are meeting the finance team on Thursday.|Нет, мы встречаемся с финансовой группой в четверг.
Participant|What are you going to include in the new agenda?|Что вы собираетесь включить в новую повестку?
Coordinator|The decision deadline and the documents to review.|Срок принятия решения и документы для рассмотрения.''','Before the meeting, the coordinator compares the available documents with the revised agenda. Two design items are ready for discussion, but the figures required for the budget item are missing. She sends a short message describing the confirmed arrangement for Thursday and requests any conflicts before updating the shared calendar.','Why is the budget item postponed?|The required figures are missing|The design team has already approved the budget|The meeting has no agenda','Present Continuous выражает согласованную будущую договорённость с конкретным временем: We are meeting on Thursday. Be going to — намерение. Will — решение или обещание сейчас. Все формы могут пересекаться по смыслу, выбор зависит от контекста.','''C|We have booked the room: we ___ the supplier at ten.|are meeting|met;have meet|Подтверждённая договорённость.
T|Complete the intention: I am ___ (going to / revise) the agenda.|going to revise||Be going to + base verb.
O|Собери: Я отправлю приглашение сейчас.|I will send the invitation now||Решение принято в момент речи.''','Отделить согласованное расписание, намерение и ещё не принятое решение.','agenda /əˈdʒendə/; circulate /ˈsɜːkjəleɪt/','We are meeting on Thursday. I will send the revised invitation now.'),
128:add('''a sample entry|пример заполнения
a required field|обязательное поле
a concise description|краткое описание
a clarification request|запрос на уточнение''','''Could you explain what this field is for?|Не могли бы вы объяснить, для чего это поле?
Do you know whether the reference is mandatory?|Вы знаете, обязателен ли номер ссылки?
I would like to know where the example is stored.|Я хотел бы узнать, где хранится пример.
Can you confirm how the date should be written?|Можете подтвердить, как следует записывать дату?
Let me repeat the requirement in my own words.|Позвольте повторить требование своими словами.''','''Employee|Could you tell me what the last field should contain?|Не могли бы вы сказать, что должно быть в последнем поле?
Coordinator|It needs a short description, not a complete report.|Нужно краткое описание, а не полный отчёт.
Employee|Do you know whether we should include the reference number?|Вы знаете, нужно ли включать номер обращения?
Coordinator|Yes. I will add a sample entry with fictional data.|Да. Я добавлю пример с вымышленными данными.''','The employee tries the sample with a fictional case and notices that one label can still be interpreted in two ways. She asks what the label refers to instead of guessing. The coordinator explains the difference and adds a second example. The completed template is then reviewed by another colleague who has not used it before.','Why is a second example added?|One label has two possible interpretations|The original document is missing|The employee has already submitted the report','В косвенном вопросе сохраняй порядок подлежащее + сказуемое: Could you tell me where the form is? В вопросах без вопросительного слова используй if или whether. Не вставляй do/does/did внутрь придаточного.','''C|Could you tell me where ___?|the form is|is the form;does the form|Повествовательный порядок.
T|Complete: Do you know ___ (whether / the field / is / required)?|whether the field is required||Whether + subject + verb.
O|Собери: Вы знаете, когда начинается совещание?|Do you know when the meeting starts||Не используется does внутри косвенного вопроса.''','Уточнить непонятное поле, запросить пример и подтвердить понимание своими словами.','clarification /ˌklærɪfɪˈkeɪʃən/; mandatory /ˈmændətəri/','Could you tell me where the example is stored and whether the reference is required?')}
checks={}
for f in A.glob('context_checks*.js'):
 s=f.read_text();checks.update(json.loads(s[s.index('{"mission-'):s.rfind('}')+1]))
result=[]
for f in sorted(A.glob('context_packs_*.js')):
 packs=read(f,P);changed=False
 for p in packs:
  if p['day'] not in content:continue
  d=content[p['day']];assert p.get('profile')!='extended-v1'
  for k in ('words','phrases','dialogue'):p[k]+=d[k]
  p['reading']['paragraphs'].append(d['reading']);p['reading']['questions'].append(d['question']);p['grammar']['rule']+=' '+d['grammar'];p['grammar']['exercises']+=d['ex'];p['profile']='extended-v1';p['competency']={'prerequisites':'Занятия A2 и предыдущие темы B1.','canDo':p['goal'],'successCriteria':d['can'],'cefr':'B1-not-independently-calibrated','reviewDays':[1,3,7]};p['pronunciation']=d['pron'];p['dictation_script']=d['dictation'];result.append({'pack':p,'checks':checks[p['id']],'source_shard':f.name});changed=True
 if changed:f.write_text(encode(packs,P))
assert sorted(x['pack']['day'] for x in result)==list(range(122,129))
(D/'month05-legacy-extensions.json').write_text(json.dumps(sorted(result,key=lambda r:r['pack']['day']),ensure_ascii=False,indent=2)+'\n')
print('7 authored B1 extensions; existing slots retained; independent review pending')
