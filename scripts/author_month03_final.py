#!/usr/bin/env python3
"""Authored days 81–90. No generated prose; helper only serializes lesson fields."""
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
lesson(81,'A ferry across the river','Паром через реку','Уточнить расписание парома, место посадки и время возвращения.','Timetables: Present Simple','Present Simple используется для расписания: The ferry leaves at nine. Вопрос: What time does it leave? После does глагол без -s. Предлог at обозначает точное время, on — день. Для личной договорённости можно сказать We are meeting at nine; это не расписание.','The ferry leaves at 9. / Does it leave at 9?','The last ferry leaves at six.','Не говори Does the ferry leaves.',
'''a ferry crossing|переправа на пароме
a boarding point|место посадки
a return crossing|обратная переправа
a departure board|табло отправлений
a ticket booth|билетная касса
a riverside path|тропа вдоль реки
a single ticket|билет в одну сторону
a return ticket|билет туда и обратно
a scheduled departure|отправление по расписанию
a delay notice|сообщение о задержке''',
'''What time does the first ferry leave?|Во сколько отправляется первый паром?
Does the return ticket include both crossings?|Включает ли обратный билет обе переправы?
Where is the boarding point?|Где место посадки?
The next ferry leaves at half past ten.|Следующий паром отправляется в половине одиннадцатого.
Is there a later crossing?|Есть ли более поздняя переправа?
We are meeting by the ticket booth.|Мы встречаемся у кассы.
I'd like two return tickets, please.|Мне два билета туда и обратно, пожалуйста.
How long does the crossing take?|Сколько длится переправа?
Let's check the departure board again.|Давай ещё раз проверим табло отправлений.
We need to be back before six.|Нам нужно вернуться до шести.''',
'''Visitor|What time does the next ferry leave?|Во сколько отправляется следующий паром?
Clerk|It leaves at half past ten.|Он отправляется в половине одиннадцатого.
Visitor|How long does the crossing take?|Сколько длится переправа?
Clerk|About twenty minutes in normal conditions.|Около двадцати минут при обычных условиях.
Visitor|Does the return ticket include any ferry back today?|Билет туда и обратно действует на любой обратный паром сегодня?
Clerk|Yes, but the last one leaves at six.|Да, но последний отправляется в шесть.
Visitor|Where do we board?|Где посадка?
Clerk|At the small pier beside the ticket booth.|У небольшого причала рядом с кассой.''',
'''Nora and Pavel want to visit a small village across the river. They arrive at the ferry office at ten fifteen and look at the departure board. The next crossing leaves at half past ten, so they have enough time to buy tickets and walk to the pier. Nora asks whether the return ticket is valid for any crossing later that day. The clerk says it is, but the last ferry leaves the village at six.

The friends decide to spend most of the afternoon on the other side. They plan to follow the riverside path, have lunch near the village square and return on the ferry at five. Pavel writes the last departure time in his phone because he does not want to rely on his memory. If the service changes, the office will post a notice on the board. Before they leave the village, they will check the current timetable again.''',
'''When do they arrive at the ferry office?|At 10:15|At 10:30|At 6:00|0
Why do they buy a return ticket?|It includes both crossings|It includes a meal|It guarantees a private ferry|0
What time is the last departure?|Five|Six|Ten|1
Why does Pavel write the time down?|To remember the last ferry|To change the timetable|To contact the mayor|0''',
'Where do visitors board?|At the village square|At the small pier beside the booth|At the bus station|1',
[C('The ferry ___ at ten every weekday.','leave|leaves|leaving',1,'Расписание: third person singular.'),T('What time ___ the last ferry leave?','does','Does + base verb.'),O('Спроси, во сколько начинается переправа.','What time does the crossing start','Вопрос с does.'),C('The crossing takes ___ twenty minutes.','about|on|at',0,'About означает примерно.'),T('Complete: We are meeting ___ the ticket booth.','at|by','At/by указывают место встречи.'),O('Сообщи: последний паром отправляется в шесть.','The last ferry leaves at six','At + точное время.')],
[C('Which sentence describes a timetable?','The boat leaves at noon.|The boat leaving at noon.|The boat leave at noon.',0,'Present Simple для расписания.'),T('How long ___ the journey take?','does','После does начальная форма.'),O('Спроси о более поздней переправе.','Is there a later crossing','There is / are.')],
'Ask a clerk for two return tickets.|Explain the difference between the next and last departures.|Retell the travel plan using three time expressions.|Ask about a possible delay.|Compare a fixed timetable with a personal arrangement.',
'Write a 60–80 word message arranging a river trip with exact times.|Write three timetable questions and two statements.|Write a short update if the planned crossing is cancelled; ask for an alternative.',
'Our ferry leaves at half past ten. Let’s meet by the ticket booth at ten fifteen. We need to check the return timetable before we leave the village.','Задать три вопроса о расписании и правильно назвать время отправления, прибытия и возвращения.','Ferry /ˈferi/; pier /pɪə(r)/. Прочитай half past ten с ударением на ten.','The next ferry leaves at half past ten. The last return crossing leaves at six.')
lesson(82,'Renting bicycles for an afternoon','Прокат велосипедов на полдня','Уточнить условия проката и сравнить варианты без лишних расходов.','Have to / don’t have to / mustn’t','Have to + глагол обозначает обязанность. Don’t have to — отсутствие необходимости, а mustn’t — запрет. Вопрос Does the price include a helmet? и Do we have to return it by five? позволяют проверить условия, а не угадывать.','Do we have to ...? / We don’t have to ... / We mustn’t ...','You don’t have to pay for a separate lock.','Don’t have to не значит mustn’t.',
'''a bicycle rental shop|пункт проката велосипедов
a rental period|срок проката
a refundable deposit|возвратный залог
a bicycle lock|велосипедный замок
a cycle path|велосипедная дорожка
a rental agreement|договор проката
a return deadline|крайний срок возврата
a puncture|прокол шины
a spare helmet|запасной шлем
an hourly rate|почасовая ставка''',
'''Do we have to leave a deposit?|Нужно ли оставлять залог?
Is a lock included in the price?|Входит ли замок в стоимость?
We don't have to rent the bikes all day.|Нам не обязательно брать велосипеды на весь день.
What happens if we return them late?|Что будет, если мы вернём их поздно?
I'd like to read the agreement first.|Я хотел бы сначала прочитать договор.
We mustn't leave them unlocked.|Нельзя оставлять их незапертыми.
Is there a suitable route for beginners?|Есть ли подходящий маршрут для начинающих?
The half-day rate is enough for us.|Нам достаточно тарифа на полдня.
Could you show me the return time in writing?|Можешь показать мне срок возврата в письменном виде?
Let's check what the price includes.|Давай проверим, что входит в стоимость.''',
'''Sam|Do we have to rent the bikes for a whole day?|Нам обязательно брать велосипеды на целый день?
Clerk|No, there is a four-hour rate as well.|Нет, есть также тариф на четыре часа.
Sam|Do we have to pay extra for the locks?|Нужно ли доплачивать за замки?
Clerk|No, the locks are included.|Нет, замки включены в стоимость.
Sam|When do we have to bring the bikes back?|Когда нам нужно вернуть велосипеды?
Clerk|By five o'clock, please.|До пяти часов, пожалуйста.
Sam|Could you write that on our agreement?|Можешь написать это в нашем договоре?
Clerk|Of course. Here are the rental details.|Конечно. Вот условия проката.''',
'''Sam and Leah are spending an afternoon in a town with several cycle paths. At the rental shop, they find two prices: one for four hours and another for the whole day. They only have the afternoon free, so Sam asks if they have to pay for the full day. The clerk explains that four hours will be sufficient for the route they have chosen. The price includes a lock for each bike, and they can ask for helmets at the counter.

Leah reads the written agreement before paying. It says that the bikes must be returned by five o’clock and must not be left unlocked. She asks how to contact the shop if they have a puncture. The clerk writes the contact details on the rental receipt. They decide on a short route that leaves plenty of time to return. They will not assume that another rental business has the same conditions.''',
'''Why do they choose four hours?|They only have the afternoon free|They plan to travel overnight|The full day is free|0
What is included in the price?|A hotel room|Locks|Lunch|1
What is the return deadline?|Five o'clock|Four hours after closing|Nine o'clock|0
What does Leah ask about?|A puncture|A train ticket|A weather forecast|0''',
'What does the clerk agree to write down?|The route map|The return time|The weather report|1',
[C('You ___ leave the bikes unlocked: it is forbidden.','don’t have to|mustn’t|can',1,'Mustn’t = запрет.'),T('We ___ have to rent them all day; four hours is enough.','don’t|do not','Нет необходимости.'),O('Спроси, нужен ли залог.','Do we have to leave a deposit','Do + subject + have to.'),C('The lock is included, so we ___ pay extra for it.','mustn’t|don’t have to|have to',1,'Included means no extra obligation.'),T('When ___ the bikes have to be returned?','do','Plural subject bikes: do.'),O('Спроси, что включено в стоимость.','What does the price include','Does + base include.')],
[C('Which means there is no obligation?','You mustn’t book.|You don’t have to book.|You have to book.',1,'Отсутствие необходимости.'),T('It is forbidden to park here: You ___ park here.','mustn’t|must not|mustn\'t','Must not expresses prohibition.'),O('Спроси о письменном договоре.','Could I read the agreement first','Could + I + base form.')],
'Role-play a rental clerk and customer.|Explain three conditions of a fictional rental.|Compare four hours with a full day.|Ask how to contact the shop.|Explain mustn’t versus don’t have to in your own words.',
'Write a message to a friend explaining three rental conditions.|Write four questions to ask before renting.|Write a short note asking a clerk to clarify a late return fee.',
'We don’t have to rent the bikes all day. The locks are included, but we have to return the bikes by five. Let’s read the agreement.','Различить обязанность, отсутствие обязанности и запрет; задать минимум четыре вопроса о договоре.','Rental /ˈrentəl/; deposit /dɪˈpɒzɪt/. Выдели смысловой контраст mustn’t и don’t have to.','We do not have to pay for the locks. We have to return the bikes by five.')
lesson(83,'A rainy afternoon at the visitor centre','Дождливый день в туристическом центре','Описать текущую погоду, предложить план Б и объяснить выбор.','Going to vs will','Be going to + глагол — намерение, сформированное до речи, или прогноз по видимым признакам. Will + глагол — решение в момент разговора, обещание, предположение. В реальной речи возможны оба варианта, но контекст показывает, когда решение принято.','We are going to ... / I’ll ...','Look at the clouds. It’s going to rain.','Не забывай be перед going to.',
'''a visitor centre|туристический информационный центр
a rain shower|кратковременный дождь
a covered walkway|крытая дорожка
a weather warning|предупреждение о погоде
a local map|местная карта
a craft exhibition|выставка ремёсел
a backup plan|запасной план
a waterproof jacket|непромокаемая куртка
a sheltered bench|скамейка под навесом
a temporary closure|временное закрытие''',
'''Look at those dark clouds.|Посмотри на эти тёмные облака.
It's going to rain soon.|Скоро пойдёт дождь.
We are going to visit the garden tomorrow instead.|Мы собираемся посетить сад завтра вместо этого.
I'll ask at the visitor centre.|Я спрошу в туристическом центре.
Is there an indoor exhibition nearby?|Есть ли поблизости выставка в помещении?
We can wait under the covered walkway.|Мы можем подождать под крытой дорожкой.
The outdoor tour may be cancelled.|Экскурсию на открытом воздухе могут отменить.
I'll send you the new meeting point.|Я пришлю тебе новое место встречи.
We don't have to decide right now.|Нам необязательно решать прямо сейчас.
Let's keep the backup plan simple.|Давай оставим запасной план простым.''',
'''Mia|Look at those clouds. It's going to rain.|Посмотри на облака. Скоро пойдёт дождь.
Owen|We were going to visit the garden today.|Мы собирались посетить сад сегодня.
Mia|I'll ask about indoor activities at the visitor centre.|Я спрошу в туристическом центре о занятиях в помещении.
Owen|Good idea. Is there a craft exhibition nearby?|Хорошая идея. Есть ли поблизости выставка ремёсел?
Mia|Yes, the leaflet says it opens at eleven.|Да, в буклете сказано, что она открывается в одиннадцать.
Owen|Then we'll go there first.|Тогда сначала пойдём туда.
Mia|I'll message our friends about the new plan.|Я напишу друзьям о новом плане.
Owen|Let's check the garden timetable for tomorrow.|Давай проверим расписание сада на завтра.''',
'''Mia and Owen planned to spend the afternoon in a large public garden. When they arrive in town, dark clouds are gathering above the hills. They have light jackets but do not want to spend hours outside in heavy rain. Mia looks at the clouds and says that it is going to rain. They decide to visit the local visitor centre before walking to the garden.

Inside the centre, an assistant gives them a leaflet about a craft exhibition in a former railway building. The exhibition opens at eleven and is within walking distance. Owen decides to go there first, and Mia offers to send a message to their friends. They do not cancel the whole weekend. Instead, they move the garden visit to the following day and plan to check the latest information before setting off. Their alternative is flexible and does not depend on a single prediction about the weather.''',
'''What was their original plan?|Visit a garden|Rent a car|Visit a railway museum|0
Why do they go to the visitor centre?|To find an indoor alternative|To buy umbrellas online|To catch a ferry|0
Where is the exhibition?|In a former railway building|In the garden|At the airport|0
What happens to the garden visit?|They move it to the next day|They cancel every trip|They visit it at night|0''',
'Who offers to message their friends?|Owen|Mia|The assistant|1',
[C('Look at those clouds. It ___ rain.','is going to|going to|are going to',0,'Видимый признак: is going to.'),T('New decision: I ___ ask at the office.','will|\'ll','Will для решения в момент речи.'),O('Скажи: Мы собираемся посетить сад завтра.','We are going to visit the garden tomorrow','Be going to + base verb.'),C('I have just decided: I ___ take the indoor tour.','will|am|going',0,'Решение принято сейчас.'),T('They ___ going to check the forecast.','are','They + are.'),O('Предложи проверить расписание на завтра.','Let’s check the timetable for tomorrow','Let’s + base.')],
[C('Which describes an existing intention?','I am going to visit tomorrow; I planned it yesterday.|I going visit.|I am going visit.',0,'Be going to.'),T('Promise: I ___ send the new address.','will|\'ll','Will + base form.'),O('Скажи, что дождь скоро начнётся.','It is going to rain soon','Is going to + base.')],
'Describe a visible weather change.|Offer two indoor alternatives.|Tell a friend what you decided just now.|Explain your original plan and the new one.|Ask an information assistant about opening hours.',
'Write a 70-word message changing a weekend plan due to rain.|Write a two-column list of existing intentions and new decisions, three sentences each.|Write a short inquiry about an indoor exhibition.',
'It’s going to rain, so we’re going to visit the garden tomorrow. I’ll ask about an indoor exhibition and send you the new plan.','Объяснить исходное намерение и два новых решения; различить going to и will по контексту.','Cloud /klaʊd/, crowded /ˈkraʊdɪd/. Сокращения I’ll и it’s произносятся слитно.','It is going to rain. I will ask about an indoor exhibition.')
lesson(84,'Finding a quiet campsite','Поиск тихого места в кемпинге','Сравнить удобства и уточнить, что находится на территории.','There is / are; some / any','There is + единственное число или неисчисляемое, there are + множественное. В вопросе is/are переносится вперёд. Some обычно в утвердительных предложениях, any — в вопросах и отрицаниях; при предложении или просьбе возможно some. Не путай наличие с местоположением конкретного объекта.','Is there ...? / Are there any ...?','Are there any quiet pitches near the trees?','Не говори There is two showers.',
'''a campsite pitch|место для палатки в кемпинге
a reception hut|будка администратора
a shared shower block|общий душевой блок
a washing-up area|место для мытья посуды
a quiet zone|тихая зона
a drinking-water point|пункт питьевой воды
a waste collection point|место сбора мусора
a picnic table|стол для пикника
a booking confirmation|подтверждение бронирования
a campsite map|карта кемпинга''',
'''Is there a drinking-water point nearby?|Есть ли поблизости пункт питьевой воды?
Are there any quiet pitches left?|Остались ли тихие места для палаток?
There are two shared shower blocks.|Есть два общих душевых блока.
There isn't a shop on the campsite.|На территории кемпинга нет магазина.
Could we see the campsite map?|Можем посмотреть карту кемпинга?
I'd prefer a pitch away from the road.|Я предпочёл бы место подальше от дороги.
Are there any picnic tables in that area?|Есть ли в той зоне столы для пикника?
There is some space beside the trees.|Рядом с деревьями есть немного места.
Where is the reception hut?|Где находится будка администратора?
Let's confirm what is included.|Давай подтвердим, что входит в стоимость.''',
'''Guest|Are there any quiet pitches near the trees?|Есть ли тихие места рядом с деревьями?
Host|Yes, there are two available in the quiet zone.|Да, два свободных места есть в тихой зоне.
Guest|Is there a drinking-water point nearby?|Есть ли поблизости пункт питьевой воды?
Host|Yes, it's beside the shower block.|Да, он рядом с душевым блоком.
Guest|Are there any shops on the campsite?|Есть ли магазины на территории кемпинга?
Host|No, but there is a small shop in the village.|Нет, но в деревне есть небольшой магазин.
Guest|Could we see the map before choosing?|Можем посмотреть карту, прежде чем выбрать?
Host|Of course. These two pitches are marked in green.|Конечно. Эти два места обозначены зелёным.''',
'''Jo and Mark arrive at a campsite in the early afternoon. They have booked a standard tent pitch but have not chosen its exact location. The host shows them a map. There are two available places in a quiet area near the trees and one place closer to the road. Jo asks whether there is a drinking-water point nearby. The host points to a symbol next to the shared shower block.

Mark checks the map again because they will need somewhere to buy food. There is no shop on the campsite, but a small shop in the village is within walking distance. They choose a quiet pitch and ask about the facilities included in their booking. The host gives them a printed confirmation with the pitch number. Before carrying their bags from the entrance, they check that the place on the map matches the number on their confirmation. They now know where the facilities are without needing to make assumptions.''',
'''How many quiet places are available?|One|Two|Three|1
Where is the water point?|Beside the shower block|At the road|In the village shop|0
What is not on the campsite?|A shop|A shower block|A quiet area|0
Why do they check the confirmation?|To match the pitch number|To buy a second tent|To change villages|0''',
'What colour marks the two pitches?|Blue|Green|Red|1',
[C('There ___ two showers near reception.','is|are|be',1,'Plural showers → are.'),T('Is there ___ water point nearby?','a','A point is singular.'),O('Спроси, есть ли тихие места.','Are there any quiet pitches','Are there + plural.'),C('There are not ___ shops on the site.','some|any|a',1,'Any in a negative sentence.'),T('There ___ some space next to the trees.','is','Space is uncountable here.'),O('Скажи, где будка администратора.','The reception hut is near the entrance','Concrete object location uses the.')],
[C('Which question asks about availability?','Are there any picnic tables?|There are any picnic tables?|Is there picnic tables?',0,'Are there + plural.'),T('There ___ a small shop in the village.','is','Singular.'),O('Спроси, есть ли место для мытья посуды.','Is there a washing-up area','Is there + singular.')],
'Describe three facilities on an imaginary campsite map.|Ask about drinking water and showers.|Compare a quiet pitch and one near a road.|Explain what is missing on the site.|Confirm a pitch number with the host.',
'Write a 70–90 word description of a fictional campsite.|Write six questions about facilities using there is/are.|Write a message comparing two places to stay and choose one.',
'There are two quiet pitches near the trees. Is there a water point nearby? We’d like to see the map before choosing.','Употребить is/are с существительными разных типов и задать три вопроса о наличии удобств.','Pitch /pɪtʃ/; beach /biːtʃ/. Отработай короткий и долгий гласные.','There are two quiet pitches near the trees. There is a shop in the village.')
lesson(85,'A visit to a wildlife centre','Посещение центра дикой природы','Уточнить правила посещения и описать наблюдения без предположений.','Can / may / be allowed to','Can употребляется для возможности и разрешения, may — более формально для разрешения или предположения. Be allowed to выражает разрешение: We are allowed to take photos. В отрицании cannot / are not allowed to. Не заменяй правила догадками: ask a member of staff.','Can we ...? / Are we allowed to ...?','Are we allowed to take photographs from here?','После can — базовая форма без to.',
'''a wildlife centre|центр дикой природы
a viewing platform|смотровая площадка
a marked footpath|обозначенная тропа
a visitor notice|информация для посетителей
a pair of binoculars|бинокль
a bird shelter|укрытие для птиц
a quiet viewing area|тихая зона наблюдения
a feeding area|зона кормления
a guide leaflet|информационный буклет
a staff member|сотрудник''',
'''Are visitors allowed to take photos here?|Посетителям разрешено фотографировать здесь?
Can we borrow a pair of binoculars?|Можем взять бинокль напрокат?
We can see the birds from the platform.|Мы можем увидеть птиц со смотровой площадки.
Please follow the marked footpath.|Пожалуйста, следуйте по обозначенной тропе.
Are we allowed to enter that area?|Нам разрешено входить в эту зону?
The guide may know which birds we saw.|Возможно, гид знает, каких птиц мы видели.
We can't identify the bird from this distance.|Мы не можем определить птицу с этого расстояния.
I'll ask a member of staff.|Я спрошу сотрудника.
The notice explains the visiting rules.|На информационном стенде объяснены правила посещения.
Let's stay in the viewing area.|Давай останемся в зоне наблюдения.''',
'''Visitor|Are we allowed to take photographs from the platform?|Нам разрешено фотографировать со смотровой площадки?
Guide|Yes, but please read the visitor notice first.|Да, но сначала прочитайте информацию для посетителей.
Visitor|Can we borrow binoculars?|Можем взять бинокль напрокат?
Guide|Yes, you can ask for them at the desk.|Да, можете попросить их у стойки.
Visitor|Can we enter the small area behind the shelter?|Можем войти в маленькую зону за укрытием?
Guide|No, that area is not open to visitors.|Нет, эта зона закрыта для посетителей.
Visitor|All right. Can you identify the bird on the branch?|Хорошо. Можете определить птицу на ветке?
Guide|I can try if we get a clearer view.|Попробую, если мы лучше её разглядим.''',
'''Anya visits a wildlife centre with her cousin on a bright Saturday morning. At the desk, they receive a map and a leaflet explaining the visitor rules. Anya is interested in birds but does not know the names of all the species in the area. She asks a guide whether visitors are allowed to take photographs from the viewing platform. The guide says yes and points to the notice beside the entrance.

They borrow binoculars and follow the marked footpath to the platform. A small bird lands on a distant branch. Anya can see its colour, but she cannot see enough detail to identify it. She describes what she observed rather than claiming that she knows the species. Her cousin asks about a path behind a shelter. The guide explains that it is closed to visitors, so they stay in the public area. They enjoy the visit without treating permission as something they can guess.''',
'''What does Anya receive at the desk?|A map and leaflet|A tent|A camera|0
Why can't she identify the bird?|It is too far away|She lost her map|It is asleep|0
What is closed to visitors?|The path behind a shelter|The viewing platform|The entrance desk|0
What does she do instead of guessing?|Describes what she observed|Leaves the centre|Names a random species|0''',
'Where can visitors ask for binoculars?|At the desk|Behind the shelter|In the village|0',
[C('___ we allowed to take photos here?','Do|Are|Can',1,'Be allowed to: are.'),T('We can ___ the birds from here. (see)','see','Can + base.'),O('Спроси, можно ли взять бинокль.','Can we borrow binoculars','Can + subject + base.'),C('The guide ___ know the answer, but I am not sure.','may|mustn’t|has to',0,'May = possibility.'),T('Visitors are not allowed ___ enter this area.','to','Allowed to + verb.'),O('Скажи: Мы не можем определить эту птицу.','We cannot identify this bird','Cannot + base.')],
[C('Which asks for permission?','Are we allowed to enter?|We allowed enter?|Are we allow to enter?',0,'Be allowed to.'),T('Could we ___ a member of staff? (ask)','ask','Could + base.'),O('Спроси, разрешено ли фотографировать.','May we take photographs here','Formal permission with may.')],
'Ask about three visitor rules.|Describe a bird without naming its species.|Explain the difference between possibility and permission.|Ask a guide for help politely.|Retell the visit in six sentences.',
'Write a 70-word description of what you saw, marking what you did not know.|Write five polite questions about a wildlife centre.|Write a short message to a friend describing a permitted activity and a restriction.',
'Can we take photographs from here? I can see a small bird, but I can’t identify it. I’ll ask the guide.','Сформулировать вопросы о разрешении, возможность и ограничение; отделить наблюдение от предположения.','Wildlife /ˈwaɪldlaɪf/; binoculars /bɪˈnɒkjələz/. Сравни сильную и слабую форму can.','We can borrow binoculars. Visitors are not allowed to enter that area.')
lesson(86,'An unexpected change of platform','Неожиданная смена платформы','Понять объявление, уточнить номер платформы и объяснить последовательность действий.','Past Simple vs Past Continuous','Past Continuous (was/were + -ing) описывает процесс в прошлом: We were waiting. Past Simple — завершённое событие, которое произошло на фоне процесса: when the announcement began. While часто вводит процесс, when может вводить событие или момент. Did + базовая форма в вопросе.','We were waiting when the announcement began.','I was checking the board when the platform changed.','Не говори We was waiting.',
'''a platform change|смена платформы
a station announcement|объявление на вокзале
a connecting train|поезд для пересадки
a departure screen|экран отправлений
a ticket barrier|турникет
a pedestrian bridge|пешеходный мост
a station attendant|сотрудник станции
a train number|номер поезда
a carriage number|номер вагона
a transfer time|время на пересадку''',
'''I was checking the board when the announcement began.|Я проверял табло, когда началось объявление.
Did they say platform four or fourteen?|Они сказали четвёртая или четырнадцатая платформа?
Could you confirm the train number?|Можете подтвердить номер поезда?
We were waiting on the wrong platform.|Мы ждали не на той платформе.
The departure screen now shows platform six.|На табло отправлений теперь указана шестая платформа.
Is there a lift to the other platform?|Есть ли лифт на другую платформу?
We still have fifteen minutes to change trains.|У нас ещё пятнадцать минут на пересадку.
Let's read the announcement again.|Давай ещё раз прочитаем объявление.
I didn't hear the carriage number.|Я не расслышал номер вагона.
The attendant confirmed the new platform.|Сотрудник подтвердил новую платформу.''',
'''Rita|Did they say platform four or fourteen?|Они сказали четвёртая или четырнадцатая платформа?
Tom|I'm not sure. I was buying water when the announcement began.|Не уверен. Я покупал воду, когда началось объявление.
Rita|Let's check the departure screen.|Давай проверим табло отправлений.
Tom|It says platform six for train 213.|Для поезда 213 указана шестая платформа.
Rita|Could you confirm that with the attendant?|Можешь уточнить это у сотрудника?
Tom|Yes. She says the train leaves from platform six.|Да. Она говорит, что поезд отправляется с шестой платформы.
Rita|Is there a lift to get there?|Есть ли лифт, чтобы туда добраться?
Tom|Yes, and we still have fifteen minutes.|Да, и у нас ещё пятнадцать минут.''',
'''Rita and Tom are waiting for a connecting train after a weekend away. Their original ticket shows platform four, and they have enough time to buy a bottle of water. While Tom is at the shop, an announcement begins. Rita hears part of it but is not sure which platform number the speaker says. She does not want to leave the platform on the basis of an uncertain message.

When Tom returns, they look at the departure screen together. It now shows platform six beside their train number. Tom asks a station attendant to confirm the change. The attendant explains that the departure time is unchanged and that they can use the lift to reach the new platform. They leave the original platform with fifteen minutes to spare. Later, Rita describes the event to a friend using the past continuous for what they were doing and the past simple for the change.''',
'''What platform was on the original ticket?|Four|Six|Fourteen|0
What was Tom doing when the announcement began?|Buying water|Checking luggage|Calling home|0
How do they confirm the new platform?|Screen and attendant|A guess|A taxi driver|0
What did not change?|The departure time|The platform|The station|0''',
'How much time do they still have?|Five minutes|Fifteen minutes|Fifty minutes|1',
[C('Tom ___ water when the announcement began.','was buying|were buying|buying',0,'Tom singular → was buying.'),T('We ___ waiting when the train arrived.','were','We + were.'),O('Скажи: Я проверял табло, когда началось объявление.','I was checking the board when the announcement began','Process + event.'),C('Did they ___ the platform?','changed|change|changing',1,'Did + base form.'),T('Complete: While we were walking, the screen ___. (change)','changed','Completed event.'),O('Спроси, подтвердил ли сотрудник номер.','Did the attendant confirm the number','Did + subject + base.')],
[C('Which gives the background action?','We were waiting when the train arrived.|We were wait when the train arrived.|We was waiting.',0,'Past Continuous.'),T('She ___ listening when the message ended.','was','She + was.'),O('Скажи: Мы не расслышали номер.','We did not hear the number','Did not + base.')],
'Retell the platform change using while and when.|Ask an attendant for confirmation.|Contrast the ticket information with the screen.|Describe what you were doing yesterday when a message arrived.|Give a short announcement in clear English.',
'Write a 90-word account of an unexpected train change.|Write three background actions and three events that interrupted them.|Write a message giving a new platform and departure time.',
'We were waiting on platform four when an announcement began. The screen showed platform six, so we asked the attendant to confirm it.','Воспроизвести последовательность события и правильно использовать was/were + -ing и Past Simple.','Fourteen /ˌfɔːˈtiːn/ и forty /ˈfɔːti/ различаются ударением.','We were waiting on platform four when the announcement began. The new platform is six.')
lesson(87,'Returning a borrowed umbrella','Возвращаем одолженный зонт','Договориться о возвращении вещи и различать borrow и lend.','Borrow / lend; object pronouns','Borrow — взять у кого-либо временно: borrow an umbrella from a friend. Lend — дать временно: lend an umbrella to a friend / lend a friend an umbrella. Возвращать: give it back / return it to her. Местоимение it в give it back ставится между глаголом и back.','borrow something from someone / lend something to someone','Could you lend me an umbrella?','Не говори borrow me an umbrella, когда просишь одолжить тебе.',
'''a borrowed umbrella|одолженный зонт
a lost-property desk|стойка бюро находок
a folding umbrella|складной зонт
a distinctive handle|отличительная ручка
a collection point|место получения
a personal belonging|личная вещь
a return arrangement|договорённость о возврате
a spare raincoat|запасной дождевик
a contact message|сообщение с контактами
a thank-you note|записка с благодарностью''',
'''Could you lend me an umbrella for the afternoon?|Можешь одолжить мне зонт на полдня?
I borrowed it from my neighbour.|Я одолжил его у соседа.
I'll give it back tomorrow morning.|Я верну его завтра утром.
Can I leave it at reception for you?|Могу оставить его для тебя на стойке регистрации?
I think I left your umbrella on the bus.|Кажется, я оставил твой зонт в автобусе.
I'll check the lost-property desk.|Я проверю бюро находок.
Thank you for lending it to me.|Спасибо, что одолжил его мне.
I can describe the handle to the attendant.|Я могу описать ручку сотруднику.
She lent me a spare raincoat as well.|Она одолжила мне ещё и запасной дождевик.
Let me know when it is convenient to collect it.|Сообщи, когда удобно забрать его.''',
'''Ella|Thanks for lending me your umbrella yesterday.|Спасибо, что одолжила мне вчера зонт.
Marta|You're welcome. Do you still have it?|Пожалуйста. Он ещё у тебя?
Ella|Yes, but I'll be at work tomorrow morning.|Да, но завтра утром я буду на работе.
Marta|Could you leave it at reception for me?|Можешь оставить его для меня на стойке регистрации?
Ella|Of course. It has a blue handle, right?|Конечно. У него синяя ручка, верно?
Marta|Yes, and there is a small white label on it.|Да, и на нём есть маленькая белая наклейка.
Ella|I'll give it back on my way to work.|Верну его по дороге на работу.
Marta|Great. I'll collect it after lunch.|Отлично. Я заберу его после обеда.''',
'''Ella borrowed a folding umbrella from Marta when it began to rain during their walk. The following day, she wants to return it, but their work schedules are different. Ella will leave early for work, while Marta will not be near the building until the afternoon. Instead of making another appointment, they agree on a simple collection arrangement.

Ella asks whether she can leave the umbrella at reception. Marta agrees and describes it: it has a blue handle and a small white label. Ella checks the description against the umbrella she has. At reception, she explains that Marta will collect it after lunch. She sends Marta a short message confirming where she has left it. The two friends avoid a misunderstanding because they identify the object and agree on the place and time. Ella also thanks Marta for lending her something useful.''',
'''Why did Ella borrow an umbrella?|It started raining|She wanted to sell it|She lost a bag|0
Why can't they meet in the morning?|Different work schedules|Reception is closed forever|Marta is abroad|0
What identifies the umbrella?|Blue handle and white label|Red case|Large black bag|0
When will Marta collect it?|After lunch|At midnight|Before breakfast|0''',
'Where will Ella leave the umbrella?|On the bus|At reception|At the museum|1',
[C('Could you ___ me your pen for a moment?','borrow|lend|return from',1,'Lend = give temporarily.'),T('I borrowed a map ___ a friend.','from','Borrow from.'),O('Попроси одолжить тебе зонт.','Could you lend me an umbrella','Lend + object + item.'),C('She lent the umbrella ___ me.','from|to|at',1,'Lend something to someone.'),T('I will give ___ back tomorrow. (the umbrella)','it','It between give and back.'),O('Сообщи: Я взял его у соседа.','I borrowed it from my neighbour','Borrow from.')],
[C('Which means you received the object temporarily?','I borrowed it from Lisa.|I lent it to Lisa.|I gave it away.',0,'Borrow = receive temporarily.'),T('Thank you for ___ it to me. (lend)','lending','For + -ing.'),O('Скажи, что вернёшь его завтра.','I will give it back tomorrow','Object pronoun before back.')],
'Ask to borrow two different items.|Explain who lends and who borrows in a conversation.|Describe an object using colour and a distinctive detail.|Arrange a convenient return time.|Apologize for a delay and propose a solution.',
'Write a 60–80 word message arranging the return of a borrowed item.|Write a dialogue in which two colleagues exchange roles of lender and borrower.|Write a short lost-property inquiry describing an umbrella.',
'Thanks for lending me your umbrella. I’ll leave it at reception tomorrow morning. You can collect it after lunch.','Правильно выбрать borrow/lend и объяснить возврат с объектным местоимением.','Borrow /ˈbɒrəʊ/, lend /lend/, lent /lent/. Сравни lend и lent.','I borrowed the umbrella from Marta. I will give it back tomorrow.')
lesson(88,'Booking a small-group walking tour','Бронирование пешей экскурсии в небольшой группе','Сравнить продолжительность и стоимость двух экскурсий и сформулировать предпочтение.','Comparatives: less / more; as ... as','Для коротких прилагательных часто -er + than: shorter than. Для длинных — more/less + adjective + than. As + adjective + as выражает равенство; not as ... as — неравенство. Сравнение должно иметь понятный критерий, например duration, price, group size.','shorter than / less expensive than / not as long as','The morning tour is less expensive than the evening tour.','Не говори more cheaper или as long than.',
'''a guided walking tour|пешая экскурсия с гидом
a small-group booking|бронирование для небольшой группы
a group size limit|ограничение размера группы
a meeting location|место сбора
a tour duration|продолжительность экскурсии
a walking pace|темп ходьбы
a route description|описание маршрута
a cancellation condition|условие отмены
a reduced-price ticket|льготный билет
a booking deadline|крайний срок бронирования''',
'''How large is the morning group?|Насколько велика утренняя группа?
The afternoon tour is shorter than the morning one.|Дневная экскурсия короче утренней.
Is the price the same for both tours?|Цена одинакова для обеих экскурсий?
This route is less crowded at that time.|В это время на маршруте меньше людей.
The evening walk isn't as long as the morning walk.|Вечерняя прогулка не такая длинная, как утренняя.
I'd prefer a slower walking pace.|Я предпочёл бы более медленный темп.
Could you send the route description?|Можете отправить описание маршрута?
Does the price include the museum entrance fee?|Включён ли в цену вход в музей?
We can choose after reading the cancellation conditions.|Мы можем выбрать после чтения условий отмены.
Let's book the one that suits both of us.|Давай забронируем тот вариант, который подходит нам обоим.''',
'''Visitor|Is the morning tour longer than the afternoon tour?|Утренняя экскурсия длиннее дневной?
Clerk|Yes. The morning walk lasts two hours; the afternoon walk lasts one hour.|Да. Утренняя длится два часа, дневная — один час.
Visitor|Are the groups the same size?|Размер групп одинаковый?
Clerk|No, the afternoon group is smaller.|Нет, дневная группа меньше.
Visitor|Is it less expensive too?|Она также дешевле?
Clerk|Yes, because it does not include a museum visit.|Да, потому что она не включает посещение музея.
Visitor|Then I'd prefer the afternoon walk.|Тогда я предпочёл бы дневную прогулку.
Clerk|Certainly. I'll send the meeting details with your confirmation.|Конечно. Пришлю информацию о встрече вместе с подтверждением.''',
'''A visitor has one free afternoon during a short holiday. The local tour office offers a two-hour morning walk and a one-hour afternoon walk. The morning group includes a museum visit and accepts up to twenty people. The afternoon group is smaller and follows a shorter route through the old town. The prices are different because the two tours do not include the same activities.

The visitor wants to take photographs and ask questions without rushing. She checks the meeting location and the description of each route. She decides that the afternoon tour is more suitable for her schedule. She does not assume that the cheaper tour is automatically better for everyone. Someone interested in the museum might prefer the longer walk. Before paying, she reads the cancellation conditions and asks the clerk to send a confirmation. Her choice is based on the time, the group size and the included activities.''',
'''How long is the morning walk?|One hour|Two hours|Four hours|1
Why is the afternoon tour cheaper?|No museum visit|No guide|It is at night|0
What does the visitor want to do?|Take photographs and ask questions|Buy a train|Run a race|0
What does she read before paying?|Cancellation conditions|A weather diary|A hotel menu|0''',
'Which tour has the smaller group?|Morning|Afternoon|Both are equal|1',
[C('The afternoon tour is ___ than the morning one.','shorter|more shorter|shortest',0,'Short → shorter.'),T('It is less expensive ___ the other option.','than','Less + adjective + than.'),O('Сравни: дневная прогулка не такая длинная, как утренняя.','The afternoon walk is not as long as the morning walk','Not as ... as.'),C('Choose the standard comparative of suitable.','more suitable|suitabler|more suitabler',0,'More + longer adjective.'),T('Both tickets cost the same. One is as expensive ___ the other.','as','As ... as.'),O('Спроси о размере группы.','Is the afternoon group smaller','Comparative question.')],
[C('Which compares two options correctly?','The group is more smaller.|The group is smaller than the other.|The group is smallest than the other.',1,'Smaller + than.'),T('The short route is not as crowded ___ the long route.','as','Not as ... as.'),O('Скажи: Этот вариант менее дорогой.','This option is less expensive','Less + adjective.')],
'Compare two fictional tours by price and duration.|Explain which one suits your schedule.|Ask a clerk what each price includes.|Describe a tour you would recommend to a friend.|Give an example where a higher price could be justified.',
'Write a 90-word comparison of two tour descriptions.|Write four comparisons using three different comparative structures.|Write a booking inquiry including group size, price and time.',
'The afternoon walk is shorter and less expensive. It does not include the museum, but it suits our schedule. Let’s check the cancellation conditions.','Сформулировать три сравнения, объяснить выбор и проверить включённые услуги.','Tour /tʊə(r)/ или /tɔː(r)/; route /ruːt/ или /raʊt/ (варианты).','The afternoon walk is shorter and less expensive than the morning walk.')
lesson(89,'Sending a postcard from a trip','Отправляем открытку из поездки','Рассказать о завершённых событиях и о впечатлениях, связанных с настоящим.','Present Perfect vs Past Simple','Present Perfect (have/has + V3) сообщает об опыте или результате к настоящему без завершённого времени: We have visited three places so far. Past Simple описывает событие с finished time: We visited the museum yesterday. В вопросе Have you ever…? не указывай конкретный законченный момент.','have/has + past participle / V2','We have seen three exhibitions so far. We visited the first one yesterday.','Не смешивай have visited с yesterday в простом сообщении о законченном событии.',
'''a picture postcard|иллюстрированная открытка
a postage stamp|почтовая марка
a postal address|почтовый адрес
a letterbox|почтовый ящик
a memorable trip|запоминающаяся поездка
a travel highlight|яркий момент поездки
a local market stall|прилавок местного рынка
a handwritten message|рукописное послание
a return journey|обратная дорога
a postcard rack|стойка с открытками''',
'''We've visited three different places so far.|Мы уже посетили три разных места.
We went to the market yesterday.|Вчера мы сходили на рынок.
I've never seen a square like this before.|Я никогда раньше не видел такой площади.
Have you ever sent a postcard from abroad?|Ты когда-нибудь отправлял открытку из-за границы?
I'd like to buy a stamp for this postcard.|Мне нужна марка для этой открытки.
Where is the nearest letterbox?|Где ближайший почтовый ящик?
The return journey starts tomorrow morning.|Обратная дорога начинается завтра утром.
We tried a local dish on Monday.|В понедельник мы попробовали местное блюдо.
So far, the weather has been kind to us.|Пока нам везло с погодой.
I'll write a short message before we leave.|Напишу короткое послание перед отъездом.''',
'''Nora|We've visited three places so far. What shall we write?|Мы уже посетили три места. Что напишем?
Pavel|We went to the market yesterday and took lots of photos.|Вчера мы сходили на рынок и сделали много фотографий.
Nora|Have you ever sent a postcard from a trip?|Ты когда-нибудь отправлял открытку из поездки?
Pavel|No, I haven't. I usually send messages on my phone.|Нет. Обычно отправляю сообщения с телефона.
Nora|Let's buy a stamp and write a short message.|Давай купим марку и напишем короткое послание.
Pavel|Good idea. Where is the nearest letterbox?|Хорошая идея. Где ближайший почтовый ящик?
Nora|The shop assistant says there is one by the square.|Продавец говорит, что один есть у площади.
Pavel|Great. We'll post it before we leave tomorrow.|Отлично. Отправим её перед отъездом завтра.''',
'''Nora and Pavel are finishing a short trip. They have visited three places so far, and they want to send a postcard to a friend who could not join them. At a small shop, Nora chooses a photograph of the old market square. She buys a stamp and asks where the nearest letterbox is. Pavel suggests writing about one specific event instead of trying to describe every hour of the journey.

They remember that they went to the market yesterday and tried a local dish on Monday. Nora begins the postcard by saying that they have enjoyed the trip so far. She then uses the past simple to describe the market visit. Pavel checks the postal address before they leave the shop. They plan to post the card before starting their return journey the next morning. A short handwritten message gives them another opportunity to practise telling a story with clear time expressions.''',
'''Why are they sending a postcard?|To share the trip with a friend|To book a room|To complain about a train|0
What did they visit yesterday?|The market|The airport|A campsite|0
What does Pavel check?|The postal address|The ferry engine|The weather tomorrow|0
When will they post the postcard?|Before the return journey|After arriving home|Next month|0''',
'Where is the letterbox?|Near the square|At the campsite|Inside the train|0',
[C('We ___ three places so far.','have visited|visited yesterday|has visited',0,'So far → period continuing to now.'),T('We ___ to the market yesterday. (go)','went','Past Simple.'),O('Спроси об опыте отправки открытки.','Have you ever sent a postcard','Have + subject + ever + V3.'),C('She ___ a local dish on Monday.','has try|tried|have tried',1,'Finished past time.'),T('I have never ___ this dish. (try)','tried','Past participle.'),O('Сообщи: Пока мы получили хорошие впечатления от поездки.','We have enjoyed the trip so far','Perfect + so far.')],
[C('Which is correct with yesterday?','We have went yesterday.|We went yesterday.|We have go yesterday.',1,'Past Simple.'),T('Have you ever ___ a postcard? (send)','sent','Past participle.'),O('Скажи: Мы посетили площадь в понедельник.','We visited the square on Monday','Past Simple + finished time.')],
'Describe three things you have done so far this week.|Tell a friend what you did yesterday.|Ask two Have you ever questions.|Explain what you have not done yet on an imaginary trip.|Read a short postcard aloud with natural sentence stress.',
'Write a 70–90 word postcard with two perfect and two past simple sentences.|Write a timeline of three events with specific times.|Write a message asking a friend about their travel experience.',
'We’ve enjoyed our trip so far. Yesterday we went to the market and took photos. We’re leaving tomorrow, but we’ll post this postcard first.','Различить опыт и конкретное завершённое событие в одном связном тексте.','Postcard /ˈpəʊstkɑːd/; visited /ˈvɪzɪtɪd/ с дополнительным слогом.','We have visited three places so far. We went to the market yesterday.')
lesson(90,'Planning the journey home: review','Планируем возвращение: итог третьего месяца','Объединить расписание, договорённости, обязательства, уточнения и рассказ о поездке.','Integrated review: time, plans, permission and past events','Расписание: The train leaves at eight (Present Simple). Намерение: We are going to leave early. Решение/обещание: I’ll call the hotel. Обязанность: We have to check out by ten; отсутствие обязанности: We don’t have to leave at six. Прошлое событие: We visited the museum yesterday. Опыт к настоящему: We have visited two museums. Выбирай форму по смыслу, не по одному слову.','leaves at / going to / will / have to / visited / have visited','We have packed our bags. The train leaves at eight. I’ll check the platform.','Не используй have to вместо разрешения или will после does.',
'''a checkout time|время выезда из жилья
a luggage storage desk|камера хранения багажа
a departure confirmation|подтверждение отправления
a train connection|пересадка на поезд
a travel summary|краткий отчёт о поездке
a final itinerary|итоговый маршрут
a booking change|изменение бронирования
a packed suitcase|собранный чемодан
a spare travel document|запасной экземпляр дорожного документа
a journey update|обновление информации о поездке''',
'''What time do we have to check out?|Во сколько нам нужно освободить номер?
The train leaves at eight tomorrow.|Завтра поезд отправляется в восемь.
We've already packed most of our bags.|Мы уже собрали большую часть вещей.
I'll confirm the platform at the station.|Я подтвержу платформу на вокзале.
We don't have to carry our bags all morning.|Нам не обязательно носить вещи всё утро.
Are we allowed to leave them at reception?|Нам разрешено оставить их на стойке регистрации?
We were walking home when it began to rain.|Мы шли домой, когда начался дождь.
Could you tell me where the luggage desk is?|Можете сказать, где находится камера хранения?
Let's keep the return plan flexible.|Давай оставим план возвращения гибким.
I'll send you an update when we arrive.|Я пришлю обновление, когда мы приедем.''',
'''Lena|What time do we have to check out tomorrow?|Во сколько нам нужно освободить номер завтра?
Host|By ten, but you can leave your bags at reception.|До десяти, но можете оставить вещи на стойке регистрации.
Lena|Great. Our train leaves at four in the afternoon.|Отлично. Наш поезд отправляется в четыре дня.
Host|Are you going to visit the town centre first?|Вы собираетесь сначала посетить центр города?
Lena|Yes. We've already seen the museum, but we'd like to see the market.|Да. Мы уже видели музей, но хотели бы посмотреть рынок.
Host|I'll write down the luggage collection time for you.|Я запишу для вас время получения багажа.
Lena|Thank you. Could you tell me where the bus stop is?|Спасибо. Не могли бы вы сказать, где автобусная остановка?
Host|It's across the street, near the bakery.|Она через дорогу, возле пекарни.''',
'''Lena and Max are preparing to return home after a weekend trip. They have already packed most of their luggage, but their train does not leave until four in the afternoon. Their guesthouse asks visitors to check out by ten. Lena asks whether they are allowed to leave their bags at reception until later. The host agrees and offers to write down the collection time.

They visited the museum yesterday and have seen several other places during the trip. Now they are going to spend a little time at the market before collecting their bags. Max checks the train number and plans to confirm the platform at the station. Lena writes a short message to a friend explaining when they expect to arrive home. They do not assume that every detail will remain unchanged. If the timetable changes, they will check the official information and adjust their plan. This final day brings together the language they have practised during the month.''',
'''When is checkout?|By ten|By four|By midnight|0
Where can they leave their luggage?|At reception|On the train platform|At the market|0
What did they visit yesterday?|The museum|The airport|A library|0
What does Max plan to confirm?|The train platform|The price of a postcard|The hotel room colour|0''',
'When does their train leave?|Four in the afternoon|Ten in the morning|Eight at night|0',
[C('The train ___ at four according to the timetable.','leaves|leave|is leave',0,'Timetable + Present Simple.'),T('We ___ already packed our bags.','have','Present Perfect.'),O('Спроси, нужно ли выехать до десяти.','Do we have to check out by ten','Do + have to.'),C('We visited the museum ___.','yesterday|so far and yesterday|ever',0,'Finished past.'),T('New decision: I ___ confirm the platform.','will|\'ll','Will + base.'),O('Уточни, разрешено ли оставить багаж.','Are we allowed to leave our bags here','Be allowed to.')],
[C('No obligation: We ___ carry the bags all morning.','mustn’t|don’t have to|has to',1,'Don’t have to = no obligation.'),T('We were walking when it ___ to rain. (begin)','began','Background + finished event.'),O('Спроси вежливо, где камера хранения.','Could you tell me where the luggage desk is','Indirect question uses statement order.')],
'Role-play a checkout conversation with five distinct questions.|Give a two-minute account of your fictional weekend with time expressions.|Explain an original plan and a new decision.|Ask about a timetable, luggage and a location.|Compare your confidence in the four skills and name one difficulty.',
'Write a 100–120 word travel summary covering past events, current results and future plans.|Write a 60-word checkout inquiry with a return time.|Write a message correcting a misunderstanding about the train platform; ask for confirmation.',
'We’ve packed our bags, and the train leaves at four. We visited the museum yesterday. I’ll check the platform when we arrive at the station.','Провести ролевой диалог и написать связный отчёт, применив не менее четырёх изученных грамматических конструкций.','Checkout /ˈtʃekaʊt/ как существительное; check out как глагол. Отработай ударение в сообщении о времени отправления.','We have already packed our bags. The train leaves at four. We will check the platform at the station.')
assert [x['pack']['day'] for x in lessons]==list(range(81,91))
path=ROOT/'data/curriculum/month03-3.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(lessons,ensure_ascii=False,indent=2)+'\n')
print('Authored 10 unique day packages; independent review and generated audio remain outstanding.')
