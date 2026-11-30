#!/usr/bin/env python3
"""Individually authored B1 work communication units, following days 121–135."""
import author_month05 as a
import json
a.lessons.clear();lesson=a.lesson
lesson(136,'Explaining a delay','Объяснение задержки','Сообщить причину задержки, её последствия и предложить реалистичный срок.','Because, because of, so','Because вводит придаточное с подлежащим и глаголом; because of — существительное или именную группу. So вводит результат. Различай причину и следствие.','The delivery is late because the road is closed.','Не смешивай because of с полным придаточным: because of the road was closed.',
'''a revised deadline|пересмотренный крайний срок
a transport disruption|сбой в перевозках
an outstanding item|невыполненный пункт
a knock-on effect|цепочка последствий
a realistic estimate|реалистичная оценка
a contingency arrangement|резервная договорённость
an expected arrival|ожидаемое прибытие
a time allowance|запас времени
a status notification|уведомление о состоянии
a handover delay|задержка передачи''',
'''The shipment has been delayed because of roadworks.|Отправка задержалась из-за дорожных работ.
The original deadline is no longer realistic.|Первоначальный срок уже нереалистичен.
I will send an updated estimate this afternoon.|Сегодня днём я отправлю обновлённую оценку.
We can complete the paperwork in the meantime.|Тем временем мы можем завершить оформление документов.
The delay may affect the next stage.|Задержка может повлиять на следующий этап.
Could you confirm the revised arrival time?|Не могли бы вы подтвердить новое время прибытия?
We have allowed an extra hour for transport.|Мы предусмотрели дополнительный час на перевозку.
I cannot confirm the exact date yet.|Пока я не могу подтвердить точную дату.
Please let us know if another delay occurs.|Сообщите, если возникнет ещё одна задержка.
The supplier is checking the available options.|Поставщик проверяет доступные варианты.''',
'''Coordinator|Do you have an update on the delivery?|Есть новости о поставке?
Supplier|The driver is delayed because of a road closure.|Водитель задерживается из-за перекрытия дороги.
Coordinator|Does that affect tomorrow's appointment?|Это влияет на завтрашнюю встречу?
Supplier|Possibly, but I cannot confirm the arrival time yet.|Возможно, но пока я не могу подтвердить время прибытия.
Coordinator|We can prepare the documents in the meantime.|Тем временем мы можем подготовить документы.
Supplier|I will contact the driver again at noon.|Я снова свяжусь с водителем в полдень.
Coordinator|Please send us a revised estimate by one.|Пожалуйста, пришлите обновлённую оценку к часу.
Supplier|Certainly. I will distinguish confirmed facts from estimates.|Конечно. Я отделю подтверждённые факты от оценок.''',
'''A small design company is waiting for a package containing samples for a presentation. The package was expected on Monday morning, but the courier reports that a major road is closed. The project coordinator cannot promise that the samples will arrive before lunch. Instead of making an unsupported prediction, she tells the presentation team what is known and what remains uncertain. She explains that the road closure is the reason for the delay and that the next appointment may have to be moved.

The team decides to use the waiting time to finish the written part of the presentation. The coordinator asks the courier to provide a revised estimate by one o'clock. If the package arrives before four, the team can still inspect the samples that day. If it arrives later, they will agree on a different appointment. Nobody treats the estimated arrival time as a guarantee.''',
'''Why is the package late?|A road is closed|The presentation was cancelled|The samples were damaged
What can the team do while waiting?|Finish the written part|Guarantee the arrival|Order identical samples immediately
When is the updated estimate requested?|By one o'clock|By midnight|Next week
What remains uncertain?|The actual arrival time|The reason for the delay|The team's decision to prepare paperwork''',
'When will the supplier contact the driver again?|At noon|At four|Tomorrow morning',
'''C|The appointment was moved ___ the delivery was late.|because|because of;despite|Because introduces a clause.
C|The route changed ___ the road closure.|because of|because;so|Because of precedes a noun phrase.
T|We did not have the samples, ___ we used photographs. (result)|so||So introduces a result.
T|Переведи: Мы ждём из-за проблемы с перевозкой.|We are waiting because of a transport problem|We're waiting because of a transport problem|Because of + noun.
O|Собери: Поставка опоздала, потому что дорога была закрыта.|The delivery was late because the road was closed||Because + clause.
C|The courier was delayed, ___ the team changed its plan.|so|because;because of|The second clause is the result.''',
'''C|The meeting started late ___ a power cut.|because of|because;so|A noun phrase follows.
T|Complete: The file was unavailable, ___ we postponed the review.|so||Consequence connector.
T|Переведи: Мы изменили срок, потому что заказ ещё не прибыл.|We changed the deadline because the order had not arrived yet|We changed the deadline because the order hadn't arrived yet|Cause expressed by a full clause.''',
'Explain a delayed delivery in two sentences.|Give an estimate without promising a result.|Ask a colleague for a revised time.|Suggest something useful to do while waiting.|Describe a cause and two possible consequences.',
'Write a status notification with confirmed facts and uncertainty.|Write an email requesting a revised arrival time.|Write a short report describing the cause and impact of a delay.',
'The shipment is late because the road is closed. We can prepare the paperwork in the meantime and will confirm the revised estimate at noon.','Отличить причину от следствия, сообщить известные факты и обозначить неопределённость.','delay /dɪˈleɪ/; revised /rɪˈvaɪzd/; stress the second syllable.','The delivery was late because of a road closure, so the team revised its plan.')
lesson(137,'Requesting clarification politely','Вежливое уточнение','Уточнить неоднозначное сообщение и подтвердить понимание без обвинений.','Embedded questions','После Could you tell me / Do you know используется порядок слов утверждения: where the file is, а не where is the file. Yes/no вопросы вводятся if или whether.','Could you tell me when the document will be ready?','Не сохраняй инверсию прямого вопроса после вводной фразы.',
'''an ambiguous instruction|двусмысленное указание
an intended meaning|предполагаемый смысл
a clarification request|запрос на уточнение
a reference number|справочный номер
an attachment name|название вложения
a verbal agreement|устная договорённость
a specific requirement|конкретное требование
a written confirmation|письменное подтверждение
a follow-up question|уточняющий вопрос
a possible misunderstanding|возможное недоразумение''',
'''Could you tell me which file you mean?|Не могли бы вы уточнить, какой файл имеете в виду?
Do you know whether the request is final?|Вы знаете, окончателен ли запрос?
I just want to make sure I understood correctly.|Я лишь хочу убедиться, что правильно понял.
Could you explain what needs to change?|Не могли бы вы объяснить, что нужно изменить?
Is my understanding correct?|Я правильно понял?
Would you mind confirming the reference number?|Не могли бы вы подтвердить справочный номер?
I am not sure which version is current.|Я не уверен, какая версия актуальна.
Let me repeat the key point in my own words.|Позвольте повторить главное своими словами.
Does this apply to both documents?|Это относится к обоим документам?
Thank you for clearing that up.|Спасибо, что прояснили это.''',
'''Alex|Please update the figures in the latest file.|Пожалуйста, обнови цифры в последнем файле.
Nina|Could you tell me which file you mean?|Не мог бы ты уточнить, какой файл имеешь в виду?
Alex|The one attached to yesterday's message.|Тот, что приложен к вчерашнему сообщению.
Nina|There were two attachments. Do you mean the summary?|Там было два вложения. Ты имеешь в виду сводку?
Alex|Yes, the summary, not the detailed table.|Да, сводку, а не подробную таблицу.
Nina|Do you know whether the new figures have been approved?|Ты знаешь, утверждены ли новые цифры?
Alex|They are still provisional, so label them as estimates.|Они пока предварительные, так что отметь их как оценки.
Nina|Understood. I will update the summary with provisional figures.|Поняла. Я обновлю сводку предварительными цифрами.''',
'''Nina receives a short message asking her to update a document before the next team meeting. The instruction sounds simple, but the email has two attachments with similar names. One contains a detailed table and the other is a short summary. She could guess which one her colleague meant, but that might cause unnecessary work and create conflicting versions of the same figures. She decides to ask two short questions before making any changes.

First, she asks which attachment should be edited. Then she checks whether the figures are already approved or still provisional. Her colleague confirms that the summary is the relevant document and that the figures must be labelled as estimates. Nina repeats the instruction in her own words to avoid another misunderstanding. This small conversation saves time and creates a clear record of what both colleagues have agreed.''',
'''Why does Nina ask a question?|The email has two similar attachments|She has lost the email|She refuses the task
Which document should she edit?|The summary|The detailed table|Neither document
What is the status of the figures?|Provisional|Final|Deleted
How does Nina confirm her understanding?|Repeats the instruction in her own words|Sends no response|Changes both files''',
'Which file does Alex want updated?|The summary|The detailed table|A new presentation',
'''C|Could you tell me where ___?|the attachment is|is the attachment;the attachment does|Embedded question has statement order.
C|Do you know ___ the figures are final?|whether|what;which|Whether introduces a yes/no question.
T|Complete: Could you explain ___ (what / we / need)?|what we need||Statement order.
O|Собери: Не могли бы вы сказать, когда начнётся встреча?|Could you tell me when the meeting starts?||No inversion inside embedded clause.
T|Переведи: Я не уверен, какая версия актуальна.|I am not sure which version is current|I'm not sure which version is current|Which + subject + verb.
C|Would you mind telling me ___?|who sent the message|who did send the message;who the message sent|Subject question inside polite request.''',
'''C|Can you tell me where ___?|the spare key is|is the spare key;the spare key does|Statement order.
T|Complete: I need to know ___ (if / the booking / is confirmed).|if the booking is confirmed||If introduces the embedded yes/no question.
T|Переведи: Не могли бы вы сказать, какой номер нам нужен?|Could you tell me which number we need|Could you tell me what number we need|Embedded question without inversion.''',
'Clarify which of two fictional files should be edited.|Ask whether a date has been confirmed.|Restate an instruction before starting a task.|Ask a polite question about an unclear reference.|Describe a misunderstanding and how you resolved it.',
'Write a concise clarification request about two possible documents.|Transform three direct questions into polite embedded questions.|Write a confirmation message after receiving a clarification.',
'Could you tell me which attachment I should update? I would also like to know whether the figures have been approved.','Сформулировать вопрос с правильным порядком слов, уточнить объект и статус, подтвердить понимание.','whether /ˈweðə/; clarify /ˈklærɪfaɪ/; practise the voiced th sound.','Could you tell me whether the figures in the summary have been approved?')
lesson(138,'Discussing workload and priorities','Обсуждение нагрузки и приоритетов','Согласовать объём работы и распределить задачи, аргументируя приоритет.','Have to, must, do not have to','Have to — необходимость по обстоятельствам или требованиям; must — сильное требование или вывод. Do not have to означает отсутствие необходимости, must not — запрет. В прошедшем had to.','We have to finish the summary today, but we do not have to print it.','Must not не означает необязательность.',
'''a capacity limit|предел рабочей нагрузки
an urgent deliverable|срочный результат работы
a lower-priority request|менее приоритетный запрос
a competing deadline|конкурирующий крайний срок
a workload balance|баланс рабочей нагрузки
a temporary assignment|временное поручение
a delegation decision|решение о делегировании
a time-sensitive task|задача с критичным сроком
a resource constraint|ограничение ресурсов
a postponed activity|отложенное мероприятие''',
'''We have to agree on the priorities first.|Сначала нам необходимо согласовать приоритеты.
Which task has the earliest deadline?|У какой задачи самый ранний срок?
We do not have to finish everything today.|Нам не обязательно заканчивать всё сегодня.
We must not share unapproved figures externally.|Мы не должны передавать неутверждённые цифры наружу.
Can someone else handle the routine request?|Может ли кто-то другой заняться обычным запросом?
I can take responsibility for the summary.|Я могу взять на себя ответственность за сводку.
The other activity can wait until Friday.|Другое мероприятие может подождать до пятницы.
We need to allow time for a review.|Нам нужно предусмотреть время на проверку.
I have two competing deadlines this week.|У меня на этой неделе два конкурирующих срока.
Let's review the workload tomorrow morning.|Давайте пересмотрим нагрузку завтра утром.''',
'''Lead|We have three requests and only two people available.|У нас три запроса и только два свободных сотрудника.
Sam|Which request has to be completed today?|Какой запрос нужно выполнить сегодня?
Lead|The client summary. The other reports can wait.|Сводка для клиента. Другие отчёты могут подождать.
Sam|I can draft the summary if you review it.|Я могу подготовить черновик сводки, если ты его проверишь.
Lead|Agreed. We must not send it before approval.|Согласен. Мы не должны отправлять его до утверждения.
Sam|Do we have to print a copy?|Нам обязательно распечатать копию?
Lead|No, we don't have to. A digital copy is enough.|Нет, не обязательно. Электронной копии достаточно.
Sam|Then I will leave the routine requests until Friday.|Тогда я оставлю обычные запросы до пятницы.''',
'''A service team begins the week with several requests from different departments. One request involves a client summary that is due that afternoon. Another is a routine update with a deadline on Friday, while the third is an internal presentation for next month. Two team members are available, and they cannot finish every task immediately. During a short meeting they compare the actual deadlines, the consequences of missing them and the time needed for quality checks.

The team decides to complete the client summary first. One member will write it and the other will review the content. They must not send unapproved information outside the company, but they do not have to produce a printed copy. The routine update is scheduled for Friday, and the presentation is postponed until the next planning session. The team records these decisions so that other departments understand the new priorities.''',
'''What is due that afternoon?|The client summary|The presentation|The Friday update
What limits the team?|Only two members are available|There are no requests|All deadlines are identical
What is prohibited?|Sending unapproved information outside|Writing a draft|Using a digital copy
What is postponed?|The presentation|The client summary|The review of the summary''',
'Does the team have to print a copy?|No, a digital copy is enough|Yes, two copies|Only on Friday',
'''C|We ___ submit the approved report today; it is required.|have to|do not have to;must not|Necessity.
C|You ___ copy confidential notes into a public message. It is prohibited.|must not|do not have to;may|Prohibition.
T|Complete: We ___ print the file; digital copies are accepted. (no necessity)|do not have to|don't have to|Absence of necessity.
T|Переведи: Вчера нам пришлось изменить план.|We had to change the plan yesterday||Past necessity.
O|Собери: Мы не обязаны завершать все задачи сегодня.|We do not have to finish all the tasks today||No obligation.
C|Because the deadline was yesterday, we ___ work late.|had to|must to;have to yesterday|Past obligation.''',
'''C|The rule says visitors ___ enter without permission.|must not|do not have to;need not|Prohibition.
T|Complete: We ___ send a paper copy; the email is sufficient.|do not have to|don't have to|No requirement.
T|Переведи: Нам пришлось отложить встречу.|We had to postpone the meeting||Past of have to.''',
'Explain two competing deadlines and suggest a priority.|Delegate one task in a fictional team.|Explain one mandatory and one prohibited action when preparing a client summary.|Explain why an activity can wait.|Summarise an agreed workload plan.',
'Write a prioritised work plan with three deadlines.|Write a diplomatic response to an extra request.|Draft a team message explaining which tasks are mandatory and which are optional.',
'We have to finish the client summary today. We do not have to print it, but we must not send it before approval.','Назвать приоритет, объяснить ограничение и не перепутать запрет с отсутствием обязанности.','priority /praɪˈɒrəti/; obligation /ˌɒblɪˈɡeɪʃən/; stress the marked syllables.','We do not have to print the document, but we must not send it before approval.')
lesson(139,'Writing a concise incident summary','Краткое описание происшествия','Последовательно описать вымышленное событие, отделяя наблюдение от предположения.','Past Simple vs Past Continuous','Past Continuous задаёт процесс или фон в прошлом, Past Simple — завершённое событие. When и while помогают показать их связь. Не называй предположение установленным фактом.','We were reviewing the notes when the connection failed.','Не употребляй -ing после did и не ставь was перед простым прошедшим.',
'''an observed symptom|наблюдаемый признак
a preliminary finding|предварительный вывод
a sequence of events|последовательность событий
a recorded timestamp|зафиксированная метка времени
a temporary interruption|временное прерывание
a suspected cause|предполагаемая причина
a supporting record|подтверждающая запись
a factual statement|утверждение о факте
a subsequent action|последующее действие
an unresolved question|нерешённый вопрос''',
'''The interruption occurred during the review.|Прерывание произошло во время проверки.
We were preparing the summary when the screen froze.|Мы готовили сводку, когда экран завис.
The cause has not been established.|Причина не установлена.
The timestamps are taken from the event record.|Метки времени взяты из журнала событий.
We recorded the observed symptoms separately.|Мы записали наблюдаемые признаки отдельно.
The connection returned after a short interruption.|Связь восстановилась после короткого прерывания.
This is a preliminary finding, not a confirmed cause.|Это предварительный вывод, а не подтверждённая причина.
The team requested further information.|Команда запросила дополнительные сведения.
No conclusion was drawn at that stage.|На том этапе вывод не делался.
The report should distinguish observations from assumptions.|В отчёте следует различать наблюдения и предположения.''',
'''Reviewer|What were you doing when the issue occurred?|Что вы делали, когда возникла проблема?
Author|We were reviewing a set of fictional records.|Мы просматривали набор вымышленных записей.
Reviewer|What happened first?|Что произошло сначала?
Author|The screen stopped responding, then the connection disappeared.|Экран перестал реагировать, затем пропала связь.
Reviewer|Did you establish the cause?|Вы установили причину?
Author|No. We recorded the symptoms and the timestamps.|Нет. Мы зафиксировали признаки и метки времени.
Reviewer|Please keep assumptions separate from the event sequence.|Пожалуйста, отделите предположения от последовательности событий.
Author|I will include a section for unresolved questions.|Я добавлю раздел нерешённых вопросов.''',
'''During a fictional office exercise, a small team was reviewing electronic records when the display stopped responding. The team had been working on a summary for a training session. At first, one participant suggested that the problem might be connected with the network, but there was no evidence to confirm this explanation. Another participant noted the time and recorded what was visible on the screen. A few minutes later, the display began responding again.

The group wrote a short incident summary. They described the task they were performing, the order in which the symptoms appeared and the time when normal operation returned. They placed the possible network explanation in a separate section marked as unconfirmed. The purpose of the exercise was not to diagnose or repair equipment, but to practise accurate technical English. The final summary avoided blaming anyone and identified which facts still needed clarification.''',
'''What were the participants doing when the display stopped responding?|Reviewing electronic records|Replacing a device|Preparing a meal
Was the cause confirmed?|No|Yes, a network fault|Yes, a broken display
What was recorded?|The time and visible symptoms|A guaranteed diagnosis|An individual's blame
What was the purpose of the exercise?|Practise accurate technical English|Repair real equipment|Prove a network fault''',
'What does the reviewer ask the author to keep separate?|Assumptions and the event sequence|Two unrelated translations|Dates and names only',
'''C|We ___ the report when the application stopped.|were reading|readed;was reading|Ongoing background with plural subject.
C|The display ___ responding at nine.|stopped|was stop;did stopped|Completed event.
T|Complete: She ___ (write) a note when the call arrived.|was writing||Past continuous.
O|Собери: Мы просматривали записи, когда экран завис.|We were reviewing the records when the screen froze||Background then event.
T|Переведи: Связь восстановилась через две минуты.|The connection returned after two minutes|The connection was restored after two minutes|Completed event.
C|While they were discussing the issue, the manager ___.|arrived|was arrive;did arrived|Past simple for an event.''',
'''C|I ___ the log when the message appeared.|was checking|were checking;did checked|I + was + ing.
T|Complete: The system ___ (restart) at noon yesterday.|restarted||Finished event.
T|Переведи: Они составляли отчёт, когда началась встреча.|They were writing the report when the meeting started|They were preparing the report when the meeting started|Past continuous plus past simple.''',
'Describe a fictional interruption in chronological order.|Report what was happening before a fictional event.|Explain why a possible cause is not a confirmed fact.|Ask for one missing detail in an incident report.|Summarise a fictional event without assigning blame.',
'Write a 100-word fictional incident summary with observations and unknowns.|Rewrite a speculative statement as a clearly labelled hypothesis.|Write a follow-up question about a recorded event time.',
'We were reviewing the notes when the connection failed. We recorded the time, but the cause remained unknown.','Использовать два прошедших времени, отделить события от предположений, сохранить хронологию.','incident /ˈɪnsɪdənt/; observed /əbˈzɜːvd/; note first versus second syllable stress.','We were reviewing the records when the display stopped responding.')
lesson(140,'Comparing proposals fairly','Объективное сравнение предложений','Сравнить два предложения по одинаковым критериям и выразить обоснованную рекомендацию.','Comparatives, as...as, less','Короткие прилагательные обычно образуют сравнительную степень -er; длинные — more/less. As + adjective + as выражает равенство. Better/worse — неправильные формы. Than вводит сравнение.','The second proposal is less expensive than the first, but it is not as flexible.','Не используй more cheaper и не сравнивай разные показатели как один.',
'''a comparable estimate|сопоставимая оценка
a selection criterion|критерий выбора
a long-term cost|долгосрочная стоимость
a maintenance commitment|обязательство по обслуживанию
a delivery lead time|срок поставки
a flexibility requirement|требование к гибкости
a documented assumption|задокументированное предположение
a trade-off analysis|анализ компромиссов
a preferred proposal|предпочтительное предложение
a decision rationale|обоснование решения''',
'''The two offers should be compared on the same basis.|Два предложения следует сравнить на одинаковой основе.
The first option is cheaper in the short term.|Первый вариант дешевле в краткосрочной перспективе.
The second option is more flexible.|Второй вариант более гибкий.
The delivery time is not as important as reliability.|Срок поставки не так важен, как надёжность.
The total cost may be higher than expected.|Общая стоимость может оказаться выше ожидаемой.
We need to clarify the maintenance conditions.|Нам нужно уточнить условия обслуживания.
Both proposals have advantages and limitations.|У обоих предложений есть преимущества и ограничения.
This estimate is less detailed than the other one.|Эта оценка менее подробная, чем другая.
I prefer the option with clearer evidence.|Я предпочитаю вариант с более ясными доказательствами.
The recommendation depends on the agreed criteria.|Рекомендация зависит от согласованных критериев.''',
'''Buyer|Which proposal is more suitable for our project?|Какое предложение больше подходит нашему проекту?
Analyst|The first is cheaper initially, but the second includes support.|Первое изначально дешевле, но второе включает поддержку.
Buyer|Is the second as quick to deliver as the first?|Второе поставляется так же быстро, как первое?
Analyst|No, the second has a longer lead time.|Нет, у второго более долгий срок поставки.
Buyer|Which criterion matters most to the team?|Какой критерий важнее всего для команды?
Analyst|Long-term reliability is more important than a short delivery time.|Долгосрочная надёжность важнее короткого срока поставки.
Buyer|Then we need to verify the support conditions.|Тогда нам нужно проверить условия поддержки.
Analyst|Agreed. We should not choose before those conditions are clear.|Согласен. Не стоит выбирать до уточнения этих условий.''',
'''A small organisation receives two fictional proposals for a new service. The first has a lower initial price and a shorter delivery lead time. The second costs more at the beginning, but includes two years of support. The purchasing team wants to avoid choosing solely on the basis of the first number shown on a quotation. Instead, it prepares a comparison using the same criteria for both proposals: cost, delivery, support and flexibility.

The team discovers that some maintenance conditions are unclear. It cannot yet calculate the full long-term cost of either option. The analysts therefore mark the missing figures and ask the suppliers for comparable details. Their preliminary recommendation is to prefer the second proposal if the support conditions are confirmed, because reliability matters more than a slightly shorter delivery time. The recommendation is conditional, not a final purchasing decision.''',
'''What is cheaper initially?|The first proposal|The second proposal|Neither proposal
What does the second include?|Two years of support|Immediate delivery|A guaranteed lower total cost
Why is a final comparison not possible yet?|Maintenance conditions are unclear|Both proposals were withdrawn|The team has no criteria
What matters more to the team than a shorter delivery?|Reliability|The number of pages|The supplier's name''',
'What does the buyer want to verify?|Support conditions|The analyst’s name|A travel schedule',
'''C|Option A is ___ than option B.|cheaper|more cheaper;cheapest|Short comparative.
C|The second service is ___ flexible than the first.|more|most;muchest|More + long adjective.
T|Complete: The first offer is not ___ the second (equal degree).|as detailed as||As ... as.
O|Собери: Надёжность важнее скорости.|Reliability is more important than speed||More important than.
T|Переведи: Этот вариант лучше предыдущего.|This option is better than the previous one||Irregular comparative.
C|The estimate is ___ comprehensive than we expected.|less|least;lesser than|Less + adjective + than.''',
'''C|The new route is ___ than the old one.|shorter|more shorter;shortest|Comparative with than.
T|Complete: The alternative is not ___ the original (equal reliability).|as reliable as||Equality construction in negative form.
T|Переведи: Второй отчёт менее подробный, чем первый.|The second report is less detailed than the first|The second report is less detailed than the first one|Less + adjective + than.''',
'Compare two fictional proposals on cost and delivery.|Explain why the cheapest offer may not be the best.|Describe a missing piece of evidence.|Use an equality comparison to discuss two options.|Give a conditional recommendation and state its limitations.',
'Write a short comparison using four criteria and a conditional conclusion.|Draft questions for suppliers about missing information.|Write a recommendation that clearly separates cost, reliability and timing.',
'The second proposal is more expensive initially, but its support may be better. We should verify the conditions before making a decision.','Сравнить по одинаковым критериям, употребить сравнительные формы и сформулировать условный вывод.','comparison /kəmˈpærɪsən/; reliable /rɪˈlaɪəbəl/; practise stress and schwa.','The first offer is cheaper, but the second may be more reliable in the long term.')
if __name__=='__main__':
 (a.ROOT/'data/curriculum/month05-2.json').write_text(json.dumps(a.lessons,ensure_ascii=False,indent=2)+'\n')
