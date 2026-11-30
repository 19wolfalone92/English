#!/usr/bin/env python3
"""Author-written lessons. The helper serializes text; it does not invent lesson content."""
import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
lessons=[]
def lesson(day,title,ru,goal,grammar,rule,pattern,pitfall,words,phrases,dialogue,reading,questions,listening,exercises,checks,speaking,writing,model,competency,pronunciation,dictation):
 def rows(s):return [x.strip().split('|') for x in s.strip().splitlines()]
 def q(s,i):
  a=s.split('|'); opts=a[1:]; shift=(day+i)%len(opts);return [a[0],opts[shift:]+opts[:shift],(-shift)%len(opts)]
 def ex(s,i):
  kind,p,correct,other,why=s.split('|');
  if kind=='C':
   opts=[correct]+other.split(';'); shift=(day+i)%len(opts);return ['choice',p,opts[shift:]+opts[:shift],(-shift)%len(opts),why]
  if kind=='T':return ['type',p,[correct]+([*other.split(';')] if other else []),why]
  if kind=='O':return ['order',p,correct.split()[::-1],correct,why]
  raise ValueError(kind)
 p=dict(id=f'mission-v2-{day:03}',day=day,level='B1',title=title,ru=ru,goal=goal,version=1,profile='extended-v1',quality='authored-not-independently-reviewed',grammar=dict(title=grammar,rule=rule,pattern=pattern,example=model.split('. ')[0]+'.',pitfall=pitfall,exercises=[ex(x,i) for i,x in enumerate(exercises.strip().splitlines())]),words=rows(words),phrases=rows(phrases),dialogue=rows(dialogue),reading=dict(title=title,paragraphs=reading.strip().split('\n\n'),questions=[q(x,i) for i,x in enumerate(questions.strip().splitlines())]),listening=q(listening,4),speaking=speaking.split('|'),writing=writing.split('|'),model=model,competency=dict(prerequisites='Освоенные базовые формы A2 и предыдущие темы B1.',canDo=goal,successCriteria=competency,cefr='B1-not-independently-calibrated',reviewDays=[1,3,7]),pronunciation=pronunciation,dictation_script=dictation)
 lessons.append(dict(pack=p,checks=[ex(x,i+6) for i,x in enumerate(checks.strip().splitlines())]))

lesson(121,'Choosing a training priority','Выбор профессионального навыка','Согласовать цель обучения, оценить ограничения и планировать результат.','First conditional','If + Present Simple выражает реальное возможное условие; will/can + глагол — будущий результат. If the course fits my schedule, I will apply. Событие после if не гарантировано.','If the course is available, I will register.','Не ставь will в обычной условной части: If the course will be available неверно в данном контексте.',
'''a skills gap|пробел в навыках
an induction course|вводный курс
a training budget|бюджет на обучение
a learning objective|учебная цель
a supervised task|задание под наблюдением
a practice log|журнал практики
a course provider|поставщик образовательных услуг
a workload estimate|оценка нагрузки
a review date|дата контрольной встречи
a transferable skill|переносимый навык''',
'''I would like to identify my main skills gap.|Я хотел бы определить главный пробел в навыках.
If the course fits my schedule, I will apply.|Если курс подходит по расписанию, я подам заявку.
Which skill will be useful in my daily work?|Какой навык пригодится в моей ежедневной работе?
We need a realistic workload estimate.|Нам нужна реалистичная оценка нагрузки.
Can I practise the skill with a mentor?|Могу ли я отработать навык с наставником?
I will keep a record of what I have learnt.|Я буду вести запись того, что изучил.
The objective needs to be specific.|Цель должна быть конкретной.
If the budget is limited, we can start with one module.|Если бюджет ограничен, мы можем начать с одного модуля.
Let’s agree on a review date.|Давайте согласуем дату проверки.
I want to demonstrate the skill, not just attend the course.|Я хочу продемонстрировать навык, а не просто посетить курс.''',
'''Employee|I would like to improve my technical writing.|Я хотел бы улучшить техническое письмо.
Manager|Which task is most difficult for you?|Какое задание для вас самое трудное?
Employee|Summarising complex information clearly.|Ясное краткое изложение сложной информации.
Manager|If we find a suitable course, will you have time to attend?|Если найдём подходящий курс, у вас будет время посещать его?
Employee|Yes, if I can reserve Tuesday afternoons.|Да, если смогу выделить вторую половину вторников.
Manager|We can also arrange a supervised practice task.|Мы можем также организовать практическое задание под наблюдением.
Employee|Could we review a sample report after four weeks?|Можем проверить пример отчёта через четыре недели?
Manager|Certainly. Let’s agree on the criteria first.|Конечно. Сначала согласуем критерии.''',
'''Anna wants to improve her professional communication, but she has a limited amount of time for formal training. She initially considers three courses: presentation skills, technical writing and spreadsheet analysis. Instead of choosing the longest course, she compares the skills with tasks she performs at work. Her most frequent difficulty is writing short summaries of complex events. She discusses this with her manager and explains that she wants a measurable learning objective.

The manager suggests a short writing course followed by practice on fictional technical reports. Anna will attend if the provider can offer a suitable afternoon session. She also agrees to keep a record of drafts and feedback. After four weeks, they will compare an initial report with a new one using the same criteria: clarity, accuracy and organisation. They will not count course attendance as proof that the skill has improved.''',
'''Which skill is Anna’s priority?|Technical writing|Public speaking|Spreadsheet analysis
What condition must be met before she attends?|A suitable afternoon session|A course lasting six months|An unlimited training budget
How will she record practice?|Keep drafts and feedback|Count only attendance|Delete her first report
Which criterion is used to compare reports?|Clarity|Number of pages only|The provider's reputation''',
'When will they review a sample report?|After four weeks|Tomorrow morning|After one year',
'''C|If the provider ___ a suitable date, I will register.|offers|will offer;offered|If + Present Simple.
T|If I finish the module, I ___ (ask) for feedback.|will ask|'ll ask|Will expresses future result.
O|Собери: Если у нас будет время, мы сравним отчёты.|If we have time we will compare the reports||Present in if clause.
C|If the budget is limited, we ___ begin with a short course.|can|will can;can to|Can + base verb.
T|Complete: If the session ___ (not fit) my schedule, I will wait.|does not fit|doesn't fit|Present Simple negative.
O|Собери: Я подам заявку, если курс будет доступен.|I will apply if the course is available||If clause can follow result.''',
'''C|If the trainer ___ a practice task, we will discuss it.|suggests|will suggest;suggested|Real condition in Present Simple.
T|Complete: We ___ (review) the examples if the mentor agrees.|will review|'ll review|Future result.
T|Переведи: Если я получу отзыв, я исправлю черновик.|If I receive feedback, I will revise the draft|If I receive feedback I will revise the draft|If + present; will + base.''',
'Explain which professional skill you want to improve and why.|Compare two training options using specific constraints.|Negotiate a protected practice slot with a manager.|Give two possible outcomes using if clauses.|Describe how you would demonstrate progress after a month.',
'Write a training request with a specific objective and time constraint.|Write three measurable review criteria for a fictional report.|Describe a backup training plan if the preferred course is unavailable.',
'If the course fits my schedule, I will apply. I will compare my initial and final reports using the same criteria.','Назвать конкретный навык, согласовать условие участия и предложить проверяемый результат.','objective /əbˈdʒektɪv/; transferable /trænsˈfɜːrəbl/','If the course fits my schedule, I will apply and keep a practice log.')

lesson(131,'Choosing between two work schedules','Сравнение рабочих графиков','Обсудить гипотетические изменения графика и их последствия.','Second conditional','If + Past Simple, would + базовая форма описывает воображаемое настоящее или будущее. В формальном стиле If I were подходит для советов и гипотез.','If I worked earlier, I would finish earlier.','Не используй would в обычной if-части второго условного.',
'''a compressed schedule|сжатый рабочий график
a fixed shift|фиксированная смена
a flexible start|гибкое начало работы
a commuting time|время поездки на работу
a coverage requirement|требование присутствия персонала
a trial period|пробный период
a shift overlap|перекрытие смен
a shared calendar|общий календарь
a work-life balance|баланс работы и личной жизни
a staffing gap|нехватка персонала''',
'''If I started earlier, I would avoid the traffic.|Если бы я начинал раньше, я бы избегал пробок.
Would the team have enough coverage in the afternoon?|Хватало бы персонала во второй половине дня?
A flexible start could reduce commuting time.|Гибкое начало могло бы сократить время поездки.
If we tried it for a month, we could compare the results.|Если бы попробовали месяц, могли бы сравнить результаты.
I would prefer a fixed shift on Fridays.|Я предпочёл бы фиксированную смену по пятницам.
The proposal must not leave a staffing gap.|Предложение не должно создавать нехватку персонала.
We could keep a shared calendar.|Мы могли бы вести общий календарь.
If I were in your position, I would ask for a trial.|На вашем месте я бы попросил пробный период.
Let’s define what successful coverage means.|Давайте определим, что значит достаточное присутствие.
We should discuss the effect on the whole team.|Нужно обсудить влияние на всю команду.''',
'''Employee|If I started at seven, I would finish before the evening traffic.|Если бы начинал в семь, закончил бы до вечерних пробок.
Manager|Would that leave enough people in the office later?|Хватало бы людей в офисе позже?
Employee|I could arrange an overlap with the second shift.|Я мог бы согласовать перекрытие со второй сменой.
Manager|What would you do if a meeting were scheduled at four?|Что бы вы сделали, если бы встречу назначили на четыре?
Employee|I would adjust my hours on that day.|В тот день я бы изменил свой график.
Manager|We could try the arrangement for four weeks.|Мы могли бы попробовать такой график четыре недели.
Employee|How would we assess the trial?|Как бы мы оценили пробный период?
Manager|By comparing coverage, delays and feedback.|Сравнив присутствие персонала, задержки и отзывы.''',
'''David spends a long time travelling to work during the busiest part of the morning. He considers asking for an earlier start, but he knows that his team needs someone available throughout the afternoon. Rather than presenting the idea as an individual benefit, he prepares two possible schedules and identifies the hours when staffing would be affected. He also suggests a temporary arrangement that could be reversed if it causes problems.

At the discussion, his manager asks what would happen if an urgent meeting were arranged late in the day. David explains that he could adjust his hours when necessary, provided that changes were recorded in the shared calendar. They agree on a four-week trial and three review criteria: availability, delays and feedback from colleagues. The manager does not promise a permanent change before the results have been examined.''',
'''Why does David want an earlier start?|To avoid busy traffic|To reduce his working hours|To change employer
What is the manager concerned about?|Afternoon staffing|The price of the calendar|The colour of the office
How long is the trial?|Four weeks|Two days|One year
When may the arrangement become permanent?|After a review of the results|Immediately|Before the trial begins''',
'How will the team assess the trial?|Coverage, delays and feedback|Attendance at a course|The employee’s salary',
'''C|If I ___ at seven, I would miss the traffic.|started|would start;start|Second conditional uses past form.
T|If we had another colleague, we ___ (extend) the overlap.|would extend|'d extend|Would + base.
O|Собери: Если бы я был на вашем месте, я бы предложил испытание.|If I were in your position I would suggest a trial||Were in hypothetical situation.
C|What would you do if the meeting ___ at four?|started|would start;will start|Hypothetical if-clause.
T|Complete: If the trial caused delays, we ___ (return) to the old schedule.|would return|'d return|Hypothetical consequence.
O|Собери: Мы могли бы сравнить результаты, если бы попробовали это.|We could compare the results if we tried it||Could expresses a possible consequence.''',
'''C|If the office ___ closer, I would walk to work.|were|will be;would be|Hypothetical situation.
T|If you had a free afternoon, what ___ (you / do)?|would you do||Would before subject in question.
T|Переведи: Если бы мы изменили график, нам понадобился бы новый план.|If we changed the schedule, we would need a new plan|If we changed the schedule we would need a new plan|Second conditional.''',
'Explain a disadvantage of your current schedule without exaggeration.|Propose an alternative and identify a team constraint.|Give two hypothetical responses to a late meeting.|Role-play the manager asking for a reversible trial.|Summarise the criteria that would justify a permanent change.',
'Write a request for a four-week schedule trial.|Compare two fictional work schedules in 100 words.|Write a review note with hypothetical responses to staffing gaps.',
'If I started earlier, I would avoid traffic. We could try a new schedule for four weeks.','Сформулировать гипотезу, учесть интересы команды и предложить проверяемый пробный период.','coverage /ˈkʌvərɪdʒ/; commute /kəˈmjuːt/','If we tried a flexible start for four weeks, we could compare coverage and delays.')

lesson(132,'Waiting for a supplier confirmation','Ожидание подтверждения поставщика','Согласовать действия после получения ответа, не обещая неподтверждённое.','Future time clauses','After, before, when, as soon as, until вводят придаточные времени. Для будущего события в придаточной части обычно Present Simple; в главной — will. When предполагает ожидаемое событие, if — условное.','I will update the record as soon as the reply arrives.','Не ставь will после as soon as в обычном придаточном времени.',
'''a delivery confirmation|подтверждение поставки
an estimated arrival|предполагаемое прибытие
a purchase reference|номер закупки
a shipment notice|уведомление об отгрузке
a confirmed quantity|подтверждённое количество
a lead time|срок поставки
a tracking update|обновление отслеживания
a receipt check|проверка получения
a substitute item|заменяющая позиция
a written acknowledgement|письменное подтверждение''',
'''Please confirm the expected arrival date.|Пожалуйста, подтвердите ожидаемую дату прибытия.
I will update the record as soon as we receive your reply.|Я обновлю запись, как только получим ответ.
We will not change the order until you confirm the quantity.|Мы не изменим заказ, пока вы не подтвердите количество.
Can you include the purchase reference in your reply?|Можете указать номер закупки в ответе?
When the shipment arrives, we will check the documents.|Когда груз прибудет, мы проверим документы.
If the original item is unavailable, please suggest an alternative.|Если исходной позиции нет, предложите альтернативу.
The current date is an estimate, not a confirmation.|Текущая дата — оценка, а не подтверждение.
I will contact the team before the delivery arrives.|Я свяжусь с командой до прибытия поставки.
We will acknowledge receipt after we check the quantity.|Мы подтвердим получение после проверки количества.
Please tell us if the lead time changes.|Сообщите, если срок поставки изменится.''',
'''Buyer|Has our order been dispatched yet?|Наш заказ уже отправлен?
Supplier|Not yet. We expect to dispatch it on Wednesday.|Пока нет. Ожидаем отправку в среду.
Buyer|When will you be able to confirm the quantity?|Когда сможете подтвердить количество?
Supplier|As soon as the warehouse completes its check.|Как только склад завершит проверку.
Buyer|I will update our record when I receive your message.|Я обновлю нашу запись, когда получу ваше сообщение.
Supplier|If the lead time changes, I will let you know.|Если срок поставки изменится, я сообщу.
Buyer|Please include the purchase reference.|Пожалуйста, укажите номер закупки.
Supplier|Certainly. We will send a written confirmation.|Конечно. Отправим письменное подтверждение.''',
'''A purchasing assistant is preparing a weekly update about several deliveries. One supplier has given an estimated dispatch date, but the warehouse has not confirmed the quantity. The assistant notices that the internal schedule describes the delivery date as confirmed. She changes the wording to estimated and records the exact source of the information. She then sends a short request asking the supplier to confirm the quantity and include the purchase reference.

The supplier replies that the warehouse check will be completed on Wednesday. As soon as the written confirmation arrives, the assistant will update the internal record and contact the receiving team. Until then, she keeps the original order unchanged. She prepares an alternative plan in case the requested item becomes unavailable. Her weekly update clearly separates confirmed facts from expected future events.''',
'''What is not confirmed initially?|The quantity|The purchase reference|The name of the assistant
Which word is changed in the schedule?|Confirmed becomes estimated|Wednesday becomes Monday|Warehouse becomes office
When will the assistant update the record?|After the written confirmation arrives|Before contacting the supplier|Immediately without evidence
Why is an alternative plan prepared?|The item may become unavailable|The delivery has already failed|The order has been received''',
'When can the supplier confirm the quantity?|When the warehouse completes its check|After the buyer pays again|Before the warehouse opens',
'''C|I will call you as soon as the message ___.|arrives|will arrive;arrived|Present Simple after as soon as.
T|We will wait until the supplier ___ (reply).|replies||Time clause in present.
O|Собери: Я обновлю журнал, когда получу подтверждение.|I will update the record when I receive confirmation||When + present.
C|___ the item is unavailable, we will consider a substitute.|If|When definitely;Until not|An uncertain condition needs if.
T|Complete: Before the goods ___ (arrive), we will prepare the documents.|arrive||Future time clause.
O|Собери: Мы подтвердим получение после проверки количества.|We will acknowledge receipt after we check the quantity||After + present.''',
'''C|As soon as the team ___ the figures, I will send the update.|checks|will check;checked|Present in time clause.
T|Complete: Do not close the request until the customer ___ (confirm) receipt.|confirms||Until + present.
T|Переведи: Если срок изменится, мы сообщим вам.|If the lead time changes, we will inform you|If the lead time changes we will inform you|If + present.''',
'Explain the difference between an estimated and a confirmed date.|Ask a supplier to provide a quantity and reference.|Describe the steps you will take when a reply arrives.|Explain what you will do if the item is unavailable.|Give a spoken delivery update separating facts from expectations.',
'Write a short request for written shipment confirmation.|Write a status note including two future time clauses.|Write an alternative plan if a supplier cannot deliver.',
'I will update the record as soon as we receive the written confirmation. Until then, the date remains an estimate.','Использовать when/as soon as/until и if по смыслу, не выдавая ожидание за подтверждение.','quantity /ˈkwɒntəti/; acknowledgement /əkˈnɒlɪdʒmənt/','We will update the record as soon as the written confirmation arrives.')

lesson(133,'Explaining a change in a report','Объяснение изменения отчёта','Описать внесённые изменения и причины, используя пассивный залог.','Present and past passive','Пассив: be + V3. Present Simple passive — is/are + V3; Past Simple passive — was/were + V3. Выделяет объект действия; by указывает исполнителя при необходимости.','The figure was corrected after the review.','Не опускай be: The report corrected неверно, если имеется в виду, что отчёт был исправлен.',
'''a revised report|переработанный отчёт
a source figure|исходное числовое значение
a correction note|пояснение к исправлению
a document revision|редакция документа
a version history|история версий
an approval record|запись согласования
a calculation error|ошибка вычисления
a supporting document|подтверждающий документ
a distribution list|список рассылки
a superseded copy|устаревшая копия''',
'''The figure was corrected after the review.|Значение было исправлено после проверки.
The original copy is retained in the archive.|Исходная копия сохраняется в архиве.
The reason for the change is recorded here.|Причина изменения записана здесь.
The revised report was sent to the same recipients.|Переработанный отчёт был отправлен тем же получателям.
The total was checked against the source figures.|Итог был проверен по исходным значениям.
Which section was affected by the error?|Какой раздел затронула ошибка?
The document is reviewed before distribution.|Документ проверяется перед рассылкой.
The superseded copy is marked clearly.|Устаревшая копия чётко помечается.
No conclusions were changed by the correction.|Исправление не изменило выводы.
Please refer to the current revision.|Пожалуйста, используйте актуальную редакцию.''',
'''Reviewer|Why was this report revised?|Почему этот отчёт был переработан?
Author|A figure was copied incorrectly from the source record.|Значение было неверно перенесено из исходной записи.
Reviewer|Were the conclusions affected?|Выводы были затронуты?
Author|No, only the total in the summary was corrected.|Нет, исправлен только итог в сводке.
Reviewer|Where is the previous version stored?|Где хранится предыдущая версия?
Author|It is retained in the document archive.|Она сохраняется в архиве документов.
Reviewer|Was the correction note sent to the recipients?|Пояснение к исправлению было отправлено получателям?
Author|Yes, and the old copy was marked as superseded.|Да, и старая копия помечена как устаревшая.''',
'''During a routine review of a monthly report, Sophie notices a discrepancy between the total in the summary and the supporting table. She checks the source figures and discovers that one value was copied incorrectly. The detailed table is accurate, and the conclusions do not depend on the incorrect total. However, the document has already been distributed, so she cannot simply replace the file without explaining what changed.

A corrected version is prepared and reviewed by another colleague. The original report is retained in the archive with a clear superseded label. A short correction note is sent to the same distribution list, identifying the affected section and explaining that the conclusions remain unchanged. The revision history records the date and reason for the change. Sophie learns that a transparent correction is more useful than silently replacing an earlier document.''',
'''Where is the discrepancy found?|In the summary total|In the distribution list|In the title only
What remains accurate?|The supporting table|The incorrect total|The copied value
What happens to the original report?|It is retained and labelled|It is destroyed|It is treated as current
What is sent to the recipients?|A correction note|A new unrelated report|A request to delete all records''',
'Which part of the report was corrected?|The total in the summary|Every conclusion|The document archive',
'''C|The original version ___ retained in the archive.|is|retains;is retain|Present passive.
T|Complete: The figure ___ (was / correct) yesterday.|was corrected||Past passive.
O|Собери: Документ проверяется перед рассылкой.|The document is reviewed before distribution||Is + V3.
C|The conclusions ___ not changed by the correction.|were|was;did|Plural past passive.
T|Complete: The notes are ___ (store) in the shared folder.|stored||Are + V3.
O|Собери: Исправление было отправлено всем получателям.|The correction was sent to all recipients||Was sent.''',
'''C|The earlier drawing ___ replaced after the review.|was|were;did|Singular past passive.
T|Complete: The files ___ (are / check) before archiving.|are checked||Present passive.
T|Переведи: Причина записана в истории версий.|The reason is recorded in the version history||Is + past participle.''',
'Explain a fictional reporting discrepancy without blaming a person.|Describe which information was corrected and which remained unchanged.|Explain where old versions are retained.|Role-play a reviewer asking about the scope of a correction.|Retell the revision process using three passive constructions.',
'Write a correction note naming the affected section.|Write a five-sentence version history entry.|Describe why silently replacing an old report may cause confusion.',
'The summary total was corrected. The original version is retained in the archive, and the conclusions remain unchanged.','Указать объект изменения, причину и границы исправления, правильно используя пассив.','revision /rɪˈvɪʒən/; discrepancy /dɪˈskrepənsi/','The revised report was sent to the recipients, and the original was retained in the archive.')

lesson(134,'Giving an estimate with uncertainty','Оценка с неопределённостью','Объяснить вероятные причины задержки без категоричных неподтверждённых утверждений.','Modals of possibility and deduction','May, might, could выражают возможность, must — сильный вывод при достаточных основаниях, cannot — невозможность по имеющимся данным. После модального глагола используется base form.','The delay might be caused by a missing document.','Не превращай предположение в факт: might be не равно is.',
'''a possible cause|возможная причина
an initial estimate|предварительная оценка
an uncertainty range|диапазон неопределённости
a missing record|отсутствующая запись
a plausible explanation|правдоподобное объяснение
a confirmed finding|подтверждённый результат
a working assumption|рабочее предположение
a supporting observation|подтверждающее наблюдение
a further check|дополнительная проверка
a revised forecast|уточнённый прогноз''',
'''The delay might be related to a missing document.|Задержка может быть связана с отсутствующим документом.
We do not have enough evidence to confirm the cause.|У нас недостаточно доказательств, чтобы подтвердить причину.
The file could be in a different folder.|Файл может находиться в другой папке.
This explanation seems plausible, but it is not confirmed.|Это объяснение выглядит правдоподобным, но не подтверждено.
We may need more time for the review.|Нам может понадобиться больше времени на проверку.
The record cannot be the final version; it is marked draft.|Запись не может быть окончательной: она помечена как черновик.
The estimate is based on the information available now.|Оценка основана на доступной сейчас информации.
I will revise the forecast after the next check.|Я уточню прогноз после следующей проверки.
Let’s distinguish observations from assumptions.|Давайте отличать наблюдения от предположений.
There might be another explanation.|Может быть другое объяснение.''',
'''Manager|Why is the review taking longer than expected?|Почему проверка занимает больше времени, чем ожидалось?
Analyst|The supporting file might be missing.|Подтверждающий файл, возможно, отсутствует.
Manager|Are you sure it was never uploaded?|Вы уверены, что его никогда не загружали?
Analyst|No. It could be stored under a different name.|Нет. Возможно, он хранится под другим именем.
Manager|What can you confirm at the moment?|Что вы можете подтвердить сейчас?
Analyst|The current folder contains only the draft report.|В текущей папке находится только черновой отчёт.
Manager|When will you have a better estimate?|Когда у вас будет более точная оценка?
Analyst|After we check the archive and contact the owner.|После проверки архива и связи с владельцем.''',
'''A team is waiting for the supporting document needed to complete a review. Several people believe that the file has never been uploaded, but nobody has checked the archived folders. The analyst lists three possible explanations: the file may be missing, it may have a different name, or it may be stored in a restricted folder. She explains that these are working assumptions rather than established facts.

The team can confirm only that the expected file is not present in the current folder. They agree to check the archive and ask the document owner for clarification. Meanwhile the analyst gives a provisional estimate of the review time and explains which assumptions affect it. If the file is found quickly, the original deadline may still be possible. Otherwise the forecast will need to be revised. The team avoids presenting a likely explanation as a confirmed cause.''',
'''What can the team confirm initially?|The file is absent from the current folder|The file was never uploaded|The file is definitely deleted
Why is the archive checked?|The file might be stored elsewhere|The report has already been approved|The team needs a new password
What does the estimate depend on?|The result of further checks|A fixed promise from the manager|The colour of the document
What is the main communication principle?|Separate assumptions from facts|Always choose one cause immediately|Ignore uncertain information''',
'What is present in the current folder?|Only the draft report|The final report and archive|No documents at all',
'''C|The document ___ be stored under another name.|might|might to;might is|Modal + base form.
T|Complete: We may ___ (need) more time.|need||May + bare infinitive.
O|Собери: Возможно, файл находится в архиве.|The file could be in the archive||Could expresses possibility.
C|The report is marked draft, so it ___ be the approved version.|cannot|must;will definitely|Evidence contradicts that identification.
T|Complete: There might ___ (be) another explanation.|be||Might + base.
O|Собери: Нам может понадобиться ещё одна проверка.|We may need another check||May + base.''',
'''C|The label is missing; the record ___ belong to another project.|could|could to;could belongs|Possibility modal.
T|Complete: The estimate might ___ (change) after the meeting.|change||Bare infinitive.
T|Переведи: Возможно, нам понадобится дополнительное время.|We may need additional time|We might need additional time|Possibility, not certainty.''',
'Give three possible explanations for a missing fictional file.|State two confirmed observations without assumptions.|Describe how a further check could change an estimate.|Role-play a manager demanding certainty before evidence is available.|Give a short update using may, might and could appropriately.',
'Write a provisional estimate with two assumptions.|Write a paragraph separating facts and possible causes.|Write a revised forecast after one fictional assumption is disproved.',
'The file might be missing, but we have not checked the archive. We may need more time for the review.','Различать подтверждённое, возможное и опровергнутое, не изменяя степень уверенности.','plausible /ˈplɔːzəbl/; uncertainty /ʌnˈsɜːtənti/','The file might be stored under another name. We need another check before confirming the cause.')

lesson(135,'Reporting what a colleague said','Передача слов коллеги','Передать информацию совещания, различая сообщение, вопрос и просьбу.','Reported speech','Say + (that) clause; tell + object + (that) clause. При прошедшем reporting verb время часто сдвигается назад, если сообщение относится к прошлому: said that the file was ready. Для актуального факта сдвиг не обязателен. Reported questions используют прямой порядок слов.','She said that the report was ready. / She told me that the report was ready.','Не употребляй told без объекта в этой конструкции: She told that…',
'''a meeting summary|сводка совещания
a reported statement|переданное высказывание
a direct quotation|прямая цитата
a follow-up question|уточняющий вопрос
a message recipient|получатель сообщения
a verbal agreement|устная договорённость
a clarification note|пояснительная запись
a decision record|запись решения
a source attribution|указание источника
a factual correction|фактическое исправление''',
'''She said that the report was ready.|Она сказала, что отчёт готов.
He told me that the meeting had been postponed.|Он сообщил мне, что совещание перенесли.
The coordinator asked whether we had received the file.|Координатор спросил, получили ли мы файл.
Could you confirm that I understood you correctly?|Можете подтвердить, что я правильно вас понял?
The manager asked us to send a short summary.|Руководитель попросил нас отправить краткую сводку.
I did not hear a final decision.|Я не слышал окончательного решения.
Please identify who provided this information.|Пожалуйста, укажите, кто предоставил эту информацию.
She explained why the deadline had changed.|Она объяснила, почему срок изменился.
The minutes should distinguish decisions from comments.|Протокол должен отличать решения от комментариев.
I will ask the speaker to confirm the wording.|Я попрошу выступавшего подтвердить формулировку.''',
'''Colleague|What did the coordinator say about the deadline?|Что координатор сказал о сроке?
Anna|She said that the original date was still possible.|Она сказала, что первоначальная дата всё ещё возможна.
Colleague|Did she confirm it as the final date?|Она подтвердила её как окончательную?
Anna|No, she asked whether the supplier had replied.|Нет, она спросила, ответил ли поставщик.
Colleague|What did she ask us to do?|Что она попросила нас сделать?
Anna|She asked us to send a status update tomorrow.|Она попросила отправить обновление статуса завтра.
Colleague|Then we should not record a confirmed deadline yet.|Значит, пока не следует записывать срок как подтверждённый.
Anna|Agreed. I will check the wording with her.|Согласна. Я уточню формулировку у неё.''',
'''After a project meeting, Anna is asked to prepare a short summary for colleagues who could not attend. She notices that a participant’s notes describe the proposed deadline as an agreed decision. During the meeting, however, the coordinator had only said that the original date might still be possible. She had asked whether the supplier had replied and requested a further status update before confirming the schedule.

Anna separates the coordinator's statement, question and request into three entries. She identifies the speaker in each entry and avoids using quotation marks because she is paraphrasing rather than copying the exact words. She sends the relevant extract to the coordinator for confirmation. The coordinator agrees that the date is not final. Anna updates the summary and learns that reported speech should preserve not only the basic content, but also the degree of certainty in the original message.''',
'''Why does Anna check the notes?|They describe a proposed deadline as agreed|They contain no meeting date|They are written in another language
What did the coordinator request?|A further status update|An immediate final decision|A cancellation of the project
Why does Anna avoid quotation marks?|She is paraphrasing the speaker|She cannot identify the speaker|The meeting was not recorded anywhere
What remains unconfirmed?|The final deadline|The existence of a meeting|The request for an update''',
'What did the coordinator ask about?|Whether the supplier had replied|Whether the office was open|Whether Anna had changed jobs',
'''C|She ___ me that the file was ready.|told|said;told to|Tell + object.
T|Complete: He said that he ___ (be) busy at that time.|was||Backshift for past context.
O|Собери: Она спросила, получили ли мы файл.|She asked whether we had received the file||Reported question uses statement order.
C|The manager asked us ___ the summary.|to send|send;sent|Ask + object + infinitive.
T|Complete: She explained why the meeting ___ (had / change).|had changed||Past perfect in reported context.
O|Собери: Он сказал, что решение не было окончательным.|He said that the decision was not final||Say + that clause.''',
'''C|The reviewer ___ that another check was required.|said|told us to;told to|Say + that clause.
T|Complete: He asked me ___ (to / confirm) the date.|to confirm||Ask + object + infinitive.
T|Переведи: Она спросила, когда началось совещание.|She asked when the meeting had started|She asked when the meeting started|Indirect word order; both tenses can fit context.''',
'Report a fictional colleague’s statement using said.|Report a request using asked us to.|Report a question about a missing file.|Explain the difference between a proposal and an agreed decision.|Summarise three remarks from a fictional meeting without changing their certainty.',
'Write a brief meeting summary with attributed statements.|Rewrite three direct remarks as reported speech.|Write a clarification note to the speaker asking whether a date is final.',
'She said that the date was still possible. She asked us to send a further status update before confirming it.','Передать высказывание, вопрос и просьбу, сохранив степень уверенности и источник.','quotation /kwəʊˈteɪʃən/; attribution /ˌætrɪˈbjuːʃən/','The coordinator said that the date was still possible and asked us to send an update.')

if __name__=='__main__':
 (ROOT/'data/curriculum/month05-1.json').write_text(json.dumps(lessons,ensure_ascii=False,indent=2)+'\n')
