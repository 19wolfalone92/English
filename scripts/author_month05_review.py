#!/usr/bin/env python3
"""Final authored month-five routes; review tasks are training, not CEFR exams."""
import author_month05 as a
import json
a.lessons.clear();lesson=a.lesson
lesson(146,'Writing a professional request','Деловой запрос','Написать ясный деловой запрос с контекстом, желаемым действием и сроком.','Would like, could, would you mind','Would like + to-infinitive выражает вежливое желание. Could you + base form — просьба. Would you mind + -ing — вежливый вопрос о готовности выполнить действие.','I would like to request a copy. Would you mind sending it today?','Не пиши would you mind to send. После could не ставь to.',
'''a request recipient|адресат запроса
a response deadline|срок ответа
a supporting document|подтверждающий документ
a stated purpose|указанная цель
a formal salutation|официальное приветствие
a concise subject line|краткая тема письма
a requested action|запрашиваемое действие
a preferred format|предпочтительный формат
a courteous closing|вежливое завершение
a missing attachment|отсутствующее вложение''',
'''I would like to request the latest document.|Я хотел бы запросить последний документ.
Could you send it in PDF format?|Не могли бы вы отправить его в формате PDF?
Would you mind confirming the revision date?|Не могли бы вы подтвердить дату редакции?
We need the document for an internal review.|Нам нужен документ для внутренней проверки.
If possible, please reply by Thursday.|Если возможно, ответьте к четвергу.
Could you include the reference number?|Не могли бы вы указать справочный номер?
Please let me know if you need more information.|Сообщите, если вам нужны дополнительные сведения.
I would appreciate a brief confirmation.|Буду признателен за краткое подтверждение.
Thank you for your assistance with this request.|Благодарю за помощь с этим запросом.
I look forward to receiving your response.|Буду ждать вашего ответа.''',
'''Colleague|What do you need from the supplier?|Что тебе нужно от поставщика?
Writer|I would like to request the latest document.|Я хотел бы запросить последний документ.
Colleague|Can you explain why you need it?|Можешь объяснить, зачем он тебе нужен?
Writer|Yes, it is for an internal review next week.|Да, для внутренней проверки на следующей неделе.
Colleague|You could also specify the file format.|Можешь также указать формат файла.
Writer|Would you mind checking my draft before I send it?|Не мог бы ты проверить черновик перед отправкой?
Colleague|Certainly. Include a realistic response deadline.|Конечно. Укажи реалистичный срок ответа.
Writer|I will ask for a reply by Thursday, if possible.|Попрошу ответить к четвергу, если возможно.''',
'''A colleague is preparing for an internal review and needs the latest version of a fictional supplier document. His first email draft simply says that he needs the file quickly. A coworker points out that the recipient may not know which document is required or why the request is important. They revise the message to include a clear subject line, a short description of the document and its reference number. They also explain the purpose of the request.

The writer asks for a PDF copy and a confirmation of the revision date. He requests a reply by Thursday if possible, because the review is scheduled for the following week. He avoids claiming that the supplier has promised the date. Before sending the message, he checks that the requested action is clear and the tone is respectful. The recipient can now understand what is needed without asking several additional questions.''',
'''What was wrong with the first draft?|The request was too vague|It contained a correct reference number|It was too polite
Why does the writer need the document?|An internal review|A holiday booking|A job resignation
Which format does he request?|PDF|Audio only|A printed poster
Why does he say if possible?|The reply deadline is a request, not a confirmed promise|The document has already arrived|He wants no reply''',
'What does the coworker suggest specifying?|The file format|A personal password|A holiday destination',
'''C|I would like ___ a copy of the report.|to request|requesting;request|Would like + to-infinitive.
C|Could you ___ the document today?|send|to send;sending|Could + base form.
T|Complete: Would you mind ___ (check) the attachment?|checking||Mind + ing.
O|Собери: Я хотел бы запросить копию.|I would like to request a copy||Would like + to.
T|Переведи: Не могли бы вы подтвердить дату?|Could you confirm the date|Would you confirm the date|Modal + base form.
C|Would you mind ___ the file name?|confirming|to confirm;confirm|Mind + ing.''',
'''C|Could you ___ the revised schedule?|provide|to provide;providing|Base form after modal.
T|Complete: I would like ___ (receive) the update by Friday.|to receive||Would like + to.
T|Переведи: Не могли бы вы проверить номер документа?|Could you check the document number|Would you mind checking the document number|Two polite structures.''',
'Explain why a fictional request is necessary.|Ask politely for a file in a specific format.|Give a realistic requested deadline.|Respond to a request when you need more detail.|Read a short request aloud with appropriate politeness.',
'Write a formal email requesting a revised fictional document.|Rewrite a vague request into a clear one with purpose and deadline.|Draft a courteous reply when the requested date is not possible.',
'I would like to request the latest document for our internal review. Could you send a PDF copy by Thursday, if possible?','Написать запрос с понятным действием, сроком и целью, используя вежливые конструкции.','request /rɪˈkwest/; recipient /rɪˈsɪpiənt/; practise stress and linking.','Would you mind confirming the revision date before you send the document?')
lesson(147,'Negotiating a workable agreement','Поиск приемлемой договорённости','Предложить компромисс, проверить взаимное понимание и обозначить условия.','Second conditional and suggestions','If + Past Simple, would/could + base form выражает гипотетическую ситуацию. Для предложений пригодны What if + Past Simple и How about + -ing. Не путай возможный реальный план с гипотезой.','If we moved the meeting to Friday, we could include both reviewers.','В типичном second conditional не ставь would в if-части.',
'''a mutually acceptable option|взаимоприемлемый вариант
a compromise proposal|компромиссное предложение
a scheduling conflict|конфликт расписаний
an alternative arrangement|альтернативная договорённость
a negotiable condition|условие, допускающее обсуждение
a non-negotiable requirement|неподлежащее обсуждению требование
a meeting participant|участник встречи
a shared objective|общая цель
a tentative agreement|предварительная договорённость
a confirmed arrangement|подтверждённая договорённость''',
'''If we moved the meeting, both reviewers could attend.|Если бы мы перенесли встречу, оба проверяющих смогли бы участвовать.
How about reviewing the draft on Thursday?|Как насчёт проверки черновика в четверг?
What if we divided the task into two parts?|Что, если бы мы разделили задачу на две части?
The review itself is a non-negotiable requirement.|Сама проверка — обязательное требование.
I can be flexible about the meeting time.|Я могу быть гибким в отношении времени встречи.
We need an option that works for everyone.|Нам нужен вариант, подходящий всем.
Could we agree on the main conditions first?|Можем сначала согласовать основные условия?
This arrangement is tentative until everyone confirms.|Эта договорённость предварительная, пока все не подтвердят.
Let's make sure we share the same objective.|Давайте убедимся, что у нас общая цель.
I would prefer not to reduce the review time.|Я предпочёл бы не сокращать время проверки.''',
'''Mira|Friday is difficult because one reviewer is unavailable.|Пятница неудобна, потому что один проверяющий недоступен.
Leo|What if we moved the review to Thursday afternoon?|Что, если бы мы перенесли проверку на четверг днём?
Mira|That might work, but the draft would need to be ready earlier.|Это могло бы сработать, но черновик должен быть готов раньше.
Leo|If we prepared the first part today, we could finish tomorrow.|Если бы мы подготовили первую часть сегодня, смогли бы закончить завтра.
Mira|How about checking the draft in two shorter sessions?|Как насчёт проверки черновика за две более короткие встречи?
Leo|I would prefer a single review with both participants.|Я предпочёл бы одну проверку с обоими участниками.
Mira|Then let's ask everyone whether Thursday is possible.|Тогда спросим всех, возможен ли четверг.
Leo|Agreed, but the original date remains provisional until they reply.|Согласен, но исходная дата остаётся предварительной, пока они не ответят.''',
'''Two colleagues need to arrange a review of a fictional project report. Their original plan is to meet on Friday, but one reviewer is unavailable that day. Both colleagues agree that the content must be reviewed before it is sent outside the team. The meeting time itself is flexible, so they discuss alternatives rather than treating the first plan as fixed. One suggests moving the meeting to Thursday, which would require the draft to be ready earlier.

The other suggests dividing the review into two shorter sessions, but this might make it harder to discuss the same issues together. They compare the possible arrangements and decide to ask both reviewers whether Thursday is suitable. The agreement remains tentative until the replies arrive. Their negotiation succeeds because they distinguish a shared requirement from a flexible detail and avoid promising a date that nobody has confirmed.''',
'''What is the scheduling problem?|One reviewer is unavailable on Friday|The report has no author|The meeting has been cancelled permanently
Which requirement is not flexible?|Review before external distribution|Friday at exactly noon|Two separate meetings
What would Thursday require?|An earlier draft|No review|A new project
Why is the agreement tentative?|Reviewers have not replied yet|Both reviewers refused|The report is already published''',
'What does Leo prefer?|One review with both participants|No review|Two reviews without Mira',
'''C|If we ___ the meeting, both people could attend.|moved|would move;moving|Hypothetical if + past.
C|How about ___ the draft tomorrow?|reviewing|review;to review|How about + ing.
T|Complete: If I had more time, I ___ (would / check) the document again.|would check||Would + base.
O|Собери: Если бы мы начали раньше, смогли бы закончить сегодня.|If we started earlier we could finish today||Second conditional.
T|Переведи: Что, если бы мы изменили расписание?|What if we changed the schedule||Hypothetical suggestion.
C|If both reviewers were free, we ___ hold one meeting.|could|can to;will to|Hypothetical result.''',
'''C|If the room were larger, we ___ invite another participant.|could|could to;will to|Second conditional.
T|Complete: How about ___ (move) the review to Monday?|moving||How about + ing.
T|Переведи: Если бы у нас был ещё час, мы бы проверили таблицу.|If we had another hour we would check the table|If we had one more hour we would check the table|Hypothetical condition and result.''',
'Suggest a compromise for a fictional scheduling conflict.|State one flexible condition and one mandatory requirement.|Use a hypothetical condition to compare two meeting options.|Check whether a tentative agreement is confirmed.|Explain why both reviewers need to attend.',
'Write a negotiation summary with two possible options and conditions.|Compose an email proposing a compromise without presenting it as final.|Write a short fictional dialogue using second conditional and How about.',
'If we moved the meeting to Thursday, both reviewers could attend. We should confirm their availability before changing the schedule.','Предложить гипотетический вариант, отделить требования от пожеланий и уточнить статус договорённости.','compromise /ˈkɒmprəmaɪz/; negotiable /nɪˈɡəʊʃiəbəl/; stress practice.','If we moved the review to Thursday, we could include both reviewers.')
lesson(148,'Summarising key information','Краткое изложение главного','Передать существенную информацию своими словами и сохранить ограничения исходного сообщения.','Relative clauses and reference words','Who относится к людям, which — к предметам, that возможен в определительных придаточных. Where относится к месту. Не добавляй that в необязательное пояснительное придаточное с запятыми.','The document that contains the figures is still a draft.','Не дублируй местоимение внутри определительного придаточного: the file that it contains неверно.',
'''a key finding|главный вывод
a supporting detail|подтверждающая деталь
a source statement|исходное утверждение
a summary paragraph|абзац сводки
a relevant detail|релевантная деталь
a stated limitation|указанное ограничение
a main takeaway|главный итог
a paraphrased claim|перефразированное утверждение
a reference clause|уточняющее придаточное
a concise overview|краткий обзор''',
'''The report that contains the results is still provisional.|Отчёт, содержащий результаты, пока предварительный.
The colleague who prepared the draft is available today.|Коллега, подготовивший черновик, сегодня доступен.
We need the table that lists the dates.|Нам нужна таблица, в которой перечислены даты.
The paragraph should include the stated limitation.|Абзац должен включать указанное ограничение.
The main finding is supported by the recorded results.|Главный вывод подтверждается записанными результатами.
Please avoid adding facts that are not in the source.|Не добавляйте факты, которых нет в источнике.
I can summarise the report in three sentences.|Могу кратко изложить отчёт в трёх предложениях.
The room where we met is on the second floor.|Комната, где мы встречались, на втором этаже.
The new summary is shorter but preserves the meaning.|Новая сводка короче, но сохраняет смысл.
We should keep the qualification attached to the claim.|Следует сохранить оговорку, относящуюся к утверждению.''',
'''Trainer|Which detail must remain in your summary?|Какая деталь должна остаться в сводке?
Learner|The statement that the figures are provisional.|Утверждение о том, что цифры предварительные.
Trainer|Who prepared the source document?|Кто подготовил исходный документ?
Learner|The colleague who led the fictional review.|Коллега, который вёл вымышленную проверку.
Trainer|Can you combine those details in one sentence?|Можешь объединить эти детали в одном предложении?
Learner|The report that contains the figures is still provisional.|Отчёт, содержащий цифры, пока предварительный.
Trainer|Good. Have you added any new facts?|Хорошо. Ты добавил новые факты?
Learner|No, I have only shortened the source information.|Нет, я лишь сократил исходную информацию.''',
'''A learner receives a fictional report of six paragraphs and is asked to prepare a short overview for a colleague. The report contains a description of a completed review, several supporting details and an important limitation: the numerical figures are still provisional. Some details, such as the room in which the team met, are not necessary for the overview. The learner highlights the main finding and the limitation before writing anything.

In the first draft, the learner accidentally leaves out the word provisional. The trainer explains that this changes the meaning because readers may believe the figures are final. The learner revises the summary, using a relative clause to identify the relevant report and a second sentence to preserve the limitation. The final overview is shorter than the source, but it does not add unsupported facts or change the degree of certainty. This is the difference between summarising and inventing information.''',
'''Which limitation is essential?|The figures are provisional|The room has two doors|The trainer dislikes long reports
What mistake does the first draft make?|Omits the provisional status|Adds the word provisional twice|Includes too many dates
Why is the omission important?|It changes perceived certainty|It changes only font size|It makes the room unavailable
What should the final overview preserve?|The main finding and limitation|All minor details word for word|New unsupported conclusions''',
'What has the learner done to the source?|Shortened it without adding facts|Invented new results|Removed all limitations',
'''C|The colleague ___ prepared the notes is here.|who|where;which where|Who for a person.
C|The file ___ contains the dates is on the desk.|that|where;who|That for a defining clause about a thing.
T|Complete: The room ___ we met is upstairs.|where||Where for place.
O|Собери: Отчёт, содержащий цифры, пока предварительный.|The report that contains the figures is still provisional||No duplicated pronoun.
T|Переведи: Коллега, который написал сводку, доступен.|The colleague who wrote the summary is available|The colleague that wrote the summary is available|Defining relative clause.
C|The old report, ___ was revised yesterday, is in the archive.|which|that;where|Non-defining clause with which.''',
'''C|The person ___ approved the draft is absent.|who|where;which|Relative clause for person.
T|Complete: The document ___ contains the reference is missing. (relative pronoun)|that|which|Both defining forms valid.
T|Переведи: Комната, где мы встречались, занята.|The room where we met is occupied|The room where we met is busy|Where for location.''',
'Summarise a fictional source in three sentences.|Identify which source detail is essential and why.|Describe a document using a defining relative clause.|Explain how deleting a limitation changes meaning.|Retell the reading without adding new facts.',
'Write a 70-word overview preserving the provisional status of the source.|Combine three pairs of statements using relative clauses.|Rewrite a misleading summary so that it retains the source qualification.',
'The report that contains the figures is still provisional. The review is complete, but the final figures have not been approved.','Сократить текст без изменения фактов, степени уверенности и существенных ограничений.','summary /ˈsʌməri/; relative /ˈrelətɪv/; note first-syllable stress.','The report that contains the results is still provisional, so the limitation must remain in the summary.')
lesson(149,'Integrated work communication review','Комплексная практика общения на работе','Применить изученные конструкции к новому сценарию подготовки отчёта. Это тренировочная проверка, не независимый экзамен.','Conditional, passive, embedded question','Для условия: if + present, will + base. Для статуса объекта: has/have been + participle. Для уточнения: could you tell me + порядок утверждения. Выбирай конструкцию по смыслу, а не только по ключевым словам.','If approval arrives today, we will send the draft. Could you tell me whether it has been reviewed?','Не ставь will после if, не пропускай been в perfect passive и не используй инверсию внутри косвенного вопроса.',
'''an integrated review task|комплексное проверочное задание
a scenario constraint|ограничение сценария
a requested clarification|запрошенное уточнение
a pending review outcome|ожидаемый результат проверки
a status distinction|различие статусов
a conditional schedule|условный график
a verified observation|проверенное наблюдение
a communication objective|коммуникативная цель
a source qualification|оговорка источника
a self-review criterion|критерий самопроверки''',
'''Could you tell me whether the draft has been reviewed?|Не могли бы вы сказать, проверен ли черновик?
The introduction was changed, but approval is still pending.|Введение изменили, но утверждение ещё ожидается.
If the reviewer is available, we will schedule a meeting.|Если проверяющий доступен, назначим встречу.
The figures must not be described as final.|Цифры нельзя описывать как окончательные.
We do not have to print the training materials.|Нам не обязательно печатать учебные материалы.
The source says that the date is only an estimate.|В источнике сказано, что дата — лишь оценка.
Could you clarify which revision should be used?|Не могли бы вы уточнить, какую редакцию использовать?
I would like to record the agreed action.|Я хотел бы зафиксировать согласованное действие.
The summary should separate facts from suggestions.|Сводка должна отделять факты от предложений.
We can discuss an alternative if the plan changes.|Можем обсудить альтернативу, если план изменится.''',
'''Coordinator|Has the draft been reviewed yet?|Черновик уже проверили?
Author|Only the formatting has been checked.|Проверили только форматирование.
Coordinator|Could you tell me which section still needs work?|Можешь уточнить, какой раздел ещё требует работы?
Author|The conclusion needs a source for one figure.|Для одной цифры в заключении нужен источник.
Coordinator|If the source arrives today, we can finish the review tomorrow.|Если источник поступит сегодня, сможем завершить проверку завтра.
Author|Do we have to print a copy for the meeting?|Нужно распечатать копию к встрече?
Coordinator|No, a digital draft is enough, but do not describe it as approved.|Нет, электронного черновика достаточно, но не называй его утверждённым.
Author|Understood. I will send a provisional status update.|Понял. Отправлю предварительное обновление статуса.''',
'''In a fictional review exercise, a team is preparing a short report for an internal meeting. The report has already been checked for formatting, but one figure in the conclusion has no documented source. The coordinator asks the author to clarify which part of the report remains incomplete. The author explains that the figure is provisional and that a source has been requested from another colleague.

The team agrees to finish the content review the following day if the missing source arrives in time. A digital draft is sufficient for the meeting, so printing is not required. However, the document must not be described as approved until the content review is complete. The author prepares a short status message using the same distinctions. The purpose of the exercise is to combine clarification, conditional planning, passive structures and accurate reporting. The learner should not infer facts beyond the information provided in the scenario.''',
'''Which check has already occurred?|Formatting|Full final approval|Independent linguistic review
What remains missing?|A source for a figure|A printout|A meeting room
When can the content review finish the following day?|If the source arrives in time|Regardless of missing evidence|Only if a paper copy is printed
How should the draft be described?|Provisional|Approved|Rejected permanently''',
'Does the coordinator require a paper copy?|No, a digital draft is enough|Yes, every page|Only after approval',
'''C|Could you tell me where ___?|the draft is|is the draft;the draft does|Embedded statement order.
C|The report has ___ reviewed for formatting.|been|be;being yesterday|Perfect passive.
T|Complete: If the source ___ (arrive) today, we can proceed.|arrives||Present simple after if.
O|Собери: Нам не обязательно печатать черновик.|We do not have to print the draft||Absence of necessity.
T|Переведи: Цифры ещё не утверждены.|The figures have not been approved yet|The figures haven't been approved yet|Perfect passive.
C|The source is missing, ___ the conclusion is not final.|so|because of;despite|Consequence connector.''',
'''C|Could you tell me when ___? (next review)|the next review starts|does the next review start;starts the next review|Embedded order.
T|Complete: If the editor ___ (send) the revision tomorrow, we will check it.|sends||Conditional present.
T|Переведи: Вчера исправили две ссылки.|Two references were corrected yesterday||Past passive.''',
'Explain the difference between formatting review and final approval in the scenario.|Ask a polite question about the missing source.|Give a conditional plan for the next day.|State a prohibition and an optional action in the scenario.|Summarise the scenario without claiming approval.',
'Write a provisional status update using at least one passive and one conditional.|Write a clarification email about the missing source and deadline.|Write a self-review identifying which grammar structures you used and why.',
'Only the formatting has been checked. If the source arrives today, we can complete the review tomorrow. Could you confirm the source reference?','Применить условные конструкции, пассив и вежливые вопросы в новом тренировочном сценарии; сохранить факты.','review /rɪˈvjuː/; source /sɔːs/; practise linking in has been reviewed.','The draft has been checked for formatting, but it must not be described as approved.')
lesson(150,'Month five transfer and reflection','Перенос навыков и итоги пятого месяца','Решить новую рабочую коммуникативную задачу и оценить пробелы. Это учебная практика, а не независимый экзамен CEFR.','Review: tense, modality, reporting','Past Simple — завершённый момент; Present Perfect — связь с настоящим; модальные глаголы показывают степень необходимости; reported speech передаёт чужие слова. Сохраняй источник, отрицание и степень уверенности.','The reviewer said that the figures were provisional. We have received feedback, but we have not approved the report.','Не превращай чужую оценку в подтверждённый факт и не смешивай must not с do not have to.',
'''a learning reflection|анализ собственного обучения
a transfer scenario|сценарий переноса навыков
a demonstrated skill|продемонстрированный навык
a recurring error|повторяющаяся ошибка
a revision target|цель доработки
a performance criterion|критерий выполнения
a follow-up exercise|последующее упражнение
a study priority|учебный приоритет
a communication constraint|коммуникативное ограничение
a learning evidence record|запись доказательств обучения''',
'''I have completed the practice tasks for this month.|Я завершил практические задания этого месяца.
I still need to improve my use of indirect questions.|Мне ещё нужно улучшить использование косвенных вопросов.
The trainer said that the result was provisional.|Преподаватель сказал, что результат предварительный.
We reviewed the first draft on Monday.|Мы проверили первый черновик в понедельник.
We have not confirmed the final date yet.|Мы ещё не подтвердили окончательную дату.
I can explain my decision using the stated criteria.|Могу объяснить своё решение с помощью указанных критериев.
I should practise the structures that caused difficulty.|Мне стоит практиковать конструкции, вызвавшие затруднения.
We must not invent details that were not supplied.|Нельзя выдумывать детали, которых не предоставили.
The next practice session will focus on my recurring errors.|Следующая практика будет посвящена моим повторяющимся ошибкам.
Completing a lesson does not prove mastery of the level.|Завершение урока не доказывает освоение уровня.''',
'''Trainer|What did you practise during this month?|Что ты практиковал в этом месяце?
Learner|I practised requests, conditionals and reporting.|Я практиковал запросы, условные конструкции и изложение информации.
Trainer|Have you identified a recurring error?|Ты выявил повторяющуюся ошибку?
Learner|Yes, I sometimes use direct word order incorrectly in indirect questions.|Да, иногда неправильно использую порядок слов прямого вопроса в косвенном.
Trainer|What should you do next?|Что тебе следует делать дальше?
Learner|I should practise clarification requests in new situations.|Мне стоит практиковать уточняющие запросы в новых ситуациях.
Trainer|Does finishing these lessons prove your B1 level?|Завершение этих занятий доказывает твой уровень B1?
Learner|No. I need independent evidence of my language skills.|Нет. Мне нужны независимые доказательства языковых навыков.''',
'''At the end of a month of work-related English practice, a learner receives a new fictional task. A colleague has sent a short report that was reviewed on Monday, but the figures have not been approved. The colleague asks whether the report can be sent to a client on Friday. The learner must write a response that explains the current status, asks for a missing piece of information and proposes a conditional plan without inventing a confirmed date.

After completing the response, the learner checks it against several separate criteria: clarity of the request, accurate tense, appropriate modality and preservation of the source information. The learner notices that an indirect question uses the wrong word order and rewrites it. This reflection identifies a specific target for the next practice session. The exercise is useful evidence of practice, but it does not establish an independent B1 qualification. A separate assessment of listening, speaking, reading and writing would still be needed.''',
'''What is the status of the figures?|Not approved|Approved by the client|Removed from the report
What must the response include?|Status, clarification and a conditional plan|A guaranteed date without evidence|An invented reason for delay
Which recurring error does the learner notice?|Word order in an indirect question|The spelling of a name only|The absence of a picture
Does this practice establish independent B1 qualification?|No|Yes, automatically|Only if the learner prints the answer''',
'What does the learner plan to practise next?|Clarification requests in new situations|Only copying known words|No further practice',
'''C|The reviewer said that the figures ___ provisional.|were|was;are yesterday|Reported statement, plural were.
C|We ___ the report on Monday.|reviewed|have reviewed;has reviewed|Finished past time.
T|Complete: We have not received approval ___.|yet||Present perfect negative.
O|Собери: Не могли бы вы уточнить, когда начнётся проверка?|Could you tell me when the review starts?||Indirect question order.
T|Переведи: Нам нельзя выдавать оценки за факты.|We must not present estimates as facts|We mustn't present estimates as facts|Prohibition.
C|If the figures are approved tomorrow, we ___ send the summary.|can|would to;will can|Real condition plus modal.''',
'''C|Yesterday the coordinator ___ the revised plan.|confirmed|has confirmed;have confirmed|Past simple with yesterday.
T|Complete: The manager said that the date ___ (be) still provisional. Use past tense.|was||Reported singular past.
T|Переведи: Мы ещё не получили окончательный отчёт.|We have not received the final report yet|We haven't received the final report yet|Present perfect with yet.''',
'Give a two-minute fictional status report using the information in the reading.|Explain one recurring grammar error and correct your own example.|Ask for a missing document without claiming a confirmed deadline.|Describe a conditional plan for Friday in the scenario.|Reflect on which speaking skill still needs independent assessment.',
'Write a 100-word response to the fictional colleague with status, clarification and a conditional plan.|Write a personal study reflection naming two strengths and two specific practice targets.|Write a second version of the response using reported speech without changing the source facts.',
'The reviewer said that the figures were provisional. If we receive approval by Thursday, we can send the report on Friday. Could you tell me when the decision is expected?','Составить связный ответ в новом сценарии, сохранить смысл, выделить конкретные ошибки для повторения; не выдавать практику за экзамен.','reflection /rɪˈflekʃən/; evidence /ˈevɪdəns/; stress and phrase rhythm.','We have received the feedback, but we have not confirmed the final date yet.')
if __name__=='__main__':
 (a.ROOT/'data/curriculum/month05-4.json').write_text(json.dumps(a.lessons,ensure_ascii=False,indent=2)+'\n')
