#!/usr/bin/env python3
"""Authored days 91, 101–104. No generated prose; helper only serializes lesson fields."""
import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
def rows(s):return [list(map(str.strip,x.split('|'))) for x in s.strip().splitlines()]
def q(s):
 a=s.split('|');return [a[0],a[1:-1],int(a[-1])]
def C(p,a,i,w):return ['choice',p,a.split('|'),i,w]
def T(p,a,w):return ['type',p,a.split('|'),w]
def O(p,a,w):return ['order',p,a.split()[::-1],a,w]
lessons=[]
def lesson(day,title,ru,goal,grammar,rule,pattern,example,pitfall,words,phrases,dialogue,reading,questions,listening,exercises,checks,speaking,writing,model,competency,pronunciation,dictation):
 p=dict(id=f'mission-v2-{day:03d}',day=day,level='A2',title=title,ru=ru,goal=goal,version=1,profile='extended-v1',quality='authored-not-independently-reviewed',grammar=dict(title=grammar,rule=rule,pattern=pattern,example=example,pitfall=pitfall,exercises=exercises),words=rows(words),phrases=rows(phrases),dialogue=rows(dialogue),reading=dict(title=title,paragraphs=reading.split('\n\n'),questions=[q(x) for x in questions.strip().splitlines()]),listening=q(listening),speaking=speaking.split('|'),writing=writing.split('|'),model=model,competency=dict(prerequisites='Предыдущие занятия A2; базовые вопросы и формы глагола.',canDo=goal,successCriteria=competency,cefr='A2-not-independently-calibrated',reviewDays=[1,3,7]),pronunciation=pronunciation,dictation_script=dictation)
 # Final assessment UI supports choice and typed responses; convert authored order prompts
 # into typed whole-sentence answers rather than presenting an unsupported ordering widget.
 checks=[['type',e[1],[e[3]],e[4]] if e[0]=='order' else e for e in checks]
 # Rotate choice ordering deterministically, avoiding answer-position bias in authored quizzes.
 questions_all=p['reading']['questions']+[p['listening']]
 for i,item in enumerate(questions_all):
  options,correct=item[1],item[2];shift=(day+i)%len(options);item[1]=options[shift:]+options[:shift];item[2]=(correct-shift)%len(options)
 for i,item in enumerate([e for e in exercises+checks if e[0]=='choice']):
  options,correct=item[2],item[3];shift=(day+i+1)%len(options);item[2]=options[shift:]+options[:shift];item[3]=(correct-shift)%len(options)
 lessons.append(dict(pack=p,checks=checks))
lesson(91,'Returning a library book','Возврат книги в библиотеку','Объяснить задержку, уточнить продление и получить подтверждение возврата.','Past Simple vs Present Perfect','Past Simple с определённым прошедшим временем: I returned it yesterday. Present Perfect — связь с настоящим: I have returned it, so it is no longer on my account. Вопрос о конкретном времени: When did you return it?','I returned it on Monday. / I have renewed it.','I have renewed the loan online.','Не сочетай завершённое yesterday с have renewed в простом сообщении.',
'''a library loan|библиотечная выдача
an overdue notice|напоминание о просрочке
a book return slot|приёмник для возврата книг
a loan period|срок пользования книгой
a renewal request|запрос на продление
a borrowing limit|лимит выдачи
a library account|личный кабинет библиотеки
a due-date slip|листок со сроком возврата
a returned volume|возвращённый том
an account correction|исправление записи в аккаунте''',
'''My account still shows the book as borrowed.|В моём аккаунте книга всё ещё числится выданной.
I returned the novel on Monday morning.|Я вернул роман в понедельник утром.
Have you received the book yet?|Вы уже получили книгу?
Could you check the return record?|Не могли бы вы проверить запись о возврате?
The original due date was last Friday.|Первоначальный срок возврата был в прошлую пятницу.
Can I renew the other book online?|Можно продлить другую книгу онлайн?
I've already sent a renewal request.|Я уже отправил запрос на продление.
Please keep this receipt for your records.|Пожалуйста, сохраните эту квитанцию.
The book is no longer on my account.|Книга больше не числится в моём аккаунте.
Thanks for correcting the mistake.|Спасибо, что исправили ошибку.''',
'''Reader|My account says that I still have this novel.|В моём аккаунте сказано, что роман всё ещё у меня.
Librarian|When did you return it?|Когда вы его вернули?
Reader|I put it in the return slot on Monday morning.|Я положил его в приёмник в понедельник утром.
Librarian|I'll check the recent returns.|Я проверю недавние возвраты.
Reader|Have you found the novel?|Вы нашли роман?
Librarian|Yes, it was on the sorting shelf. I've corrected the record.|Да, он был на полке сортировки. Я исправила запись.
Reader|Can I renew the history book online?|Могу я продлить книгу по истории онлайн?
Librarian|Yes. It is not reserved by another reader.|Да. Другой читатель её не забронировал.''',
'''A reader called Alex checks his library account before leaving for work. He has borrowed two books, but one of them is still listed even though he returned it on Monday. He remembers using the return slot because the main desk was closed. He has a photograph of the receipt but does not know whether the library needs it. At lunchtime he visits the desk and explains the situation in a calm way.

The librarian looks at the recent returns and finds the missing novel on a sorting shelf. She corrects the record and prints a confirmation for Alex. He then asks about renewing a history book because he has not finished reading it. Nobody else has reserved that book, so he can renew it online. Alex writes down the new due date and thanks the librarian for her help.''',
'''Why does Alex visit the library?|A returned book is still listed|He wants to buy a novel|He lost his library card|0
Why did he use the slot?|The main desk was closed|He wanted a new account|He did not have a book|0
Where was the novel?|On a sorting shelf|At Alex's office|In a bus|0
Why can the history book be renewed?|No other reader has reserved it|It is a new book|The library is closing|0''',
'What has the librarian corrected?|The borrowing record|The opening hours|The history book|0',
[C('Alex ___ the novel on Monday.','returned|has returned|returns',0,'Monday is a definite past time.'),T('Complete the present result: She has ___ (correct) the record.','corrected','Have/has + past participle.'),O('Спроси: Когда ты вернул этот роман?','When did you return this novel','Did + base verb.'),C('The book is gone now. I ___ it already.','have returned|return yesterday|am return',0,'Present result.'),T('Complete: We have not ___ (finish) the history book.','finished','Past participle.'),O('Скажи: Я продлил книгу вчера.','I renewed the book yesterday','Definite past time.')],
[C('The librarian ___ the email at eight yesterday.','answered|has answered|answer',0,'Definite past time.'),T('Complete: Have you ___ (receive) the confirmation yet?','received','Present Perfect question.'),T('Спроси: Когда ты проверил аккаунт?','When did you check the account','Past Simple question.')],
'Explain a problem with an online borrowing record.|Ask a librarian to verify a returned book.|Describe what you did on a particular date.|Ask whether a second book can be renewed.|Summarise the result using Present Perfect.',
'Write a polite enquiry about an incorrect borrowing record.|Write a timeline of a delayed return.|Write a thank-you message after a record is corrected.',
'I returned the novel on Monday morning, but my account still lists it. Could you check the return record? I have kept the receipt.','Различить определённое прошлое и текущий результат, вежливо запросить исправление.','returned /rɪˈtɜːnd/; renewed /rɪˈnjuːd/ (UK); record as noun /ˈrekɔːd/.','I returned the novel on Monday morning. The librarian has corrected my account.')
lesson(101,'Rescheduling a dental check-up','Перенос осмотра у стоматолога','Отменить запись, предложить другое время и подтвердить новую запись.','Polite requests: could / would','Could you + base verb — вежливая просьба. Would it be possible to + base verb — осторожный запрос возможности. Would rather + base verb выражает предпочтение.','Could you move the appointment? / Would it be possible to come later?','Could you offer a different time?','После could не нужно to.',
'''a dental check-up|профилактический осмотр у стоматолога
a cancellation slot|освободившееся время записи
a reminder text|сообщение-напоминание
a booking reference|номер записи
a morning opening|свободное время утром
a reception desk|стойка регистратуры
a rescheduling fee|плата за перенос записи
a confirmation message|сообщение с подтверждением
a working-hours conflict|конфликт с рабочим временем
a scheduled visit|запланированный визит''',
'''I need to move my appointment to another day.|Мне нужно перенести запись на другой день.
Would it be possible to come on Thursday?|Можно было бы прийти в четверг?
Could you offer me an early appointment?|Не могли бы вы предложить мне раннее время?
I'm afraid I cannot make the original time.|Боюсь, я не смогу прийти в первоначальное время.
Is there a cancellation fee?|Есть плата за отмену?
I'd rather come before work.|Я предпочёл бы прийти до работы.
Please confirm the new time by text.|Пожалуйста, подтвердите новое время сообщением.
Can you keep the same booking reference?|Можно сохранить тот же номер записи?
I'll be there ten minutes early.|Я приду на десять минут раньше.
Thank you for fitting me in.|Спасибо, что нашли для меня время.''',
'''Patient|I'm calling about my dental check-up on Tuesday.|Я звоню по поводу осмотра во вторник.
Receptionist|Would you like to cancel it?|Вы хотите отменить его?
Patient|Could you move it to Thursday instead?|Не могли бы вы перенести его на четверг?
Receptionist|We have a free slot at eight fifteen.|У нас есть свободное время в восемь пятнадцать.
Patient|That would be ideal. Is there a fee?|Это было бы идеально. Есть плата?
Receptionist|No, because you gave us enough notice.|Нет, потому что вы предупредили заранее.
Patient|Could you send me a confirmation message?|Не могли бы вы прислать подтверждение?
Receptionist|Certainly. Your booking reference will stay the same.|Конечно. Номер вашей записи останется прежним.''',
'''Nina has a routine dental check-up on Tuesday afternoon. Her employer changes the work schedule at short notice, and she realises that she cannot leave the office at the original time. Rather than miss the appointment, she calls the reception desk. She has the booking reference ready and explains that she would prefer an appointment before work. The receptionist checks the available times and finds a cancellation slot on Thursday at eight fifteen.

Nina asks whether changing the appointment costs anything. The receptionist explains the clinic's policy and confirms that there is no fee in this situation because Nina called early enough. Nina accepts the new time and asks for a confirmation text so she can update her calendar. When it arrives, she checks the date, time and booking reference. She sets a reminder and plans to arrive ten minutes early.''',
'''Why does Nina need a new appointment?|Her work schedule changed|She moved to another city|The dentist is ill|0
What time is available?|Thursday at eight fifteen|Tuesday at nine|Friday at noon|0
Why is there no fee?|She gave enough notice|She is a new patient|The clinic is closed|0
What does she check in the message?|Date, time and reference|The dentist's home address|The price of medicine|0''',
'What stays the same after the change?|The booking reference|The appointment day|The working schedule|0',
[C('Could you ___ my appointment?','move|to move|moving',0,'Could + base.'),T('Complete: Would it be possible ___ come earlier?','to','Possible + to-infinitive.'),O('Спроси вежливо, можно ли прийти завтра.','Could I come tomorrow','Could + subject + base.'),C('I would rather ___ before work.','come|to come|coming',0,'Rather + base.'),T('Complete: Could you ___ (send) a reminder?','send','No to after could.'),O('Попроси подтвердить новое время.','Could you confirm the new time','Polite request.')],
[C('Would it be possible ___ the date?','to change|changing|change',0,'Possible + to-infinitive.'),T('Complete: I would rather ___ (wait) until Friday.','wait','Rather + base verb.'),T('Попроси прислать номер записи.','Could you send me the booking reference','Could + base.')],
'Explain a scheduling conflict without giving unnecessary personal details.|Offer two suitable appointment times.|Ask about a rescheduling fee.|Confirm a new appointment aloud.|Leave a short voicemail for reception.',
'Write a polite cancellation request with an alternative date.|Write a confirmation message as a receptionist.|Write a calendar reminder in English.',
'Could you move my appointment to Thursday morning? I cannot make the original time. Please send me a confirmation.','Уверенно перенести запись и подтвердить три ключевые детали.','appointment /əˈpɔɪntmənt/; possible /ˈpɒsəbəl/ UK; reference /ˈrefərəns/.','Could you move my appointment? Thursday at eight fifteen would be ideal.')
lesson(102,'A noisy flat upstairs','Шум в квартире этажом выше','Вежливо обсудить бытовой шум и договориться о приемлемом времени.','Could / would mind','Would you mind + -ing — просьба: Would you mind turning it down? Could you + base verb — прямее. Ответ No, not at all означает согласие выполнить просьбу.','Would you mind keeping the noise down?','Could you move the speaker away from the wall?','После mind не употребляй to turn в этой конструкции.',
'''an upstairs neighbour|сосед сверху
a shared wall|общая стена
a late-night gathering|поздняя вечерняя встреча
a noise complaint|жалоба на шум
quiet hours|часы тишины
a reasonable compromise|разумный компромисс
a workday morning|утро рабочего дня
a bass speaker|басовая колонка
an apology note|записка с извинением
a follow-up conversation|повторный разговор''',
'''Would you mind turning the music down a little?|Не могли бы вы сделать музыку немного тише?
The sound carries through our ceiling.|Звук проходит через наш потолок.
I have an early shift tomorrow.|У меня завтра ранняя смена.
I'm not asking you to stop the party.|Я не прошу вас прекращать вечеринку.
Could you move the speaker away from the floor?|Не могли бы вы убрать колонку с пола?
We didn't realise it was so loud downstairs.|Мы не поняли, что внизу так громко.
Let's agree on a reasonable time.|Давайте договоримся о разумном времени.
Would eleven o'clock work for you?|Вам подойдёт одиннадцать часов?
No problem; we'll keep it quieter.|Без проблем, будем вести себя тише.
Thanks for understanding my situation.|Спасибо за понимание моей ситуации.''',
'''Neighbour|Sorry to interrupt. Would you mind turning the music down?|Извините, что прерываю. Не могли бы вы сделать музыку тише?
Host|Oh, can you hear it downstairs?|О, вы слышите её внизу?
Neighbour|Yes, especially the bass. I have an early shift.|Да, особенно бас. У меня ранняя смена.
Host|I'm sorry. We didn't realise.|Извините. Мы не знали.
Neighbour|Could you move the speaker away from the floor?|Не могли бы вы убрать колонку с пола?
Host|Of course. We'll also lower the volume.|Конечно. Мы также уменьшим громкость.
Neighbour|Thank you. I hope you have a good evening.|Спасибо. Хорошего вам вечера.
Host|Thanks for speaking to us directly.|Спасибо, что поговорили с нами напрямую.''',
'''Leo lives in a flat below a family that is having a small birthday gathering. At first, he can hear only occasional footsteps, but later the music becomes much louder. He has to get up early for work and cannot fall asleep. Instead of sending an angry message, he walks upstairs and explains the problem politely. He says that the bass is particularly noticeable through the ceiling and that he is not asking the family to end the celebration.

The host is surprised because the volume seems moderate inside their flat. She apologises and moves the speaker away from the floor. She also agrees to lower the music before eleven. Leo thanks her and returns home. The following morning, they meet near the entrance and confirm that the adjustment helped. Both neighbours prefer this calm conversation to an argument.''',
'''Why does Leo speak to the host?|He cannot sleep before work|He wants to join the party|He lost his keys|0
What is especially noticeable?|The bass|The television screen|The smell of food|0
What does the host do?|Moves the speaker and lowers the volume|Cancels the gathering|Calls another neighbour|0
How do they finish the situation?|They confirm the adjustment helped|They argue next morning|They never speak again|0''',
'What does the host promise in the dialogue?|Lower the volume|Buy a new flat|Stop working tomorrow|0',
[C('Would you mind ___ the door quietly?','closing|to close|close',0,'Mind + -ing.'),T('Complete: Could you ___ (lower) the volume?','lower','Could + base.'),O('Попроси говорить тише с would you mind.','Would you mind speaking more quietly','Mind + gerund.'),C('Which answer accepts the request?','No, not at all.|Yes, I mind.|No, never ask me.',0,'No, not at all = I do not mind.'),T('Complete: Would you mind ___ (move) the chair?','moving','Gerund.'),O('Попроси закрыть окно вежливо.','Could you close the window','Could + base.')],
[C('Would you mind ___ a moment?','waiting|to wait|wait',0,'Mind + gerund.'),T('Complete: Could you ___ (keep) the door closed?','keep','Base verb.'),T('Попроси уменьшить громкость телевизора.','Would you mind turning down the television','Mind + -ing.')],
'Explain a noise problem using a calm opening.|Make two polite requests with different structures.|Offer a compromise about time.|Respond to a neighbour who apologises.|Summarise the agreement the next morning.',
'Write a polite message about a noisy evening.|Write a short apology with a practical change.|Write a neutral note confirming an agreement.',
'Would you mind lowering the music after eleven? I have an early shift tomorrow, and the sound carries into my flat.','Сформулировать просьбу без обвинений и подтвердить компромисс.','noise /nɔɪz/; neighbour /ˈneɪbə/ UK; quiet /ˈkwaɪət/.','Would you mind turning the music down? I have an early shift tomorrow.')
lesson(103,'Requesting an internet service visit','Вызов мастера интернет-провайдера','Описать наблюдаемую проблему, уточнить окно визита и стоимость.','Since / for with Present Perfect','Since обозначает начало периода (since Tuesday), for — длительность (for two days). Present Perfect или Present Perfect Continuous связывает период с настоящим. Past Simple подходит для завершённого периода.','The connection has been unstable since Tuesday. / It has failed several times today.','We have had this problem for three days.','Не используй since three days.',
'''an intermittent connection|периодически пропадающее соединение
a service ticket|заявка в поддержку
a router indicator|индикатор маршрутизатора
a service outage|перерыв в предоставлении услуги
a technician visit|визит мастера
a call-out charge|плата за выезд
a time window|временной интервал
a connection log|журнал соединения
a customer number|номер клиента
a confirmed appointment|подтверждённая запись''',
'''The connection has been unstable since Tuesday.|Соединение нестабильно со вторника.
It has stopped working several times today.|Оно переставало работать несколько раз сегодня.
The indicator changes from green to red.|Индикатор меняется с зелёного на красный.
We have had the same problem for three days.|У нас одна и та же проблема уже три дня.
Can you check whether there is an outage?|Можете проверить, есть ли сбой в сети?
I have recorded the times of the failures.|Я записал время сбоев.
What is the earliest available time window?|Какой ближайший доступный интервал времени?
Will there be a call-out charge?|Будет ли плата за выезд?
Please confirm the visit by email.|Пожалуйста, подтвердите визит электронной почтой.
I'll keep the service ticket number.|Я сохраню номер заявки.''',
'''Customer|Our connection has been unstable since Tuesday.|Наше соединение нестабильно со вторника.
Support|Does it affect all your devices?|Это касается всех ваших устройств?
Customer|Yes. I've noted the times of the failures.|Да. Я отметил время сбоев.
Support|There is no general outage on your street.|Общего сбоя на вашей улице нет.
Customer|Could you arrange a technician visit?|Не могли бы вы организовать визит мастера?
Support|The earliest window is tomorrow between two and four.|Ближайшее время — завтра между двумя и четырьмя.
Customer|Will there be a call-out charge?|Будет ли плата за выезд?
Support|I'll send the conditions and ticket number by email.|Я отправлю условия и номер заявки по электронной почте.''',
'''Rita works from home twice a week. Since Tuesday, her internet connection has been unreliable, and the problem has interrupted several online meetings. She does not try to guess the technical cause. Instead, she writes down the times when the connection stops and checks whether the same problem occurs on both her laptop and phone. On Thursday morning, she calls her provider with her customer number and a short description of the symptoms.

The support agent checks for a general outage and tells Rita that no street-wide problem has been reported. He offers a technician visit for the following afternoon between two and four. Rita asks about possible charges and requests the written conditions before agreeing to any paid work. She receives a service ticket number and confirmation by email. She keeps the notes so the technician can understand the history of the problem.''',
'''When did the problem begin?|Tuesday|Friday|Sunday|0
What does Rita record?|Times of interruptions|Names of her colleagues|Prices of laptops|0
What did support check?|A general outage|Her home rent|Her phone contacts|0
What does Rita request before paid work?|Written conditions|A new password|A different provider|0''',
'When is the proposed visit?|Tomorrow between two and four|Tonight at midnight|Next week in the morning|0',
[C('The connection has failed ___ Monday.','since|for|during three days',0,'Since + starting point.'),T('Complete: We have had the issue ___ a week.','for','For + duration.'),O('Скажи: Индикатор был красным с утра.','The indicator has been red since morning','Present Perfect + since.'),C('We ___ a different provider last year.','used|have used since|using',0,'Completed past period.'),T('Complete: I have ___ (record) the failures.','recorded','Past participle.'),O('Скажи: Мы ждём уже два часа.','We have been waiting for two hours','For + duration.')],
[C('He has worked remotely ___ 2022.','since|for|in last',0,'Since + starting date.'),T('Complete: The ticket has been open ___ five days.','for','For + period.'),T('Скажи: Я записал время сбоя вчера.','I recorded the time of the failure yesterday','Past Simple with yesterday.')],
'Describe a recurring problem without guessing its cause.|Explain how long it has occurred using for and since.|Ask whether the issue affects the whole area.|Confirm the proposed visit window and charges.|Give a concise symptom history to a technician.',
'Write a service request with time and symptoms.|Write a short chronological incident log.|Write an email confirming a visit and asking for cost conditions.',
'The connection has been unreliable since Tuesday. It affects both my laptop and phone. I have recorded the times. Could you arrange a visit?','Описать начало, длительность и наблюдаемые симптомы, договориться о визите.','intermittent /ˌɪntəˈmɪtənt/; outage /ˈaʊtɪdʒ/; since /sɪns/.','The connection has been unreliable since Tuesday. We have had the same problem for three days.')
lesson(104,'Organising a shared household budget','Совместный бытовой бюджет','Сравнить расходы, предложить справедливое распределение и согласовать лимит.','Quantifiers: much / many / a little / a few','Many и a few употребляются с исчисляемыми существительными во множественном числе; much и a little — с неисчисляемыми. A lot of подходит для обоих типов. A few означает некоторое число, few — мало.','a few bills / a little money / how much rent','We have a few extra expenses this month.','Не говори many money.',
'''a shared household budget|общий домашний бюджет
a monthly expense|ежемесячный расход
a utility bill|счёт за коммунальные услуги
a spending limit|лимит расходов
a payment deadline|срок оплаты
a grocery receipt|чек за продукты
a small reserve|небольшой резерв
a fixed contribution|фиксированный взнос
an unexpected expense|непредвиденный расход
a budget review|пересмотр бюджета''',
'''How much money should we set aside?|Сколько денег нам стоит отложить?
How many bills are due this week?|Сколько счетов нужно оплатить на этой неделе?
We need a little money for unexpected expenses.|Нам нужны небольшие деньги на непредвиденные расходы.
There are a few extra items on the list.|В списке есть несколько дополнительных позиций.
Let's agree on a spending limit.|Давайте согласуем лимит расходов.
I'll keep all the grocery receipts.|Я сохраню все чеки за продукты.
We can review the budget at the end of the month.|Мы можем пересмотреть бюджет в конце месяца.
Could we split this cost equally?|Можно разделить этот расход поровну?
There is not much room in the budget.|В бюджете немного свободных средств.
That seems fair to both of us.|Это кажется справедливым для нас обоих.''',
'''Alex|How many bills are due this week?|Сколько счетов нужно оплатить на этой неделе?
Mila|Three: rent, electricity and internet.|Три: аренда, электричество и интернет.
Alex|How much should we keep for groceries?|Сколько нам оставить на продукты?
Mila|Let's look at last month's receipts first.|Давай сначала посмотрим чеки за прошлый месяц.
Alex|We also need a little money for unexpected costs.|Нам также нужны небольшие деньги на неожиданные расходы.
Mila|Agreed. Could we set a fixed contribution each?|Согласна. Может, установим фиксированный взнос для каждого?
Alex|Yes, and review it at the end of the month.|Да, и пересмотрим его в конце месяца.
Mila|Good. We'll write down what we both agreed to.|Хорошо. Запишем то, о чём договорились.''',
'''Two flatmates decide to organise their shared household expenses more clearly. In the previous month, they paid several bills at different times and sometimes forgot who had bought the groceries. They sit down on a Sunday evening with their receipts and a simple notebook. They list the rent, electricity, internet and food expenses. One flatmate suggests setting aside a little money for small unexpected costs, while the other asks how many bills are due before the next payday.

They agree on a fixed contribution for shared expenses and keep personal purchases separate. They also agree not to make large shared purchases without discussing them first. At the end of the month, they will compare the actual expenses with their plan. If the arrangement is not fair or practical, they will change it together. The notebook is a record of the agreement, not a way to control each other's personal spending.''',
'''Why do the flatmates make a plan?|They sometimes forget who paid|They want to move immediately|They dislike notebooks|0
What do they list?|Shared household expenses|Private messages|Work passwords|0
What stays separate?|Personal purchases|The rent|The electricity bill|0
What will they do at month end?|Compare actual costs with the plan|Throw away receipts|Cancel the internet|0''',
'What do they agree to review?|The fixed contribution|The work schedule|The address|0',
[C('How ___ money is left?','much|many|few',0,'Money is uncountable.'),T('Complete: We have a ___ (few/little) receipts.','few','Receipts are countable.'),O('Спроси: Сколько счетов нужно оплатить?','How many bills are due','Bills are plural.'),C('We need ___ time to check the list.','a little|a few|many',0,'Time is uncountable.'),T('Complete: There are not ___ items left. Use many.','many','Countable items.'),O('Скажи: У нас осталось немного денег.','We have a little money left','A little + uncountable noun.')],
[C('How ___ envelopes do we need?','many|much|little',0,'Envelopes are countable.'),T('Complete: We need a ___ (few/little) help.','little','Help is uncountable.'),T('Спроси: Сколько времени у нас есть?','How much time do we have','Time is uncountable.')],
'Ask about the number of bills and the amount of money.|Suggest a fair shared contribution.|Explain why receipts matter.|Discuss an unexpected expense politely.|Confirm how you will review a shared budget.',
'Write a short shared expense agreement in plain English.|Write a request to review a household bill.|Write a summary of fictional monthly expenses.',
'How much money should we set aside for bills? We have a few extra expenses, so let\'s agree on a limit and review it next month.','Различать количественные слова и вести нейтральное обсуждение общих расходов.','budget /ˈbʌdʒɪt/; expense /ɪkˈspens/; receipt /rɪˈsiːt/.','There are a few extra bills. We need a little money for unexpected expenses.')
(ROOT/'data/curriculum/month04-1.json').write_text(json.dumps(lessons,ensure_ascii=False,indent=2)+'\n')
