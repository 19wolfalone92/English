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
 p=dict(id=f'mission-v2-{day:03}',day=day,level='A2',title=title,ru=ru,goal=goal,version=1,profile='extended-v1',quality='authored-not-independently-reviewed',grammar=dict(title=grammar,rule=rule,pattern=pattern,example=model.split('. ')[0]+'.',pitfall=pitfall,exercises=[ex(x,i) for i,x in enumerate(exercises.strip().splitlines())]),words=rows(words),phrases=rows(phrases),dialogue=rows(dialogue),reading=dict(title=title,paragraphs=reading.strip().split('\n\n'),questions=[q(x,i) for i,x in enumerate(questions.strip().splitlines())]),listening=q(listening,4),speaking=speaking.split('|'),writing=writing.split('|'),model=model,competency=dict(prerequisites='Базовые вопросы и формы глагола; предыдущие миссии A2.',canDo=goal,successCriteria=competency,cefr='A2-not-independently-calibrated',reviewDays=[1,3,7]),pronunciation=pronunciation,dictation_script=dictation)
 lessons.append(dict(pack=p,checks=[ex(x,i+6) for i,x in enumerate(checks.strip().splitlines())]))

lesson(105,'Booking a repair appointment','Запись на ремонт','Описать неисправность бытового прибора и согласовать визит мастера.','Present Perfect и Past Simple','Have/has + V3 сообщает о текущем результате; Past Simple указывает завершённое время.','It has stopped working. / It stopped yesterday.','Не ставь yesterday после has stopped в простом сообщении.',
'''a repair appointment|запись на ремонт
an appliance fault|неисправность прибора
a service visit|выезд мастера
a warranty card|гарантийный талон
a replacement part|запасная деталь
an appointment window|интервал визита
a call-out fee|плата за выезд
a model number|номер модели
an intermittent fault|периодическая неисправность
a repair estimate|смета ремонта''',
'''The machine has stopped working again.|Прибор снова перестал работать.
I noticed the problem on Tuesday.|Я заметил проблему во вторник.
Is the visit covered by the warranty?|Покрывает ли гарантия визит?
Could you give me an appointment window?|Можете сообщить интервал визита?
I can send you the model number.|Я могу отправить номер модели.
Please let me know the call-out fee first.|Сначала сообщите стоимость выезда.
The fault does not happen every time.|Неисправность возникает не каждый раз.
I would like a written repair estimate.|Я хотел бы письменную смету ремонта.
Has the technician confirmed the visit?|Мастер подтвердил визит?
I will keep the appliance switched off.|Я оставлю прибор выключенным.''',
'''Customer|Hello. My washing machine has stopped working.|Здравствуйте. Моя стиральная машина перестала работать.
Agent|When did you first notice the fault?|Когда вы впервые заметили неисправность?
Customer|It stopped during a wash on Sunday.|Она остановилась во время стирки в воскресенье.
Agent|Do you have the model number?|У вас есть номер модели?
Customer|Yes, and I still have the warranty card.|Да, и у меня ещё есть гарантийный талон.
Agent|We can offer a visit on Thursday morning.|Можем предложить визит утром в четверг.
Customer|Will I receive a message with the time?|Я получу сообщение со временем визита?
Agent|Yes, we will confirm the appointment today.|Да, сегодня подтвердим запись.''',
'''Nina noticed a problem with her washing machine during a busy weekend. The machine stopped before the end of the wash. She did not try to repair it herself. Instead, she found the model number and checked the date on her warranty card. On Monday morning she called the service centre and explained what had happened. The agent asked whether the problem appeared every time and whether there was a message on the display.

Nina could not stay at home all day, so she asked for a shorter appointment window. The agent offered Thursday morning and explained that the technician would examine the machine before giving a repair estimate. Nina asked whether there would be a fee for the visit. She wrote down the details and waited for the confirmation message. She kept her description simple and did not guess the cause of the fault.''',
'''When did the machine stop?|During a weekend wash|During the service visit|On Thursday afternoon
Why did Nina check her warranty card?|To find the purchase date|To learn the technician's name|To change her address
What did she request about the visit?|A shorter time window|A new machine without inspection|A Sunday appointment
When would the estimate be given?|After examination|Before the call|After buying a new card''',
'When is the proposed visit?|Thursday morning|Monday evening|Friday afternoon',
'''C|The machine ___ yesterday.|stopped|has stopped;stops|Yesterday обозначает завершённое время.
T|The appliance has ___ working. (stop)|stopped||После has используется V3.
O|Собери вопрос о времени появления неисправности.|When did the fault appear||Did + базовая форма.
C|I ___ the appointment, so it is in my calendar now.|have booked|book yesterday;booking|Результат актуален сейчас.
T|Complete: Did the agent ___ the fee? (mention)|mention||После did нужен инфинитив без to.
O|Собери сообщение о получении подтверждения.|We have received the confirmation||Have + V3.''',
'''C|The fridge ___ making noise last night.|started|has started;starting|Last night — завершённый момент.
T|The company has ___ the appointment. (change)|changed||Has + V3.
T|Спроси: Когда прибыл курьер?|When did the courier arrive||Past Simple для конкретного времени.''',
'Explain the symptoms without diagnosing the appliance.|Ask whether the warranty covers a service visit.|Negotiate a two-hour appointment window.|Confirm the estimated fee before booking.|Leave a short voicemail for the service centre.',
'Write a service request with a model number and fault description.|Write a confirmation message for a Thursday visit.|Summarise the difference between the symptom and the cause.',
'The machine has stopped working. It stopped on Sunday, and I would like to book a service visit.','Объяснить наблюдаемый симптом, назвать время, уточнить стоимость и запись.','warranty /ˈwɒrənti/; appliance /əˈplaɪəns/; estimate /ˈestɪmət/','The appliance has stopped working. It stopped during a wash on Sunday.')

lesson(106,'Borrowing a bicycle for a day','Аренда велосипеда на день','Сравнить условия аренды и уточнить возврат велосипеда.','Comparatives','Короткие прилагательные: -er; длинные: more; после сравнения используется than.','This bicycle is lighter than that one. / It is more comfortable.','Не объединяй more и -er: more lighter неверно.',
'''a bicycle rental|аренда велосипеда
a helmet size|размер шлема
a daily rate|тариф на день
a return deadline|крайний срок возврата
a bike lock|велосипедный замок
a rental deposit|залог за аренду
a saddle height|высота седла
a cycle route|веломаршрут
a rental receipt|квитанция за аренду
a puncture repair kit|набор для ремонта прокола''',
'''Which bicycle is easier to ride?|На каком велосипеде легче ехать?
Is the helmet included in the daily rate?|Шлем входит в дневной тариф?
This model is lighter than the other one.|Эта модель легче другой.
The second route is more comfortable for beginners.|Второй маршрут удобнее для новичков.
When must I return the bicycle?|Когда нужно вернуть велосипед?
Can you adjust the saddle for me?|Можете отрегулировать для меня седло?
How much is the rental deposit?|Каков размер залога?
I need a lock for short stops.|Мне нужен замок для коротких остановок.
Is the longer route well marked?|Длинный маршрут хорошо обозначен?
Please show me where to return the bike.|Покажите, куда вернуть велосипед.''',
'''Visitor|I would like to rent a bicycle for today.|Я хотел бы арендовать велосипед на сегодня.
Clerk|Would you prefer a city bike or a mountain bike?|Предпочитаете городской или горный велосипед?
Visitor|Which one is lighter?|Какой из них легче?
Clerk|The city bike is lighter and cheaper.|Городской велосипед легче и дешевле.
Visitor|Does the price include a helmet and a lock?|В цену входят шлем и замок?
Clerk|Yes, both are included.|Да, оба входят в цену.
Visitor|What time does the rental office close?|Во сколько закрывается пункт аренды?
Clerk|Please bring the bike back before six.|Верните велосипед до шести.''',
'''Leo is spending one day in a small town near a lake. He wants to explore the area without using a car, so he visits a bicycle rental shop near the railway station. The clerk shows him two bicycles. The first is light and suitable for town streets. The second is heavier, but it may be better on rough paths. Leo plans to ride mostly on a paved route, so the first bicycle seems more suitable.

Before paying, he asks about the daily rate, the deposit and the return deadline. The clerk gives him a helmet and a lock, and checks whether the saddle feels comfortable. Leo also asks for a map. The shorter route passes several cafés, while the longer route follows the lake. He chooses the shorter one because he wants enough time for lunch and must return the bicycle before the office closes.''',
'''Why does Leo choose the first bicycle?|He plans to use paved roads|He wants to ride on rocks|The other bicycle is broken
What does he ask before paying?|The rate and return deadline|The clerk's home address|The price of a car
Which route does he choose?|The shorter route|The longest mountain route|No route at all
Why does he choose it?|To leave enough time for lunch and return|To avoid wearing a helmet|To keep the bike overnight''',
'What is included in the rental price?|Helmet and lock|A train ticket|Lunch',
'''C|The city bicycle is ___ than the mountain bike.|lighter|more light;lightest|Light → lighter.
T|Complete: This route is more ___ (comfortable).|comfortable||More + длинное прилагательное.
O|Собери сравнение двух тарифов.|This rate is cheaper than that one||Сравнение с than.
C|The second path is ___ for a beginner.|safer|more safer;safest than|Safe → safer.
T|The rental office is ___ (near) than the station.|nearer;closer||Сравнительная форма.
O|Собери вопрос о более длинной дороге.|Is the second route longer||Инверсия be.'''.replace('nearer;closer||','nearer|closer|'),
'''C|The new map is ___ to read than the old map.|easier|more easier;easyest|Easy → easier.
T|This chair is more ___ than the bench. (comfortable)|comfortable||More + comfortable.
T|Переведи: Этот путь короче другого.|This path is shorter than the other one||Short → shorter.''',
'Compare two fictional rental bicycles.|Ask what equipment the rate includes.|Explain which route suits a beginner.|Ask for a safe return location and time.|Describe how you would choose a bicycle.',
'Write a message asking about a one-day rental.|Write a short comparison of two routes.|Write a rental reminder with the deadline and included equipment.',
'The city bike is lighter than the mountain bike. The shorter route is more suitable for my plans.','Сравнить два варианта и назвать основание выбора, уточнить условия возврата.','helmet /ˈhelmɪt/; saddle /ˈsædəl/; route /ruːt/ или /raʊt/','The city bike is lighter. The shorter route is easier for a beginner.')

lesson(107,'Discussing a language exchange','Языковой обмен','Предложить взаимную практику и согласовать формат встречи.','Gerund after prepositions','После предлогов in, for, about, after употребляется -ing при обозначении действия; после want — to + глагол.','I am interested in practising English. / I want to improve.','Не путай interested in speaking и want to speak.',
'''a language exchange|языковой обмен
a conversation partner|собеседник для практики
a shared topic|общая тема
a speaking goal|цель разговорной практики
a weekly session|еженедельная встреча
a pronunciation tip|совет по произношению
a natural expression|естественное выражение
a follow-up question|уточняющий вопрос
a feedback note|заметка с обратной связью
a balanced exchange|равноценный обмен''',
'''I am interested in practising with a partner.|Мне интересно практиковаться с собеседником.
Thank you for correcting that phrase.|Спасибо, что исправили эту фразу.
How about meeting once a week?|Как насчёт встречи раз в неделю?
Let's spend equal time on both languages.|Давайте уделять одинаковое время обоим языкам.
I want to speak more naturally.|Я хочу говорить естественнее.
Could you give me feedback after the conversation?|Можете дать обратную связь после разговора?
I prefer simple topics at first.|Поначалу я предпочитаю простые темы.
Please ask me a follow-up question.|Задайте мне уточняющий вопрос.
We can discuss a different subject next time.|В следующий раз обсудим другую тему.
I feel more confident after speaking aloud.|После разговора вслух я чувствую себя увереннее.''',
'''Mara|Would you like to try a language exchange?|Хочешь попробовать языковой обмен?
Ben|Yes. I am interested in learning Russian.|Да. Мне интересно учить русский.
Mara|How about speaking English for twenty minutes first?|Как насчёт сначала двадцати минут английского?
Ben|That works for me. Then we can switch languages.|Мне подходит. Затем сменим язык.
Mara|Could we choose a topic before each meeting?|Можем выбирать тему перед каждой встречей?
Ben|Sure. Let's start with food and travel.|Конечно. Начнём с еды и путешествий.
Mara|Please correct me after I finish speaking.|Пожалуйста, исправляй меня, когда закончу говорить.
Ben|Of course. We can write down useful expressions.|Конечно. Можем записывать полезные выражения.''',
'''Two learners meet online to arrange a weekly language exchange. Mara wants to improve her spoken English, while Ben is learning Russian. They have different levels, so they agree that the first sessions should focus on familiar subjects. They also agree to divide the time equally. During the English part, Ben will listen carefully and ask questions. During the Russian part, Mara will do the same for him.

At first Mara feels nervous about making mistakes. She explains that she does not want to be interrupted after every sentence. Ben suggests keeping a short list of useful corrections and discussing it at the end of the conversation. They choose food and travel as their first topics and arrange a twenty-minute session for each language. After the meeting, they will each write three expressions they want to remember. They know that confidence will grow through regular practice.''',
'''Why do they choose familiar subjects?|They have different language levels|They are preparing a formal speech|They already know every topic
How will they divide the time?|Equally between languages|Only English|Only Russian
When will corrections be discussed?|At the end of the conversation|Before every word|Never
What will each learner write?|Three useful expressions|A full dictionary|A travel ticket''',
'What are their first topics?|Food and travel|Engineering and law|Music and sport',
'''C|She is interested in ___ Spanish.|learning|learn;to learn|После in — герундий.
T|Thank you for ___ slowly. (speak)|speaking||После for — -ing.
O|Собери предложение о желании улучшить речь.|I want to improve my speaking||Want + to.
C|How about ___ on Tuesday?|meeting|meet;to meet|How about + -ing.
T|He feels calmer after ___. (practise)|practising|practicing|Оба варианта написания допустимы.
O|Собери благодарность за обратную связь.|Thanks for giving me feedback||For + giving.''',
'''C|They are worried about ___ the wrong word.|using|use;to use|About + -ing.
T|I would like ___ my confidence. (improve)|to improve||Would like + to.
T|Переведи: Спасибо за то, что выслушал меня.|Thank you for listening to me||For + gerund.''',
'Invite someone to a weekly language exchange.|Explain how you prefer to receive corrections.|Suggest two topics for your next conversation.|Ask a partner about their own learning goal.|Summarise what you learned from an imagined exchange.',
'Write a friendly invitation to a language exchange.|Write three agreements about feedback and time.|Write a reflection on a conversation you found difficult.',
'I am interested in speaking more naturally. How about meeting every Wednesday?','Предложить тему и время, объяснить предпочтения по обратной связи.','exchange /ɪksˈtʃeɪndʒ/; feedback /ˈfiːdbæk/; confidence /ˈkɒnfɪdəns/','Thank you for listening. I am interested in practising more often.')

lesson(108,'Choosing a course platform','Выбор учебной платформы','Уточнить функции курса, офлайн-доступ и сравнить варианты.','Relative clauses: who / which / that','Who относится к людям, which к вещам; that часто заменяет оба в определительном придаточном.','I need a course that works offline.','После относительного местоимения, если оно подлежащее, не повторяй его: a course that works, не that it works.',
'''a course platform|учебная платформа
offline access|офлайн-доступ
a placement test|входной тест
a progress dashboard|панель прогресса
a monthly subscription|месячная подписка
a downloadable lesson|скачиваемый урок
a trial period|пробный период
an accessibility setting|настройка доступности
a lesson transcript|расшифровка урока
a progress backup|резервная копия прогресса''',
'''I need a course that works without internet.|Мне нужен курс, который работает без интернета.
Is there a test that helps me choose a level?|Есть тест, помогающий выбрать уровень?
I prefer teachers who explain difficult rules clearly.|Я предпочитаю преподавателей, ясно объясняющих сложные правила.
Can I download the lessons before travelling?|Могу скачать уроки перед поездкой?
The platform has a dashboard which shows my progress.|На платформе есть панель с моим прогрессом.
Does the trial include listening exercises?|В пробный период входят упражнения по аудированию?
I want to check the accessibility settings.|Хочу проверить настройки доступности.
How can I back up my study history?|Как сделать резервную копию истории занятий?
The app must support both text and audio.|Приложение должно поддерживать текст и аудио.
I would rather test it before paying.|Я предпочёл бы испытать его до оплаты.''',
'''Learner|I am looking for an English course for my phone.|Я ищу курс английского для телефона.
Advisor|Do you need a platform that works offline?|Вам нужна платформа, работающая офлайн?
Learner|Yes, I travel to places without internet.|Да, я езжу в места без интернета.
Advisor|This one offers downloadable texts and dialogues.|Эта предлагает скачиваемые тексты и диалоги.
Learner|Can I keep a copy of my progress?|Могу сохранить копию прогресса?
Advisor|There is an export option in the settings.|В настройках есть функция экспорта.
Learner|Is there someone who can check my level?|Есть кто-то, кто может проверить мой уровень?
Advisor|Try the placement test before choosing your plan.|Попробуйте входной тест перед выбором программы.''',
'''Anton wants to study English on his phone during train journeys. The signal is often weak outside the city, so he needs a platform that works without a permanent connection. He makes a list of important features before looking at different courses. He wants downloadable texts, clear grammar explanations and audio files with transcripts. He also wants to know whether he can export his progress if he changes his phone.

One platform has colourful screens, but its lessons need a connection all the time. Another platform has fewer visual features, yet it offers downloadable lessons and a placement test. Anton tries the free sample before choosing. He checks the text size, listens to a short recording and completes one grammar exercise. He notices that a friendly design is useful, but the quality of the explanations and the ability to study regularly are more important to him.''',
'''Why does Anton want offline access?|He studies during train journeys|He has no phone|He never listens to audio
What does he want to export?|His study progress|The train timetable|Someone else's account
What does he try before choosing?|A free sample|A paid annual plan|A replacement phone
What matters more to him than colourful screens?|Clear explanations and regular study|The number of icons|The phone case''',
'What should the learner try before choosing a plan?|The placement test|A train ticket|A new phone',
'''C|I like apps ___ work offline.|that|who;where is|That/which для вещей.
T|A tutor ___ helps beginners should be patient. (who/where)|who||Who — о людях.
O|Собери фразу о приложении.|I need a tool that saves progress||That — подлежащее придаточного.
C|The woman ___ teaches this course is from York.|who|which;where|Who — человек.
T|The screen ___ displays my results is clear. Use which.|which||Which относится к вещи.
O|Собери предложение о тесте.|This is a test that checks grammar||Не повторяй подлежащее it.''',
'''C|A device ___ stores files locally can work without Wi-Fi.|which|who;whose is|Which относится к устройству.
T|The person ___ explained the menu was helpful. Use who.|who||Who — подлежащее.
T|Переведи: Мне нужен словарь, который работает офлайн.|I need a dictionary that works offline|I need a dictionary which works offline|That/which.''',
'Describe three features you need in a study app.|Compare two fictional platforms and explain your choice.|Ask about exporting your progress.|Explain why offline audio matters to you.|Describe a teacher who helps you learn effectively.',
'Write a short list of course requirements in English.|Write a review of a fictional sample lesson.|Write a question to customer support about backups.',
'I need a platform that works offline. I prefer a course which offers clear grammar explanations.','Употребить who/which/that при описании требований и преимуществ.','platform /ˈplætfɔːm/; accessible /əkˈsesəbəl/; transcript /ˈtrænskrɪpt/','A good platform offers lessons that work offline. I need a teacher who explains grammar clearly.')

lesson(109,'Reporting a lost item at a station','Потерянная вещь на вокзале','Описать предмет, назвать последние известные обстоятельства и получить номер обращения.','Past Continuous + Past Simple','Was/were + -ing обозначает фоновое действие, Past Simple — отдельное событие.','I was waiting when I noticed the bag was missing.','Не употребляй was wait вместо was waiting.',
'''a lost property desk|бюро находок
a luggage tag|багажная бирка
a station entrance|вход на вокзал
a train carriage|вагон поезда
a shoulder strap|плечевой ремень
a distinctive mark|отличительный признак
a reference number|номер обращения
a contact detail|контактные данные
a recovery notice|уведомление о находке
a platform bench|скамья на платформе''',
'''I would like to report a missing bag.|Я хотел бы сообщить о пропаже сумки.
I was waiting on platform four.|Я ждал на четвёртой платформе.
The bag has a distinctive red strap.|У сумки заметный красный ремень.
I last saw it near the station entrance.|В последний раз я видел её у входа на вокзал.
Could you check whether anyone handed it in?|Можете проверить, не сдавал ли её кто-нибудь?
I can describe the contents if necessary.|При необходимости опишу содержимое.
Please give me the reference number.|Сообщите номер обращения.
I did not notice the loss until I got on the train.|Я заметил пропажу только в поезде.
How will you contact me if you find it?|Как вы свяжетесь со мной, если найдёте её?
I will keep my ticket as a record.|Я сохраню билет для подтверждения.''',
'''Passenger|Excuse me. I think I left my bag at the station.|Извините. Думаю, я оставил сумку на вокзале.
Officer|Where were you sitting before your train arrived?|Где вы сидели до прибытия поезда?
Passenger|I was sitting on a bench near platform four.|Я сидел на скамье около четвёртой платформы.
Officer|What does the bag look like?|Как выглядит сумка?
Passenger|It is grey with a red shoulder strap.|Она серая с красным плечевым ремнём.
Officer|When did you notice it was missing?|Когда вы заметили пропажу?
Passenger|When I was looking for my headphones on the train.|Когда искал наушники в поезде.
Officer|I'll create a report and give you a reference number.|Я оформлю обращение и дам вам номер.''',
'''Helen was travelling home after visiting a friend. She arrived at the station early, bought a sandwich and sat down on a bench near platform four. While she was waiting for her train, she put her grey bag beside her. When the train arrived, several passengers stood up at the same time. Helen picked up her coat and walked towards the carriage. She noticed that the bag was missing only when she reached for her headphones.

At the next station she spoke to a member of staff, who directed her to the lost property desk. Helen explained where she had been sitting and described the red strap on the bag. The officer asked for the train number and a way to contact her. He did not promise that the bag would be found, but he created a report. Helen saved the reference number so that she could check the result later.''',
'''Where did Helen wait?|On a bench near platform four|Inside a café|At the bus station
When did she notice the missing bag?|While looking for headphones|Before buying a sandwich|Before arriving at the station
What made the bag distinctive?|A red strap|A yellow handle|A green wheel
What did the officer give her?|A report reference number|A replacement bag|A guaranteed return time''',
'What colour was the bag?|Grey with a red strap|Blue with a white strap|Black with a yellow strap',
'''C|I ___ on the platform when the announcement began.|was waiting|wait;have waited|Фоновое действие в прошлом.
T|They were ___ for their train. (look)|looking||Were + -ing.
O|Собери вопрос о месте ожидания.|Where were you waiting||Were + subject + V-ing.
C|While he was walking, he ___ his keys.|dropped|was drop;has dropped|Отдельное завершённое событие.
T|She ___ reading when the phone rang. (be)|was||She was + -ing.
O|Собери сообщение о пропаже.|I noticed the bag was missing||Past Simple для момента обнаружения.''',
'''C|We ___ dinner when the doorbell rang.|were having|have;was having|We were + -ing.
T|While she was cycling, she ___ the sign. (see)|saw||Past Simple.
T|Переведи: Где вы сидели, когда начался фильм?|Where were you sitting when the film started|Where were you sitting when the movie started|Past Continuous + Past Simple.''',
'Describe a fictional lost object in detail.|Explain what you were doing before you lost it.|Ask a station employee for help politely.|Give contact details without sharing real private information.|Retell the story from the officer’s perspective.',
'Write a lost property report using fictional details.|Write a brief message asking for an update on a report.|Write a timeline of the last known events.',
'I was waiting near platform four when the train arrived. I noticed the bag was missing later.','Последовательно описать событие, фон, признаки предмета и дальнейшие действия.','carriage /ˈkærɪdʒ/; distinctive /dɪˈstɪŋktɪv/; property /ˈprɒpəti/','I was sitting on the platform when the train arrived. I noticed the bag was missing later.')

lesson(110,'Planning a rest day after work','Планирование отдыха после работы','Обсудить усталость, личные предпочтения и разумный план отдыха.','Should, could and have to','Should — совет, could — возможный вариант, have to — необходимость. После should/could — базовая форма.','You could take a short walk. / I have to finish one task.','Не добавляй to после should и could.',
'''a rest day|день отдыха
a quiet evening|тихий вечер
a demanding shift|напряжённая смена
a short walk|короткая прогулка
a regular bedtime|постоянное время сна
a screen break|перерыв от экрана
a household chore|домашнее дело
a flexible plan|гибкий план
a personal priority|личный приоритет
a change of pace|смена темпа''',
'''I have had a demanding day at work.|У меня был напряжённый рабочий день.
I should leave some time for rest.|Мне стоит оставить время на отдых.
We could go for a short walk.|Мы могли бы немного прогуляться.
I have to finish one small household chore.|Мне нужно закончить одно небольшое домашнее дело.
I would prefer a quiet evening today.|Сегодня я предпочёл бы тихий вечер.
Let's keep tomorrow's plan flexible.|Давайте оставим план на завтра гибким.
I need a break from my screen.|Мне нужен перерыв от экрана.
Could we meet a little earlier instead?|Можем встретиться немного раньше?
I don't have to complete everything tonight.|Мне не обязательно заканчивать всё сегодня вечером.
We can decide when we feel ready.|Можем решить, когда будем готовы.''',
'''Dani|How was your day at work?|Как прошёл рабочий день?
Kim|Quite busy. I would like a quiet evening.|Довольно напряжённо. Я хотел бы тихий вечер.
Dani|We could order dinner and take a short walk.|Можем заказать ужин и немного прогуляться.
Kim|That sounds good, but I have to finish some laundry.|Звучит хорошо, но мне нужно закончить стирку.
Dani|Should we leave the longer trip for tomorrow?|Может, оставим длительную поездку на завтра?
Kim|Yes. I don't have to wake up early tomorrow.|Да. Завтра мне не нужно рано вставать.
Dani|Let's make a flexible plan then.|Тогда составим гибкий план.
Kim|Thanks. I'd rather decide after breakfast.|Спасибо. Я предпочёл бы решить после завтрака.''',
'''After a long week, Kim wants to spend Saturday in a calmer way. Several friends have suggested different activities, but Kim does not want to fill the whole day with appointments. On Friday evening, Kim writes down two important tasks: doing the laundry and collecting a parcel. Everything else can wait. A friend suggests an early morning trip to a nearby park, but Kim would prefer to decide after breakfast.

They agree on a flexible plan. If the weather is pleasant and both feel rested, they could go for a walk. If they would rather stay indoors, they can make lunch and watch a film. Kim explains that a rest day does not have to be completely empty, but it should allow enough time for personal choices. The two friends agree that keeping the plan simple will make the weekend more enjoyable for both of them.''',
'''What two tasks are important to Kim?|Laundry and collecting a parcel|An early trip and a party|A meeting and a long shift
Why is the plan flexible?|Kim wants personal choice|The friends dislike each other|The park is closed permanently
What could they do indoors?|Make lunch and watch a film|Go cycling in the rain|Collect a parcel at midnight
What should the rest day allow?|Enough time for personal choices|Appointments every hour|No contact with friends''',
'What does Kim have to finish?|Some laundry|A work meeting|A driving lesson',
'''C|We ___ take a walk if we feel like it.|could|could to;have|Could + base verb.
T|I should ___ some time for rest. (leave)|leave||Should + base.
O|Собери предложение о необязательном деле.|I do not have to hurry||Do not have to — нет необходимости.
C|She ___ to collect the parcel today.|has|should;could|Has to + infinitive.
T|Could we ___ after lunch? (meet)|meet||Could + base.
O|Собери совет оставить время на отдых.|You should leave time for rest||Should без to.''',
'''C|You ___ check the opening time before you go. (advice)|should|should to;are|Should + base.
T|He has to ___ the form tomorrow. (send)|send||Has to + base.
T|Переведи: Нам не обязательно уходить рано.|We do not have to leave early|We don't have to leave early|Нет необходимости, не запрет.''',
'Explain which tasks are necessary and which can wait.|Suggest two low-pressure activities to a friend.|Politely decline a plan that feels too busy.|Discuss the difference between advice and obligation.|Describe an ideal flexible day off.',
'Write a short message rescheduling a social plan.|Write a personal priority list for a rest day.|Write a polite response to a friend’s invitation.',
'I have to collect a parcel, but I do not have to finish everything today. We could go for a walk later.','Отличить совет, вариант и необходимость в реальном диалоге.','demanding /dɪˈmɑːndɪŋ/; flexible /ˈfleksəbəl/; priority /praɪˈɒrəti/','I have to collect a parcel. We could take a short walk afterwards.')

lesson(111,'Returning an online purchase','Возврат покупки из интернета','Вежливо объяснить причину возврата и уточнить условия обмена.','Polite requests with could and would','Could you + глагол — просьба; I would like to + глагол — желание; Would you mind + -ing — вежливая просьба.','Could you check my order? / I would like to return it.','После would you mind нужен -ing, а не to.',
'''a return label|этикетка для возврата
an order confirmation|подтверждение заказа
a refund request|запрос возврата денег
a damaged package|повреждённая упаковка
an incorrect size|неверный размер
a return deadline|срок возврата
a collection point|пункт приёма
a replacement item|товар на замену
a proof of purchase|подтверждение покупки
a customer service agent|сотрудник поддержки''',
'''I would like to return this item.|Я хотел бы вернуть этот товар.
Could you check the order number?|Можете проверить номер заказа?
The package arrived with a damaged corner.|Посылка прибыла с повреждённым углом.
Would you mind sending me a return label?|Не могли бы прислать этикетку возврата?
Is a replacement available in my size?|Есть замена моего размера?
Could you explain how the refund works?|Объясните, как осуществляется возврат денег.
I have kept the proof of purchase.|Я сохранил подтверждение покупки.
Which collection point should I use?|Каким пунктом приёма мне воспользоваться?
I would prefer an exchange if possible.|По возможности предпочёл бы обмен.
Please confirm when you receive the parcel.|Подтвердите получение посылки.''',
'''Customer|Hello. I received the wrong size yesterday.|Здравствуйте. Вчера я получил не тот размер.
Agent|I'm sorry about that. Could you give me the order number?|Извините. Можете назвать номер заказа?
Customer|Of course. I would like to exchange the item.|Конечно. Я хотел бы обменять товар.
Agent|We have the correct size in stock.|Правильный размер есть в наличии.
Customer|Would you mind sending me the return instructions?|Не могли бы отправить инструкции по возврату?
Agent|Certainly. We will email you a label.|Конечно. Мы отправим этикетку по почте.
Customer|Can I use the collection point near my home?|Могу воспользоваться пунктом приёма рядом с домом?
Agent|Yes. Keep the receipt when you hand over the parcel.|Да. Сохраните квитанцию при сдаче посылки.''',
'''Sam ordered a jacket from an online shop and received a parcel on Wednesday. The jacket was the right colour, but the size on the label was different from the one in his order confirmation. Sam checked the order details before contacting customer service. He did not want to complain about things he had not checked, so he simply described the difference and asked whether an exchange was possible.

The agent confirmed that the correct size was available and sent instructions for returning the jacket. Sam asked whether he could use a collection point near his home. He printed the return label and put the jacket back into its original package. The next day he took the parcel to the collection point and kept the receipt. He saved the confirmation message so that he could follow the exchange without losing important information.''',
'''What was wrong with Sam's jacket?|The size|The colour|The shop address
What did he check first?|His order details|The weather report|His bank balance
What did the agent send?|Return instructions|A new phone|A train ticket
Why did Sam keep the receipt?|To follow the exchange|To order lunch|To change the jacket colour''',
'What will the agent email?|A return label|A price list for jackets|A photograph of the collection point',
'''C|Could you ___ my order? |check|checking;to check|Could you + base.
T|I would like ___ the jacket. (return)|to return||Would like + to.
O|Собери вежливую просьбу проверить размер.|Could you check the size||Could you + глагол.
C|Would you mind ___ the instructions again?|sending|send;to send|Mind + -ing.
T|Could I ___ this collection point? (use)|use||Could I + base.
O|Собери желание обменять товар.|I would like to exchange the item||Would like to.''',
'''C|Would you mind ___ the receipt?|printing|print;to print|Mind + -ing.
T|Could you ___ the address? (confirm)|confirm||Could + base.
T|Переведи: Я хотел бы отменить заказ.|I would like to cancel the order|I'd like to cancel the order|Вежливое выражение намерения.''',
'Explain a problem with an online purchase neutrally.|Ask for a refund and then ask about an exchange.|Clarify the return deadline and location.|Describe what evidence you would keep.|Role-play the customer and the agent.',
'Write a concise request to exchange a wrongly sized item.|Write a confirmation message after returning a parcel.|Write three polite questions about a fictional refund process.',
'I would like to exchange the jacket. Could you send me the return instructions?','Составить вежливый запрос и уточнить шаги возврата.','refund /ˈriːfʌnd/ (noun); receipt /rɪˈsiːt/; exchange /ɪksˈtʃeɪndʒ/','Could you check the order number? I would like to exchange the item.')

lesson(112,'Giving feedback on a class','Обратная связь об уроке','Выразить положительные и отрицательные впечатления, предложить конкретное улучшение.','Although, but, because','Although вводит уступку, but соединяет противопоставление, because объясняет причину.','Although it was difficult, I enjoyed it. / I enjoyed it because it was practical.','Не употребляй although и but для одной и той же связи.',
'''a feedback form|форма обратной связи
a clear explanation|ясное объяснение
a practical example|практический пример
a difficult section|сложный раздел
a useful activity|полезное задание
a lesson pace|темп урока
a group discussion|групповое обсуждение
a constructive suggestion|конструктивное предложение
a learning objective|учебная цель
a revision session|занятие по повторению''',
'''Although the lesson was difficult, I enjoyed it.|Хотя урок был сложным, он мне понравился.
The examples were useful because they were practical.|Примеры были полезны, потому что были практическими.
I understood the rule, but I need more practice.|Я понял правило, но мне нужно больше практики.
Could we review the difficult section next time?|Можем повторить сложный раздел в следующий раз?
The pace was comfortable for me.|Темп был для меня комфортным.
I would benefit from one more listening activity.|Мне помогло бы ещё одно задание по аудированию.
The group discussion helped me use new words.|Обсуждение помогло использовать новые слова.
I found the second example clearer than the first.|Второй пример показался яснее первого.
My main suggestion is to add a short review.|Моё главное предложение — добавить короткое повторение.
Thank you for asking for feedback.|Спасибо, что попросили обратную связь.''',
'''Teacher|How did you find today's lesson?|Как вам сегодняшний урок?
Student|I enjoyed the discussion because everyone could speak.|Мне понравилось обсуждение, потому что все могли говорить.
Teacher|Was any part too difficult?|Была ли какая-то часть слишком сложной?
Student|The explanation was clear, but the recording was quite fast.|Объяснение было ясным, но запись была довольно быстрой.
Teacher|Would another listening activity help?|Помогло бы ещё одно задание по аудированию?
Student|Yes, perhaps with a short transcript afterwards.|Да, возможно, с короткой расшифровкой после него.
Teacher|That is a useful suggestion.|Это полезное предложение.
Student|Thank you. I would like to try the same topic again.|Спасибо. Я хотел бы попробовать ту же тему ещё раз.''',
'''A small language school asks its students to complete a feedback form after a series of evening classes. Ana wants to give useful feedback rather than simply write that everything was good or bad. She thinks about which activities helped her learn and which activities she found difficult. She enjoyed the group discussion because each student had a chance to speak. Although the grammar explanation was clear, she needed more time to finish the listening activity.

Ana decides to mention both strengths and difficulties. She writes that the examples were practical and that the teacher answered questions patiently. She also suggests adding a short listening task with a transcript that students can read afterwards. Her aim is not to change every part of the course. Instead, she wants to explain how one small improvement could help her practise more confidently.''',
'''Why does Ana think before filling in the form?|She wants useful feedback|She wants to leave the class immediately|She has lost the form
Which activity did she enjoy?|Group discussion|A silent exam|A spelling competition
What was difficult?|The listening activity|Finding the classroom|Writing her name
What improvement does she suggest?|An extra listening task with a transcript|Removing all discussions|Changing every teacher''',
'What did the student find too fast?|The recording|The explanation|The group discussion',
'''C|___ the text was long, I finished it.|Although|Because of;But because|Although + clause.
T|The task helped me ___ it used real examples. (because/but)|because||Причина.
O|Собери противопоставление.|I understood the rule but I need practice||But соединяет мысли.
C|I liked the task ___ it was useful.|because|although but;because of it|Because + clause.
T|___ the room was small, we could work comfortably. Use although.|Although||Уступка.
O|Собери фразу о причине.|I enjoyed the class because it was practical||Because вводит причину.''',
'''C|The route was long, ___ the view was beautiful.|but|because of;although but|But — противопоставление.
T|Complete: ___ the exercise was new, I understood it. Use although.|Although||Уступка.
T|Переведи: Мне понравился пример, потому что он был ясным.|I liked the example because it was clear||Because + предложение.''',
'Give feedback about a fictional listening class.|Explain why one exercise helped you.|Suggest an improvement without blaming the teacher.|Describe a difficult task that you still enjoyed.|Ask a classmate for their opinion.',
'Write balanced feedback with one strength and one suggestion.|Write three sentences using although, but and because.|Write a polite response to a student’s feedback.',
'Although the recording was difficult, I enjoyed the lesson because the examples were practical.','Связно выразить мнение, объяснить причину и предложить улучшение.','feedback /ˈfiːdbæk/; constructive /kənˈstrʌktɪv/; although /ɔːlˈðəʊ/','Although the recording was fast, I enjoyed the discussion because everyone could speak.')

lesson(113,'Arranging a community workshop','Организация местного мастер-класса','Распределить обязанности, уточнить сроки и договориться о материалах.','Future: going to vs will','Going to выражает предварительное намерение, will — решение в момент разговора или обещание.','We are going to invite twelve people. / I will bring the markers.','После will нужен базовый глагол без to.',
'''a community workshop|местный мастер-класс
a sign-up sheet|лист записи
a room booking|бронирование помещения
a materials list|список материалов
a volunteer team|группа волонтёров
a preparation task|подготовительное задание
a table arrangement|расстановка столов
a participant limit|лимит участников
a reminder message|сообщение-напоминание
a clean-up rota|график уборки''',
'''We are going to organise a workshop on Saturday.|Мы собираемся организовать мастер-класс в субботу.
I will prepare the materials list.|Я подготовлю список материалов.
How many participants can the room hold?|Сколько участников вмещает помещение?
Could you confirm the room booking?|Можете подтвердить бронирование?
Let's divide the preparation tasks.|Давайте распределим подготовительные задачи.
I am going to send a reminder tomorrow.|Я собираюсь отправить напоминание завтра.
We need two volunteers for the registration desk.|Нужны два волонтёра для регистрации.
I'll bring some spare markers.|Я принесу запасные маркеры.
Who is responsible for the clean-up rota?|Кто отвечает за график уборки?
We should leave enough time to set up the tables.|Нужно оставить время на расстановку столов.''',
'''Ava|We're going to hold the workshop next Saturday.|Мы собираемся провести мастер-класс в следующую субботу.
Tim|Great. How many people are coming?|Отлично. Сколько человек придёт?
Ava|We have twelve names on the sign-up sheet.|В списке двенадцать имён.
Tim|I'll check whether the room is large enough.|Я проверю, достаточно ли большое помещение.
Ava|I am going to prepare the handouts tonight.|Я собираюсь подготовить раздаточные материалы сегодня вечером.
Tim|Do we need extra pens?|Нужны дополнительные ручки?
Ava|Yes, we only have eight.|Да, у нас всего восемь.
Tim|I'll bring ten more on Saturday.|Я принесу ещё десять в субботу.''',
'''A group of neighbours is planning a small workshop at a community centre. The event will help beginners learn how to look after indoor plants. Ava has already created a sign-up sheet, and twelve people have registered. She is going to prepare a simple guide with pictures of common plants. Tim agrees to check the room booking and make sure that there are enough tables for everyone.

During their planning meeting, they discover that the centre has only eight pens. Tim immediately offers to bring ten more. Another volunteer will welcome participants and show them where to sit. Ava decides to send a reminder on Friday, with the start time and a short list of things people may bring. They also agree to leave fifteen minutes at the end for questions and cleaning. Their plan is simple, with a named person responsible for each important task.''',
'''What is the workshop about?|Looking after indoor plants|Repairing computers|Writing formal letters
How many people have registered?|Twelve|Eight|Ten
Why will Tim bring extra pens?|The centre has only eight|He wants to sell them|The workshop is cancelled
When will Ava send a reminder?|Friday|Sunday|After the workshop''',
'What will Tim bring?|Ten extra pens|Twelve plants|Eight chairs',
'''C|We have a plan. We ___ organise a workshop.|are going to|will to;are go to|Намерение заранее.
T|There are not enough pens. I ___ bring some. Use will.|will||Решение в момент речи.
O|Собери предложение о подготовке материалов.|I am going to prepare the handouts||Be going to.
C|She ___ to send a reminder tomorrow. (planned)|is going|will going;is go|Be going to.
T|I will ___ the tables. (arrange)|arrange||Will + base.
O|Собери обещание помочь с уборкой.|I will help with the clean up||Will + глагол.''',
'''C|We bought tickets. We ___ visit the exhibition on Sunday.|are going to|will to;are visiting to|Заранее принятое решение.
T|I have just heard the request. I ___ answer it now. Use will.|will||Решение сейчас.
T|Переведи: Она собирается распечатать список.|She is going to print the list|She's going to print the list|Be going to.''',
'Explain your plan for a fictional community class.|Offer help when you discover a missing item.|Assign responsibilities to three volunteers.|Ask someone to confirm a room booking.|Summarise the agreed schedule.',
'Write a reminder to workshop participants.|Write a short preparation checklist with named responsibilities.|Write a message offering help with a missing item.',
'We are going to organise a workshop. We need more pens, so I will bring some.','Различать намерение и ситуативное решение, согласовывать задачи.','volunteer /ˌvɒlənˈtɪə/; participant /pɑːˈtɪsɪpənt/; arrange /əˈreɪndʒ/','We are going to hold a workshop. I will bring ten extra pens.')

lesson(114,'Explaining a missed appointment','Объяснение пропущенной встречи','Извиниться, кратко описать обстоятельства и предложить новое время.','Could not / had to / was able to','Could not — отсутствие возможности в прошлом; had to — необходимость; was able to — удалось сделать конкретное действие.','I could not arrive on time. / I had to wait. / I was able to call.','Не используй musted: в прошедшем обычно had to.',
'''a missed appointment|пропущенная встреча
a transport delay|задержка транспорта
a rescheduling request|запрос переноса
a new time slot|новое время встречи
an unexpected problem|непредвиденная проблема
a booking reference|номер записи
a waiting area|зона ожидания
a sincere apology|искреннее извинение
a confirmation message|сообщение-подтверждение
a calendar reminder|напоминание в календаре''',
'''I am sorry I missed our appointment.|Извините, что пропустил встречу.
I could not arrive on time because of a delay.|Я не смог прибыть вовремя из-за задержки.
I had to wait for another bus.|Мне пришлось ждать другой автобус.
I was able to call the office from the station.|Мне удалось позвонить в офис с вокзала.
Could we arrange a new time?|Можем назначить новое время?
Is there a free slot on Friday morning?|Есть свободное время в пятницу утром?
I understand that you were expecting me.|Понимаю, что вы меня ждали.
I will set a reminder for the new appointment.|Поставлю напоминание о новой встрече.
Please confirm the new booking reference.|Подтвердите новый номер записи.
Thank you for understanding the situation.|Спасибо за понимание ситуации.''',
'''Client|I'm sorry. I missed my appointment this morning.|Извините. Сегодня утром я пропустил встречу.
Receptionist|Were you able to call before the appointment?|Вам удалось позвонить до встречи?
Client|No, I could not get a signal on the bus.|Нет, в автобусе не было связи.
Receptionist|Would you like to reschedule?|Хотите перенести запись?
Client|Yes, please. Is Friday morning available?|Да, пожалуйста. Есть время в пятницу утром?
Receptionist|We have a slot at ten thirty.|Есть время в половине одиннадцатого.
Client|That works. I will arrive a little early.|Подходит. Прибуду немного раньше.
Receptionist|I'll send you a new confirmation.|Отправлю новое подтверждение.''',
'''On Tuesday morning, Olly had an appointment at a training centre. He left home with plenty of time, but the bus stopped because of a transport problem. Passengers had to wait for another bus. Olly tried to telephone the centre, but he could not get a good signal. By the time he reached the city centre, the appointment had already passed. He decided to contact the receptionist as soon as possible instead of ignoring the missed meeting.

He explained the situation, apologised and asked whether he could arrange another time. The receptionist checked the calendar and offered Friday at ten thirty. Olly accepted and repeated the date and time to avoid confusion. He also asked for a new confirmation message. Later he set a reminder on his phone and planned to leave home a little earlier for the next appointment.''',
'''Why did Olly miss the appointment?|A bus delay|He forgot the training centre's name|He chose to go shopping
Why could he not call earlier?|There was no good signal|He lost his diary|The receptionist was on holiday
What time was offered?|Friday at ten thirty|Thursday at nine|Tuesday at twelve
What did he do later?|Set a reminder|Cancel the course|Throw away his phone''',
'When is the new appointment?|Friday at ten thirty|Friday at seven|Saturday at ten thirty',
'''C|Yesterday I ___ wait for another bus.|had to|musted;have to|Past necessity.
T|She could not ___ the office. (reach)|reach||Could not + base.
O|Собери фразу о том, что удалось дозвониться.|I was able to call the receptionist||Was able to.
C|They ___ find a new appointment yesterday.|were able to|was able to;can to|They were.
T|He ___ to leave early last week. Use had.|had||Had to.
O|Собери сообщение о невозможности приехать.|I could not arrive on time||Could not + base.''',
'''C|She ___ take a different train because hers was cancelled.|had to|musted;has to yesterday|Had to — прошедшее.
T|We were able ___ the booking. (change)|to change||Able to.
T|Переведи: Я не смог отправить сообщение.|I could not send the message|I couldn't send the message|Could not + base.''',
'Apologise for a missed fictional appointment.|Explain a delay in two sentences without exaggerating.|Ask for three alternative times.|Confirm the chosen time and date.|Role-play a receptionist who checks availability.',
'Write a concise apology and rescheduling request.|Write a new appointment confirmation.|Write a timeline of a transport delay and the action you took.',
'I could not arrive on time. I had to wait for another bus, and I would like to reschedule.','Вежливо объяснить причину и договориться о новом времени.','appointment /əˈpɔɪntmənt/; apologise /əˈpɒlədʒaɪz/; reschedule /ˌriːˈʃedjuːl/','I had to wait for another bus. I could not arrive on time.')

lesson(115,'Comparing two phone plans','Сравнение мобильных тарифов','Уточнить ограничения, сравнить стоимость и выбрать тариф по потребностям.','Too / enough','Too + прилагательное — чрезмерность; прилагательное + enough — достаточность; enough + существительное.','The plan is too expensive. / It is cheap enough. / We have enough data.','Не ставь enough перед прилагательным.',
'''a mobile phone plan|мобильный тариф
a data allowance|пакет интернет-трафика
a monthly charge|ежемесячная плата
a contract period|срок договора
a coverage map|карта покрытия
a roaming charge|плата за роуминг
a data limit|лимит трафика
an activation fee|плата за подключение
a cancellation condition|условие расторжения
a pay-as-you-go option|вариант с оплатой по мере использования''',
'''The basic plan is cheap enough for me.|Базовый тариф достаточно недорогой для меня.
I need enough data for my daily journeys.|Мне нужно достаточно трафика для ежедневных поездок.
The larger plan is too expensive for my budget.|Большой тариф слишком дорог для моего бюджета.
Does the price include the activation fee?|В цену входит подключение?
Is the coverage good enough outside the city?|Достаточно ли хорошее покрытие за городом?
Can I change my plan next month?|Могу поменять тариф в следующем месяце?
I rarely use mobile data at home.|Дома я редко использую мобильный интернет.
How long is the contract period?|Каков срок договора?
Could you explain the roaming charges?|Можете объяснить стоимость роуминга?
I would like to compare the total monthly costs.|Я хотел бы сравнить полные месячные расходы.''',
'''Customer|I am looking for a cheaper phone plan.|Я ищу более дешёвый тариф.
Advisor|How much mobile data do you use each month?|Сколько трафика используете за месяц?
Customer|About six gigabytes. I mostly use Wi-Fi at home.|Около шести гигабайт. Дома в основном использую Wi-Fi.
Advisor|This basic plan includes ten gigabytes.|Этот базовый тариф включает десять гигабайт.
Customer|That is enough data for me.|Мне достаточно такого трафика.
Advisor|The larger plan includes unlimited data.|Большой тариф включает безлимитный интернет.
Customer|It is too expensive for my needs.|Для моих потребностей он слишком дорогой.
Advisor|Then the basic plan may be a better choice.|Тогда базовый тариф может быть лучшим выбором.''',
'''Lena is reviewing her monthly phone expenses. She wants to spend less without losing the services she actually uses. Before visiting a phone shop, she checks how much mobile data she has used during the last three months. She usually uses between five and seven gigabytes because she connects to Wi-Fi at home and at work. Her current plan offers much more data than she needs.

At the shop, an advisor shows her two fictional plans. The basic plan includes ten gigabytes, while the larger plan offers unlimited data at a higher price. Lena asks about coverage outside the city and whether there is an activation fee. She also reads the cancellation conditions. The basic plan seems cheap enough and has enough data for her usual needs. She decides to compare the written details at home before making a final decision.''',
'''Why does Lena want a different plan?|To reduce costs without losing useful services|To buy a new television|To avoid using Wi-Fi
How much data does she usually use?|Five to seven gigabytes|Fifty gigabytes|One hundred gigabytes
What does the basic plan include?|Ten gigabytes|Unlimited roaming|A free new phone
What does she do before deciding?|Compare the written details|Throw away the contract|Choose the largest plan immediately''',
'How much data is enough for the customer?|Ten gigabytes|One gigabyte|Unlimited data only',
'''C|This contract is ___ long for my needs.|too|enough;much enough|Too + adjective.
T|The signal is strong ___ here. (enough/too)|enough||Adjective + enough.
O|Собери фразу о достаточном трафике.|We have enough data for the trip||Enough + noun.
C|The smaller package is cheap ___.|enough|too much;enough cheap|Adjective + enough.
T|I need ___ time to read the contract. (enough/too)|enough||Enough + noun.
O|Собери сообщение о слишком высокой цене.|This plan is too expensive||Too + adjective.''',
'''C|The room is not large ___ for twenty people.|enough|too;many|Adjective + enough.
T|The meeting is ___ early for me. (too/enough)|too||Too + adjective.
T|Переведи: У нас достаточно информации.|We have enough information||Enough + noun.''',
'Compare two fictional phone plans based on actual needs.|Ask about hidden charges and cancellation conditions.|Explain why unlimited data is not necessary for everyone.|Describe a plan that is too expensive for you.|Ask an advisor to provide written information.',
'Write a short list of requirements for a phone plan.|Write an email asking about contract conditions.|Write a comparison of two fictional monthly plans.',
'The basic plan is cheap enough and it has enough data. The larger one is too expensive for me.','Уточнить условия и использовать too/enough для обоснования выбора.','allowance /əˈlaʊəns/; coverage /ˈkʌvərɪdʒ/; charge /tʃɑːdʒ/','Ten gigabytes is enough data for me. The larger plan is too expensive.')

lesson(116,'Asking for directions inside a hospital','Ориентация внутри больницы','Вежливо найти нужный кабинет, уточнить этаж и доступный маршрут.','Indirect questions','После Could you tell me используется прямой порядок слов: where the desk is, не where is the desk.','Could you tell me where the reception desk is?','Не делай вторую инверсию внутри косвенного вопроса.',
'''an information desk|справочная стойка
a hospital corridor|больничный коридор
a reception area|зона регистрации
an outpatient department|амбулаторное отделение
a floor directory|указатель этажей
an accessible entrance|доступный вход
a lift lobby|холл у лифта
a waiting room|зал ожидания
a consultation room|кабинет консультаций
a directional sign|указатель направления''',
'''Could you tell me where the information desk is?|Не могли бы сказать, где справочная стойка?
Do you know which floor the department is on?|Знаете, на каком этаже отделение?
Is there a lift near the main entrance?|Есть лифт возле главного входа?
Could you show me the accessible route?|Можете показать доступный маршрут?
I have an appointment in room twelve.|У меня запись в двенадцатый кабинет.
Should I register before going upstairs?|Нужно зарегистрироваться до подъёма?
How far is the waiting room from here?|Как далеко отсюда зал ожидания?
I am not sure which corridor I should take.|Не уверен, по какому коридору идти.
Thank you for pointing me in the right direction.|Спасибо, что указали нужное направление.
I'll check the room number at the desk.|Уточню номер кабинета на стойке.''',
'''Visitor|Excuse me. Could you tell me where the outpatient desk is?|Извините. Не могли бы сказать, где стойка амбулаторного отделения?
Staff|It is on the second floor, opposite the lifts.|На втором этаже, напротив лифтов.
Visitor|Do you know whether I need to register first?|Знаете, нужно ли сначала зарегистрироваться?
Staff|Yes, take your appointment letter to the desk.|Да, отнесите письмо о записи на стойку.
Visitor|Is there an accessible route from this entrance?|От этого входа есть доступный маршрут?
Staff|Yes, follow the signs to the lift lobby.|Да, следуйте указателям к лифтам.
Visitor|Thank you. Which way is the lobby?|Спасибо. В какой стороне холл?
Staff|Straight ahead, then left after the café.|Прямо, затем налево после кафе.''',
'''Mika is visiting a large hospital building for an appointment. The entrance hall has several signs, but Mika is not sure which department to visit first. Rather than walk around the building, Mika goes to the information desk and asks where the outpatient reception is. A member of staff explains that it is on the second floor, opposite the lifts. Mika also asks whether it is necessary to register before going to the consultation room.

The staff member checks the appointment letter and points out the accessible route. Mika follows the signs to the lift lobby and goes upstairs. At the reception desk, another employee confirms the room number and explains where the waiting area is. Mika arrives before the appointment time. The experience shows how useful short, polite questions can be when a building is unfamiliar and several directions are possible.''',
'''Why does Mika visit the information desk?|The building is unfamiliar|The appointment is cancelled|The lifts are broken
Where is outpatient reception?|On the second floor|In the basement|Outside the building
What does staff check?|The appointment letter|A shopping list|A train ticket
What is confirmed upstairs?|The room number|The weather|The price of the café''',
'Where is the outpatient desk?|Opposite the lifts on the second floor|In the café|Near the car park',
'''C|Could you tell me where ___?|the lifts are|are the lifts;the lifts is|Прямой порядок.
T|Do you know which floor the clinic ___ on? (is/are)|is||Clinic is.
O|Собери косвенный вопрос о регистрации.|Could you tell me where I should register||Subject + should.
C|I do not know which corridor ___.|I should take|should I take;I take should|Прямой порядок.
T|Could you tell me where the desk ___? (is/are)|is||Desk is.
O|Собери вопрос о времени встречи.|Do you know when the appointment starts||Subject + verb.''',
'''C|Could you tell me when ___?|the building opens|does the building open;opens the building|В косвенном вопросе без does.
T|Do you know where the toilets ___? (is/are)|are||Plural subject.
T|Переведи: Не могли бы сказать, где выход?|Could you tell me where the exit is||Прямой порядок слов.''',
'Ask for directions to a fictional department.|Repeat and confirm the floor and room number.|Ask for an accessible route without making assumptions.|Give clear directions using landmarks.|Role-play an information desk conversation.',
'Write directions from the main entrance to a waiting room.|Write three polite indirect questions about a building.|Write a short message confirming an appointment location.',
'Could you tell me where the outpatient desk is? Do you know whether I need to register first?','Получить и подтвердить маршрут с помощью косвенных вопросов.','corridor /ˈkɒrɪdɔː/; outpatient /ˈaʊtpeɪʃənt/; accessible /əkˈsesəbəl/','Could you tell me where the reception desk is? It is opposite the lifts.')
lesson(117,'Discussing a change of plans','Обсуждение изменения планов','Объяснить альтернативный план и условия, при которых он понадобится.','First conditional','If + Present Simple, will + базовый глагол выражает реальное возможное условие. Можно использовать can в главной части.','If the weather changes, we will stay indoors.','В условной части обычно не ставь will: if it rains, not if it will rain.',
'''a change of plans|изменение планов
a weather forecast|прогноз погоды
an indoor activity|занятие в помещении
a backup plan|запасной план
a meeting point|место встречи
a flexible booking|гибкое бронирование
a cancellation deadline|срок отмены
a final decision|окончательное решение
a group message|сообщение группе
a revised itinerary|изменённый маршрут''',
'''If the weather improves, we will go outside.|Если погода улучшится, мы пойдём на улицу.
We need a backup plan in case it rains.|Нужен запасной план на случай дождя.
If the museum is open, we can visit it instead.|Если музей открыт, можем посетить его вместо этого.
Let's make the final decision tomorrow morning.|Давайте примем окончательное решение завтра утром.
Can everyone reach the new meeting point?|Все смогут добраться до нового места встречи?
The booking can be changed until Friday.|Бронирование можно изменить до пятницы.
If the bus is late, I will send you a message.|Если автобус опоздает, я отправлю сообщение.
Please check the opening hours before we leave.|Проверьте часы работы перед выездом.
We can keep the same lunch reservation.|Можем сохранить ту же бронь на обед.
I will share the revised plan with the group.|Я отправлю группе изменённый план.''',
'''Jules|The forecast says it may rain on Saturday.|По прогнозу в субботу возможен дождь.
Owen|If it rains, we will need an indoor activity.|Если пойдёт дождь, понадобится занятие в помещении.
Jules|What about visiting the local museum?|Как насчёт посещения местного музея?
Owen|Good idea. If it is open, we can go there.|Хорошая идея. Если он открыт, можем туда пойти.
Jules|Should we cancel the outdoor booking now?|Нужно сейчас отменить бронь на улице?
Owen|No, we can change it until Friday evening.|Нет, можем изменить её до вечера пятницы.
Jules|I'll check the forecast again on Friday.|В пятницу снова проверю прогноз.
Owen|And I'll send the final plan to everyone.|А я отправлю всем окончательный план.''',
'''A group of friends is planning a Saturday visit to a garden near their town. They have reserved a guided walk, but the weather forecast suggests that there may be heavy rain. Instead of cancelling everything immediately, the group discusses an alternative. Jules suggests visiting a local museum if the weather is unsuitable. Owen checks whether the museum will be open and whether everyone can reach it by public transport.

The friends discover that they can change their outdoor booking until Friday evening. They agree to check the forecast again on Friday afternoon. If the weather looks good, they will keep the original plan. If it looks bad, they will visit the museum instead. They decide to keep their lunch reservation because the restaurant is close to both places. Owen will send one clear message with the final meeting point and time.''',
'''What have the friends reserved?|A guided garden walk|A hotel room|A cooking class
What alternative do they consider?|A museum visit|A flight abroad|A night at a station
When can they change the booking until?|Friday evening|Saturday evening|Monday morning
Why can they keep the lunch reservation?|The restaurant is close to both places|They have no alternative transport|The museum serves lunch only''',
'When will Jules check the forecast again?|Friday|Sunday|Saturday night',
'''C|If it ___ tomorrow, we will stay inside.|rains|will rain;rain|If + Present Simple.
T|If the shop opens early, I will ___ there. (go)|go||Will + base.
O|Собери условие о задержке.|If the bus is late I will call||If + Present; will + base.
C|If the museum is closed, we ___ visit the gallery.|can|can to;are can|Can + base.
T|If she ___ the booking, we will receive an email. (confirm)|confirms||She confirms.
O|Собери план на случай хорошей погоды.|If it is sunny we will walk||Реальное условие.''',
'''C|If the parcel arrives today, we ___ collect it tomorrow.|will|will to;are will|Will + base.
T|If the library ___ closed, we can study at home. (be)|is||If + Present.
T|Переведи: Если поезд опоздает, я позвоню.|If the train is late I will call|If the train is late I'll call|First conditional.''',
'Describe a plan and an alternative if the weather changes.|Ask a friend what they will do if the bus is late.|Agree on a deadline for a final decision.|Explain why one booking can remain unchanged.|Give a short update to a fictional group.',
'Write a group message with plan A and plan B.|Write a conditional instruction for a late arrival.|Write a short cancellation request that gives the reason.',
'If the weather changes, we will visit the museum. I will send a message when we have made a decision.','Предложить альтернативы и сформулировать реальные условия.','forecast /ˈfɔːkɑːst/; itinerary /aɪˈtɪnərəri/; alternative /ɔːlˈtɜːnətɪv/','If it rains on Saturday, we will visit the museum instead.')

lesson(118,'Writing a message to a neighbour','Письменное обращение к соседу','Вежливо попросить об изменении поведения и предложить взаимоприемлемое решение.','Would / could + polite request','Would it be possible to…? и Could you…? смягчают просьбу. Would rather + base выражает предпочтение.','Would it be possible to keep the noise down? / I would rather discuss it calmly.','Не путай could you + base и would it be possible to + base.',
'''a shared hallway|общий коридор
a noise complaint|жалоба на шум
a quiet period|период тишины
a considerate neighbour|внимательный сосед
a polite reminder|вежливое напоминание
a common entrance|общий вход
a reasonable request|разумная просьба
a mutual agreement|взаимная договорённость
a specific example|конкретный пример
a friendly note|дружелюбная записка''',
'''Could we discuss the noise in the hallway?|Можем обсудить шум в коридоре?
Would it be possible to keep the volume lower?|Можно сделать громкость поменьше?
I understand that evenings can be busy.|Понимаю, что вечера бывают занятыми.
The noise was particularly noticeable after ten.|Шум был особенно заметен после десяти.
I would rather discuss this calmly.|Я предпочёл бы обсудить это спокойно.
Could you let me know what works for you?|Сообщите, какой вариант вам подходит.
I hope we can find a reasonable solution.|Надеюсь, найдём разумное решение.
Please keep the common entrance clear.|Пожалуйста, оставляйте общий вход свободным.
Thank you for taking the time to read this.|Спасибо, что нашли время прочитать это.
Let's agree on a convenient time to talk.|Давайте согласуем удобное время для разговора.''',
'''Rita|Hi, could we talk for a moment about the hallway?|Привет, можем немного поговорить о коридоре?
Nick|Of course. Is there a problem?|Конечно. Есть проблема?
Rita|The music was quite loud after ten yesterday.|Вчера после десяти музыка была довольно громкой.
Nick|I'm sorry. We did not realise you could hear it.|Извини. Мы не знали, что ты её слышишь.
Rita|Would it be possible to lower the volume in the evening?|Можно уменьшать громкость вечером?
Nick|Yes, that seems reasonable.|Да, это разумно.
Rita|Thanks. I would rather talk directly than leave an angry note.|Спасибо. Предпочитаю поговорить напрямую, а не оставлять сердитую записку.
Nick|I appreciate that. Please let me know if it happens again.|Ценю это. Сообщи, если повторится.''',
'''Rita lives in a building with a shared hallway. On several evenings, she has heard loud music from a nearby flat after ten. She decides to speak to her neighbour rather than make assumptions about the reason for the noise. Before contacting him, she writes a short note with one specific example and a clear request. She avoids personal criticism and says that she would prefer a calm conversation.

Her neighbour Nick explains that he did not realise the sound could be heard in other flats. Rita asks whether it would be possible to lower the volume later in the evening. Nick agrees and asks her to let him know if the problem happens again. Rita thanks him for listening. They do not need a long argument because they have discussed a concrete situation and agreed on a practical change.''',
'''What has Rita heard after ten?|Loud music|A fire alarm|A telephone call
Why does she prepare a note?|To give a concrete example and request|To insult her neighbour|To cancel a meeting
What does Nick explain?|He did not realise others could hear the music|He has moved out|He never plays music
What do they agree on?|Lower volume in the evening|A different hallway colour|A weekly party''',
'How does Rita prefer to discuss the problem?|Directly and calmly|Through an angry note|Without talking at all',
'''C|Would it be possible ___ the music down?|to turn|turn;turning|Possible to + infinitive.
T|Could you ___ the entrance clear? (keep)|keep||Could + base.
O|Собери вежливую просьбу о разговоре.|Could we talk about this tomorrow||Could + base.
C|I would rather ___ this in person.|discuss|to discuss;discussing|Would rather + base.
T|Would it be possible ___ earlier? (meet)|to meet||Possible to.
O|Собери сообщение о предпочтении.|I would rather speak calmly||Would rather + base.''',
'''C|Could you ___ the door gently?|close|to close;closing|Could + base.
T|Would it be possible ___ a quieter time? (choose)|to choose||Possible to.
T|Переведи: Я предпочёл бы поговорить завтра.|I would rather talk tomorrow|I'd rather talk tomorrow|Would rather + base.''',
'Explain a fictional shared-space problem without personal criticism.|Make a polite request using would it be possible.|Offer a reasonable alternative to a neighbour.|Respond calmly to an apology.|Summarise a mutual agreement in one sentence.',
'Write a polite note about a shared-space problem.|Write a friendly reply agreeing to a reasonable request.|Rewrite a harsh fictional complaint as a neutral request.',
'Could we discuss the noise? Would it be possible to keep the volume lower after ten?','Отделить наблюдение от оценки, сформулировать конкретную вежливую просьбу.','considerate /kənˈsɪdərət/; reasonable /ˈriːzənəbəl/; appreciate /əˈpriːʃieɪt/','Would it be possible to lower the volume? I would rather discuss this calmly.')

lesson(119,'Describing progress after a month','Описание прогресса за месяц','Рассказать о достижениях, трудностях и следующей учебной цели.','Present Perfect with for and since','For обозначает длительность, since — начальную точку; have/has + V3 для состояния или результата, связанного с настоящим.','I have studied for four weeks. / I have used this notebook since May.','Не говори since four weeks: это длительность, нужен for.',
'''a learning milestone|учебный рубеж
a revision habit|привычка повторять
a progress record|запись прогресса
a personal challenge|личная трудность
a vocabulary gap|пробел в словарном запасе
a confidence gain|рост уверенности
a regular routine|регулярный распорядок
a listening target|цель по аудированию
a realistic goal|реалистичная цель
a progress reflection|размышление о прогрессе''',
'''I have studied English for four weeks.|Я изучаю английский четыре недели.
I have used this notebook since the start of the month.|Я пользуюсь этой тетрадью с начала месяца.
My reading has become easier.|Читать стало легче.
I still have difficulty with fast conversations.|Мне всё ещё сложно понимать быстрые разговоры.
I have kept a record of useful phrases.|Я веду записи полезных фраз.
I can explain more things in English now.|Теперь могу объяснить больше вещей по-английски.
My next goal is to practise longer answers.|Следующая цель — практиковать более длинные ответы.
I have not finished all the listening tasks yet.|Я ещё не закончил все задания по аудированию.
I would like to review the grammar from last week.|Я хотел бы повторить грамматику прошлой недели.
I will compare my next recording with this one.|Сравню следующую запись с этой.''',
'''Tutor|How long have you followed your study routine?|Как давно ты следуешь учебному распорядку?
Learner|I have followed it for four weeks.|Я следую ему четыре недели.
Tutor|What has become easier since you started?|Что стало легче с начала занятий?
Learner|I can read short articles more quickly now.|Теперь быстрее читаю короткие статьи.
Tutor|What is still difficult for you?|Что всё ещё трудно?
Learner|I struggle with fast dialogues and longer answers.|Мне трудно понимать быстрые диалоги и давать длинные ответы.
Tutor|What will you focus on next month?|На чём сосредоточишься в следующем месяце?
Learner|I'll practise listening and record a short answer each week.|Буду практиковать аудирование и записывать короткий ответ каждую неделю.''',
'''After four weeks of regular study, Emma looks back at her English learning diary. She has written a few sentences after most lessons and kept a list of words that she often forgets. At the beginning of the month, she needed a dictionary for nearly every paragraph. She can now understand the main idea of many short texts without looking up every word. However, she still finds fast conversations difficult.

Emma does not want to judge her progress by the number of lessons alone. She compares two short pieces of writing and notices that she uses a wider range of phrases in the newer one. She also listens to an earlier recording of herself speaking. For the next month, she chooses a realistic goal: practise listening regularly and give one longer spoken answer each week. She plans to review the results later rather than assume that she has reached a particular level.''',
'''What does Emma keep after lessons?|A learning diary and word list|A train timetable|A list of shops
What has become easier?|Understanding short texts|Understanding every fast conversation|Writing legal documents
What does she compare?|Two pieces of writing|Two phone prices|Two dictionaries
What is her next goal?|Regular listening and longer spoken answers|Stop practising speaking|Learn every word in one day''',
'What will the learner record each week?|A short answer|A full film|A list of prices',
'''C|I have kept this diary ___ four weeks.|for|since;ago|For + duration.
T|She has studied here ___ September. (since/for)|since||Since + starting point.
O|Собери сообщение о длительности обучения.|We have studied for three months||Have + V3 + for.
C|He has used this app ___ the beginning of June.|since|for;during ago|Since + начало.
T|They have ___ their vocabulary. (improve)|improved||Have + V3.
O|Собери вопрос о длительности.|How long have you studied English||How long + Present Perfect.''',
'''C|I have known this teacher ___ two years.|for|since;last|For + длительность.
T|We have lived here ___ 2020. (since/for)|since||Since + точка отсчёта.
T|Переведи: Я учусь здесь уже шесть месяцев.|I have studied here for six months|I have been studying here for six months|For + длительность; Continuous также допустимо.''',
'Describe a skill that has improved since you started.|Explain one difficulty without calling it a failure.|Compare an earlier and a newer sample of your work.|Set a measurable learning target for next month.|Ask a partner how long they have studied English.',
'Write a reflection on four weeks of fictional language study.|Write a plan with two measurable goals and a review date.|Write five sentences using for and since about learning.',
'I have studied for four weeks. Since I started, my reading has become easier.','Описать наблюдаемые изменения и следующий измеримый шаг, не утверждая неподтверждённый уровень.','milestone /ˈmaɪlstəʊn/; reflection /rɪˈflekʃən/; vocabulary /vəˈkæbjələri/','I have studied English for four weeks. My reading has become easier since I started.')

lesson(120,'A practical month-four review','Практическое повторение четвёртого месяца','Провести связный разговор, сравнить альтернативы и сформулировать следующий шаг в незнакомой бытовой ситуации.','A2 review: questions, comparison, present result','Для вопроса используй подходящий вспомогательный глагол, для сравнения — than, для актуального результата — have/has + V3. Условия: if + Present.','Have you confirmed the booking? / This option is cheaper than the other one.','Не смешивай независимые конструкции: did + base, have + V3, if + Present.',
'''a training event|учебное мероприятие
a course booking|бронирование курса
a revised schedule|изменённое расписание
a travel arrangement|организация поездки
a confirmation code|код подтверждения
a budget option|экономичный вариант
a practical requirement|практическое требование
a contact person|контактное лицо
a decision deadline|срок принятия решения
a written summary|письменное резюме''',
'''Have you received the revised schedule?|Вы получили изменённое расписание?
Could you tell me where the meeting room is?|Не могли бы сказать, где переговорная?
The afternoon session is cheaper than the morning one.|Дневное занятие дешевле утреннего.
If the train is delayed, I will contact the organiser.|Если поезд задержится, свяжусь с организатором.
I have checked the course booking already.|Я уже проверил запись на курс.
Does the fee include the training materials?|В стоимость входят учебные материалы?
Would it be possible to change the date?|Можно изменить дату?
We need enough time to reach the venue.|Нужно достаточно времени, чтобы добраться до места.
I will send a written summary after our discussion.|После обсуждения отправлю письменное резюме.
Let's confirm the final arrangements before leaving.|Давайте подтвердим окончательные договорённости перед выездом.''',
'''Hugo|Have you received the updated training schedule?|Ты получил обновлённое расписание курса?
Ella|Yes. The morning session has moved to another room.|Да. Утреннее занятие перенесли в другой кабинет.
Hugo|Is the afternoon session still available?|Дневное занятие ещё доступно?
Ella|Yes, and it is cheaper than the morning one.|Да, и оно дешевле утреннего.
Hugo|Could you tell me whether the materials are included?|Не могла бы сказать, входят ли материалы?
Ella|They are included in both sessions.|Они входят в оба занятия.
Hugo|If we choose the afternoon, we will have more time to travel.|Если выберем дневное, будет больше времени на дорогу.
Ella|Good. I'll ask the organiser to confirm the change.|Хорошо. Попрошу организатора подтвердить изменение.''',
'''Ella and Hugo have booked a one-day training event in another town. A week before the event, the organiser sends a revised schedule. The morning group will meet in a different room, and the afternoon group still has a few available places. Ella and Hugo compare the two options. The afternoon session is slightly cheaper and gives them more time to travel, but they want to check whether the course content is the same.

Ella contacts the organiser with three short questions about the fee, the included materials and the location. The organiser confirms that both sessions cover the same content and that the afternoon group starts at two. Hugo checks the train timetable and suggests changing the booking. If the train is delayed, they will contact the organiser. Ella sends a final message confirming their choice and keeps a copy of the new schedule. They have made the decision by checking facts, not by guessing.''',
'''Why do they compare the sessions?|The schedule changed and another session is available|They have forgotten the event topic|The event has been cancelled
What is one advantage of the afternoon?|More travel time|Different course content|Free transport
What time does the afternoon group start?|Two|Ten|Five
What does Ella keep?|The new schedule|Someone else's ticket|A restaurant menu''',
'What is included in both sessions?|Training materials|A hotel stay|A taxi journey',
'''C|Have you ___ the new schedule? (receive)|received|receive;receiving|Have + V3.
T|Did she ___ the booking yesterday? (confirm)|confirm||Did + base.
O|Собери косвенный вопрос о месте.|Could you tell me where the room is||Прямой порядок в косвенном вопросе.
C|The afternoon session is ___ than the morning one.|cheaper|more cheaper;cheap enough than|Comparative + than.
T|If the organiser ___ today, we will decide. (reply)|replies||If + Present.
O|Собери фразу о достаточном времени.|We have enough time to travel||Enough + noun.''',
'''C|If our train ___ on time, we will reach the centre before lunch.|arrives|will arrive;arrive|If + Present Simple.
T|Could you tell me when the workshop ___? (start)|starts||Прямой порядок.
T|Переведи: Мы уже получили подтверждение.|We have already received the confirmation|We've already received the confirmation|Present Perfect.''',
'Retell the training event decision in your own words.|Ask an organiser three questions using different structures.|Compare two alternative sessions with reasons.|Explain a backup plan in case travel is delayed.|Give a ninety-second summary of your learning goals for the next month.',
'Write an email confirming a revised training booking.|Write a comparison of two fictional schedules and your decision.|Write a short self-assessment of four A2 communication skills.',
'We have received the revised schedule. The afternoon option is cheaper, and if we choose it, we will have more time to travel.','Справиться с новой бытовой задачей, задавая вопросы, сравнивая варианты и обосновывая решение.','confirmation /ˌkɒnfəˈmeɪʃən/; venue /ˈvenjuː/; arrangement /əˈreɪndʒmənt/','We have received the new schedule. If the train is late, we will contact the organiser.')

if __name__=='__main__':
 (ROOT/'data/curriculum/month04-2.json').write_text(json.dumps(lessons,ensure_ascii=False,indent=2)+'\n')
