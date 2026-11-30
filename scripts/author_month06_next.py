#!/usr/bin/env python3
"""Five original B1 contexts; author-written bilingual rows, not generated prose."""
import author_month05 as a
import json
a.lessons.clear()
a.lesson(161,'A garden plot with limited water','Общий сад и ограниченный запас воды','Объяснить ограничение, предложить условное решение и согласовать его с соседями.','First conditional and unless','If + Present Simple вводит реальное условие. Unless означает if ... not, но не употребляй второе отрицание, если смысл уже отрицательный. Результат может содержать will, can или повелительную форму.','If the forecast is dry, we will postpone planting. Unless it rains, we will review our plan.','Unless it rains, we will wait — если не будет дождя. Не пиши unless it does not rain с тем же смыслом.',
'''a garden plot|садовый участок
a watering rota|график полива
a dry spell|засушливый период
a shared resource|общий ресурс
a weather forecast|прогноз погоды
a seedling tray|лоток для рассады
a rainwater tank|бак для дождевой воды
a planting date|дата посадки
a written agreement|письменная договорённость
a backup arrangement|резервная договорённость''',
'''We share this garden plot with three neighbours.|Мы делим этот садовый участок с тремя соседями.
The forecast suggests a dry spell next week.|Прогноз предполагает засушливый период на следующей неделе.
If the tank is empty, we will discuss another plan.|Если бак будет пуст, мы обсудим другой план.
Unless it rains, we may postpone planting.|Если дождя не будет, мы можем отложить посадку.
Could we agree on a fair watering rota?|Можем согласовать справедливый график полива?
I cannot visit the garden on Wednesday.|Я не могу прийти в сад в среду.
Let's record the agreement in the shared notebook.|Давайте запишем договорённость в общий блокнот.
We can move the planting date if necessary.|При необходимости можем перенести дату посадки.
Please let us know if your plans change.|Пожалуйста, сообщите нам, если планы изменятся.
We have not confirmed the backup arrangement yet.|Мы ещё не подтвердили резервную договорённость.''',
'''Ruth|The forecast looks dry for the next few days.|Похоже, ближайшие дни будут сухими.
Imran|How much water is left in the tank?|Сколько воды осталось в баке?
Ruth|I checked the note yesterday, but it may be out of date.|Я вчера проверила запись, но она может быть устаревшей.
Imran|If the tank is empty, we should discuss a different plan.|Если бак пуст, нам следует обсудить другой план.
Ruth|I cannot come on Wednesday. Can someone cover that day?|Я не могу прийти в среду. Кто-нибудь может подменить меня в этот день?
Imran|I can ask June, but she has not agreed yet.|Я могу спросить Джун, но она ещё не согласилась.
Ruth|Unless we find a solution, let's postpone planting.|Если не найдём решения, давай отложим посадку.
Imran|Agreed. I'll update the notebook after we hear from June.|Согласен. Обновлю блокнот после ответа Джун.''',
'''Four neighbours share a small garden behind their block of flats. They grow herbs and vegetables and take turns looking after the plants. This week they want to plant new seedlings, but the weather forecast suggests that there may be several dry days. Their notebook contains an estimate of the water left in the shared tank. However, nobody has checked whether that estimate is still accurate.

Ruth explains that she cannot visit on Wednesday because she has an appointment. Imran offers to ask another neighbour, June, to cover her turn. He does not put June's name on the rota until she replies. The group agrees to review the available water and decide on a planting date together. If the plan is not practical, they will postpone planting rather than assume that someone else will solve the problem. They also agree to record changes in one shared notebook.''',
'''Why might they postpone planting?|Several dry days are forecast|The garden has been sold|June has planted everything
What is uncertain about the notebook?|Whether the water estimate is current|Whether Ruth has a name|Whether there are any herbs
Why is June not on the rota yet?|She has not agreed|She has left the city|She owns the whole garden
What will they do if the plan is not practical?|Postpone planting|Ignore the forecast|Ask no one''',
'Which day can Ruth not visit?|Wednesday|Friday|Sunday',
'''C|If the forecast ___ dry, we will meet again.|is|will be;were|Present Simple in a real condition.
C|Unless it ___, we may postpone planting.|rains|will rain;does not rain|Unless already introduces a negative condition.
T|Complete: If June agrees, I ___ (update) the rota.|will update|'ll update|Will gives a possible result.
O|Собери: Мы можем перенести дату, если необходимо.|We can move the date if necessary||A modal is possible in the result.
C|Please call if your plan ___.|changes|will change;change|Third-person singular in the condition.
T|Переведи: Мы подождём, если не получим ответ.|We will wait if we do not get a reply|We'll wait if we don't get a reply|Do not imply a reply is guaranteed.''',
'''C|Unless the room ___ available, we will meet outside.|is|will be;is not|Unless has negative conditional meaning.
T|If the delivery arrives early, she ___ (send) a message.|will send|'ll send|A possible future result.
T|Переведи: Если расписание изменится, мы можем перенести встречу.|If the schedule changes, we can move the meeting|If the schedule changes we can move the meeting|Present Simple condition and can result.''',
'Explain the difference between a proposal and a confirmed rota.|Discuss two ways to share a fictional resource fairly.|Ask a neighbour to cover a specific day without assuming agreement.|Describe what you will do if the weather changes.|Negotiate a written backup plan with a partner.',
'Write a notice about a proposed planting date and one unresolved condition.|Write a message asking a neighbour to cover a shift.|Prepare a short record of agreed and pending items.',
'If the tank is empty, we will discuss a different plan. Unless June agrees, we will not put her name on the rota.','Сформулировать два реальных условия, отделить предложения от договорённостей и согласовать резервный план.','forecast /ˈfɔːkɑːst/; resource /rɪˈzɔːs/ (варианты допустимы); practise the unstressed vowel in unless.','Unless we find a practical solution, we will postpone planting and update the shared notebook.')
a.lesson(162,'Returning a borrowed instrument','Возврат одолженного музыкального инструмента','Описать состояние предмета до и после пользования и вежливо согласовать дальнейшие действия.','Past Perfect with Past Simple','Past Perfect (had + V3) помогает показать, что событие произошло раньше другого события в прошлом. Когда порядок и так понятен, Past Simple тоже бывает естественен.','I had taken a photograph before I returned the instrument.','Had + V3, не had + Past Simple; before и after не требуют Past Perfect во всех случаях.',
'''a borrowed instrument|одолженный музыкальный инструмент
a carrying case|футляр для переноски
a surface mark|отметина на поверхности
a condition report|описание состояния предмета
a loan agreement|договорённость о временном пользовании
a receipt of return|подтверждение возврата
a loose fitting|расшатанная деталь
a previous photograph|предыдущая фотография
a fair explanation|справедливое объяснение
a repair assessment|оценка необходимого ремонта''',
'''I borrowed the instrument for a concert rehearsal.|Я одолжил инструмент для репетиции концерта.
The owner had taken photographs before the loan.|Владелец сделал фотографии до передачи инструмента.
I noticed a small mark when I opened the case.|Я заметил небольшую отметину, когда открыл футляр.
I cannot remember whether it was there before.|Я не помню, была ли она там раньше.
Could we compare the earlier photographs?|Можем сравнить предыдущие фотографии?
The loan agreement does not describe that mark.|В договорённости о пользовании эта отметина не описана.
I would like to record the condition at return.|Я хотел бы зафиксировать состояние при возврате.
We had checked the case before the rehearsal began.|Мы проверили футляр до начала репетиции.
A repair assessment may be useful.|Оценка необходимого ремонта может быть полезна.
Let's agree on the facts before discussing responsibility.|Давайте согласуем факты до обсуждения ответственности.''',
'''Owner|Thanks for bringing the violin back.|Спасибо, что вернул скрипку.
Borrower|I noticed a small mark near the edge of the case.|Я заметил небольшую отметину у края футляра.
Owner|Did you notice it before the rehearsal?|Ты заметил её до репетиции?
Borrower|Yes, but I had not checked every surface when I collected it.|Да, но при получении я не проверил каждую поверхность.
Owner|I had taken some photographs before I lent it to you.|Я сделал несколько фотографий до того, как одолжил его тебе.
Borrower|Could we look at them together?|Можем посмотреть их вместе?
Owner|Of course. Let's record what we can actually see.|Конечно. Давай зафиксируем то, что действительно видим.
Borrower|Agreed. I don't want to guess who caused the mark.|Согласен. Не хочу гадать, кто оставил отметину.''',
'''Daniel borrowed a violin from a music group for an evening rehearsal. When he collected the instrument, the owner showed him how to carry it in its case. They signed a simple loan agreement, but they did not list every mark on the outside of the case. During the rehearsal Daniel noticed a small mark near one corner. He was not sure whether it was new.

When he returned the instrument, he told the owner about the mark instead of trying to hide it. The owner explained that she had taken several photographs before the loan. One image showed the corner, but the light made the mark difficult to see. They agreed to record the current condition and ask a qualified repairer whether the mark affected the case. Neither person claimed that the photographs proved who had caused it. They wanted to resolve the question fairly.''',
'''Why did Daniel borrow the violin?|For a rehearsal|To sell it|To repair the case
When did he notice the mark?|During the rehearsal|After he sold the instrument|Before he met the owner
Why was the earlier image inconclusive?|The light made the mark difficult to see|It was taken in another country|It showed a receipt only
What did they agree to record?|The current condition|A confirmed cause of the mark|A new selling price''',
'What had the owner done before the loan?|Taken photographs|Replaced the violin|Booked a taxi',
'''C|She ___ photographs before she lent him the case.|had taken|had took;has took|Past perfect uses the past participle taken.
T|Complete: He had ___ (notice) the mark before he returned.|noticed||Regular past participle.
O|Собери: Мы проверили футляр до начала репетиции.|We had checked the case before the rehearsal began||Earlier event uses had checked.
C|When he arrived, the owner ___ already left.|had|has;was|Had identifies an earlier completed action.
T|Complete: They had not ___ (see) the earlier image.|seen||See, saw, seen.
C|The light ___ poor when they looked at the photograph.|was|had been being;were|Past Simple describes the situation at the time.''',
'''C|By the time the meeting began, she ___ the notes.|had written|had wrote;has wrote|Written is the past participle.
T|Complete: He had ___ (forget) the receipt before he left.|forgotten||Forget, forgot, forgotten.
T|Переведи: Мы сделали фотографии до того, как вернули сумку.|We had taken photographs before we returned the bag|We took photographs before we returned the bag|Both are acceptable when chronology is clear.''',
'Retell the order of the fictional loan and return.|Explain an uncertain observation without blaming another person.|Ask for earlier evidence in a polite conversation.|Describe what had happened before a later past event.|Role-play an agreement to record an item condition.',
'Write a brief condition report separating observation from cause.|Write a polite message about a borrowed item that has been returned.|Describe three past events in chronological order, using past perfect where useful.',
'I had noticed the mark before I returned the case. We compared the photographs, but they did not establish its cause.','Правильно связать два события в прошлом, отделить наблюдение от причинного вывода и сформулировать запрос доказательств.','borrowed /ˈbɒrəʊd/; photograph /ˈfəʊtəɡrɑːf/; practise reduced had in connected speech.','The owner had taken photographs before the loan, but the images did not establish the cause of the mark.')
a.lesson(163,'A museum label in two languages','Двуязычная музейная подпись','Объяснить происхождение предмета и отличить подтверждённое описание от предположения.','Passive voice: present and past','Пассив образуется be в нужном времени + V3. Он полезен, когда важнее предмет или результат, чем исполнитель. The label is printed; the object was donated.','The object was donated in 1998. The label is displayed in two languages.','Не пропускай be: The object donated in 1998 — не полноценное предложение в пассиве.',
'''a museum label|музейная подпись
a collection item|предмет коллекции
a donor record|запись о дарителе
a display case|витрина
a translation note|примечание к переводу
a historical date|историческая дата
a local craft|местное ремесло
a provenance record|сведения о происхождении
a disputed attribution|оспариваемая атрибуция
a revised caption|исправленная подпись''',
'''The object was donated to the museum in 1998.|Предмет был подарен музею в 1998 году.
The original label was written in the local language.|Первоначальная подпись была написана на местном языке.
The English translation is displayed next to it.|Английский перевод размещён рядом с ней.
The maker's name is not recorded.|Имя мастера не зафиксировано.
The donor record contains a different date.|Запись о дарителе содержит другую дату.
Could the date have been copied incorrectly?|Могла ли дата быть переписана неправильно?
We cannot confirm the attribution yet.|Мы пока не можем подтвердить авторство.
The caption will be reviewed by a specialist.|Подпись будет проверена специалистом.
Visitors should be told about the uncertainty.|Посетителям следует сообщить о неопределённости.
We need a clear translation, not a stronger historical claim.|Нам нужен ясный перевод, а не более категоричное историческое утверждение.''',
'''Guide|This bowl was donated in 1998.|Эта чаша была подарена в 1998 году.
Translator|The old label says it was made in 1880.|На старой подписи сказано, что она изготовлена в 1880 году.
Guide|Is that date confirmed by the collection record?|Эта дата подтверждена записью коллекции?
Translator|No. It is described as an estimate there.|Нет. Там она описана как приблизительная.
Guide|Then the English label should say around 1880.|Тогда на английской подписи следует указать около 1880 года.
Translator|Agreed. Is the maker's name recorded anywhere?|Согласен. Имя мастера где-нибудь зафиксировано?
Guide|Not in the documents we have checked.|Нет, не в проверенных нами документах.
Translator|I'll prepare a revised caption that preserves both limits.|Подготовлю исправленную подпись, сохраняющую оба ограничения.''',
'''A small museum is preparing new bilingual labels for an exhibition about local crafts. One label describes a wooden bowl that was donated to the collection in 1998. The old label gives 1880 as the year in which the bowl was made. A translator checks the collection record and discovers that the date was recorded as an estimate, not a confirmed fact. The record does not identify the maker either.

The guide and translator agree to revise the wording before the exhibition opens. The new label will say that the bowl was probably made around 1880 and was donated in 1998. It will not add a maker's name. They also decide to keep a note explaining why the translation differs from the older label. Visitors need clear English, but the translation must not introduce historical claims that are absent from the source documents.''',
'''What is confirmed about the bowl?|It was donated in 1998|It was made on a known day in 1880|Its maker is known
What does the collection record say about 1880?|It is an estimate|It is the donation year|It is the maker's name
Why will they keep a note?|To explain the wording change|To remove the older record|To prove the maker's identity
What should the translation preserve?|The uncertainty of the source|A stronger historical claim|Only the date 1880''',
'What date will the revised label estimate for manufacture?|Around 1880|1998 exactly|Around 2008',
'''C|The label ___ in two languages.|is displayed|displays by;is display|Present passive is be plus V3.
T|Complete: The object was ___ (donate) in 1998.|donated||Past participle after was.
O|Собери: Имя мастера не зафиксировано.|The maker's name is not recorded||Negative present passive.
C|The original caption ___ last month.|was revised|is revise;revising|Past passive.
T|Complete: The documents are ___ (keep) in the archive.|kept||Keep, kept, kept.
C|The date ___ confirmed yet.|is not|does not;not is|State of confirmation expressed with be.''',
'''C|The documents ___ checked before publication yesterday.|were|was;are|Plural subject and past passive.
T|Complete: The image was ___ (take) in 2005.|taken||Take, took, taken.
T|Переведи: Запись хранится в архиве.|The record is kept in the archive||Present passive.''',
'Describe how an object entered a fictional museum collection.|Explain what is known and unknown about its origin.|Ask a translator whether a detail is supported by the source.|Compare a misleading label and a careful alternative.|Guide a visitor around an imaginary display and answer two questions.',
'Write a 90-word bilingual-label draft in English with a note about uncertainty.|Write a polite request for the original collection record.|Rewrite three active descriptions in the passive where the object matters most.',
'The bowl was donated in 1998. It was probably made around 1880, but the maker is not known.','Корректно употреблять пассив настоящего и прошедшего времени; не превращать приблизительную дату в точную.','donated /dəʊˈneɪtɪd/; attribution /ˌætrɪˈbjuːʃən/; pronounce final -ed in recorded and printed.','The original label was revised because the date of manufacture was not confirmed.')
a.lesson(164,'A shared meal with dietary needs','Совместный обед с разными предпочтениями','Спросить о пищевых ограничениях, предложить выбор и избежать необоснованных гарантий.','Quantifiers: enough, too much, too many, a few, a little','Enough обозначает достаточное количество: enough rice, enough chairs. Too much относится к неисчисляемому, too many — к исчисляемому во множественном числе. A little и a few означают некоторое небольшое количество.','We have enough rice, but too few bowls. There is a little soup left.','Не употребляй many с неисчисляемым rice; a little не означает совсем мало в том же смысле, что little.',
'''a dietary requirement|особое требование к питанию
a separate dish|отдельное блюдо
a labelled container|контейнер с маркировкой
a list of ingredients|список ингредиентов
a shared meal|совместный обед
a serving bowl|миска для подачи
a portion size|размер порции
a food preference|пищевое предпочтение
a missing label|отсутствующая этикетка
a confirmed ingredient|подтверждённый ингредиент''',
'''Does anyone have a dietary requirement?|Есть ли у кого-нибудь особые требования к питанию?
We have enough plates for six people.|У нас достаточно тарелок для шести человек.
There is a little rice left in the bowl.|В миске осталось немного риса.
We bought too many rolls for this meal.|Мы купили слишком много булочек для этого обеда.
Could you show me the list of ingredients?|Можешь показать список ингредиентов?
I cannot confirm what is in this sauce.|Я не могу подтвердить состав этого соуса.
Let's keep the labelled containers separate.|Давайте держать контейнеры с этикетками отдельно.
We need a few more serving spoons.|Нам нужно ещё несколько ложек для подачи.
There is too much information missing from this label.|На этой этикетке слишком много недостающей информации.
Please choose the option that meets your needs.|Пожалуйста, выбери вариант, который соответствует твоим потребностям.''',
'''Host|Does anyone have a dietary requirement?|Есть ли у кого-нибудь особые требования к питанию?
Guest|I need to check the ingredients in the sauce.|Мне нужно проверить ингредиенты соуса.
Host|The label is missing from this container.|На этом контейнере нет этикетки.
Guest|Then I would rather choose the other dish.|Тогда я лучше выберу другое блюдо.
Host|Of course. Here is the list for that dish.|Конечно. Вот список ингредиентов этого блюда.
Guest|Thank you. Do we have enough bowls for everyone?|Спасибо. У нас достаточно мисок для всех?
Host|We have a few more in the kitchen.|На кухне есть ещё несколько.
Guest|Great. Let's check the other labels before we serve anything.|Отлично. Давай проверим остальные этикетки перед подачей.''',
'''Six friends are organising a shared lunch at a community hall. Each person has agreed to bring one dish. They have enough plates and cups, but they initially find only three serving bowls. The host puts the original ingredient labels beside the food so that everyone can make an informed choice. One container has lost its label, and nobody remembers every ingredient in the sauce.

A guest explains that she needs to check ingredients before choosing what to eat. Instead of making an unsupported promise about the sauce, the host explains what is known and what is missing. The guest decides to choose a different dish after reading its label. Another friend finds additional serving bowls in the kitchen. Before they begin eating, they check that each dish has its own label. Their aim is to communicate accurately and respect each person's decision.''',
'''What is missing from one container?|An ingredient label|A price tag|A serving bowl inside it
Why does the guest choose a different dish?|She cannot confirm the sauce ingredients|She dislikes every dish|The host requires it
What does another friend find?|Additional serving bowls|A missing guest|A confirmed sauce label
What is the host's aim?|Accurate communication and informed choice|Guaranteeing unknown ingredients|Making everyone eat the same dish''',
'What does the guest need to check?|Ingredients in the sauce|The room temperature|The price of the bowls',
'''C|We have ___ plates for six people.|enough|too much;a little|Plates are countable; enough means sufficient.
C|There is ___ rice left.|a little|a few;too many|Rice is uncountable here.
T|Complete: We bought too ___ rolls.|many||Countable plural with too many.
O|Собери: Нам нужно ещё несколько ложек.|We need a few more spoons||A few with countable plural.
C|There is too ___ information missing.|much|many;few|Information is uncountable.
T|Переведи: У нас достаточно времени.|We have enough time||Enough comes before the noun.''',
'''C|There are ___ chairs left, so two visitors can sit.|a few|a little;much|Chairs are countable.
T|Complete: We have too ___ work to finish today.|much||Work is uncountable here.
T|Переведи: У нас недостаточно информации о составе.|We do not have enough information about the ingredients|We don't have enough information about the ingredients|State lack of information accurately.''',
'Plan a shared meal using fictional dietary preferences.|Ask polite questions about an unfamiliar dish.|Explain what is known and what remains uncertain.|Compare quantities of five countable and uncountable items.|Role-play offering an alternative without pressuring the guest.',
'Write a short invitation asking guests to share relevant dietary requirements.|Write a shopping list with enough, a few and a little.|Write a notice about an unlabelled fictional dish without inventing its ingredients.',
'We have enough plates, but we need a few more spoons. I cannot confirm the ingredients in this sauce.','Употребить минимум четыре подходящих количественных выражения и уважительно предложить выбор без ложной гарантии.','ingredient /ɪnˈɡriːdiənt/; dietary /ˈdaɪətəri/; distinguish few /fjuː/ and view /vjuː/.','We have enough plates for six people, but we cannot confirm the ingredients in the unlabelled sauce.')
a.lesson(165,'A neighbourhood noise discussion','Обсуждение шума между соседями','Описать проблему без обвинений, передать просьбу и предложить компромисс.','Reported requests and polite indirect questions','Просьбу можно передать ask + object + to + verb: She asked me to call. Отрицательная просьба: ask someone not to do something. В косвенном вопросе прямой порядок слов: Could you tell me when the music ends?','She asked her neighbour to lower the volume. Could you tell me when the rehearsal ends?','Не пиши asked me that I close или when does the rehearsal end после Could you tell me.',
'''a rehearsal space|место для репетиции
a quiet period|период тишины
a noise complaint|жалоба на шум
a respectful request|уважительная просьба
a practical compromise|практический компромисс
a shared wall|общая стена
a late rehearsal|поздняя репетиция
a proposed time limit|предлагаемое ограничение по времени
a follow-up conversation|повторное обсуждение
a written reminder|письменное напоминание''',
'''I wanted to ask about the music last night.|Я хотел спросить о музыке вчера вечером.
Could you tell me when the rehearsal normally ends?|Можешь сказать, когда обычно заканчивается репетиция?
My neighbour asked me to lower the volume.|Сосед попросил меня уменьшить громкость.
I have an early shift tomorrow.|У меня завтра ранняя смена.
We do not know how far the sound travels.|Мы не знаем, насколько далеко распространяется звук.
Could we agree on a quieter time?|Можем согласовать более тихое время?
She asked them not to practise late at night.|Она попросила их не репетировать поздно ночью.
I would like to find a practical compromise.|Я хотел бы найти практический компромисс.
Let's try this arrangement for one week.|Давайте попробуем эту договорённость на неделю.
We can discuss the result next weekend.|Можем обсудить результат в следующие выходные.''',
'''Neighbour|Could I ask you about the music yesterday evening?|Могу спросить о музыке вчера вечером?
Musician|Of course. Was it difficult to sleep?|Конечно. Было трудно уснуть?
Neighbour|Yes, I have an early shift. When does your rehearsal usually end?|Да, у меня ранняя смена. Когда обычно заканчивается репетиция?
Musician|Around nine, but yesterday we finished later.|Около девяти, но вчера закончили позже.
Neighbour|Could you finish earlier on weekday evenings?|Можешь заканчивать раньше по будним вечерам?
Musician|I can ask the group to try that for a week.|Могу попросить группу попробовать так в течение недели.
Neighbour|Thank you. Could we check whether it helps next weekend?|Спасибо. Можем проверить, помогло ли это, в следующие выходные?
Musician|Yes. I'll tell the group what you asked, without blaming anyone.|Да. Расскажу группе, о чём ты попросил, никого не обвиняя.''',
'''Marta lives next to a small rehearsal room. Most evenings she does not mind hearing music, but on Tuesday the group finished much later than usual. She had an early work shift the next morning and found it difficult to sleep. She decided to speak to one of the musicians the following day. Rather than claim that the group had deliberately disturbed her, she described what she had heard and explained why it mattered.

The musician listened and told her that the rehearsal had run late because they were preparing for a performance. Marta asked him to discuss an earlier finishing time on weekdays. He said he could raise the suggestion with the group, but he could not confirm their agreement immediately. They decided to speak again the following weekend. Both understood that the suggested arrangement was a trial, not a permanent rule or a confirmed promise.''',
'''Why did Marta speak to the musician?|She had difficulty sleeping before an early shift|She wanted to join the group|She needed to sell the rehearsal room
How did she describe the problem?|She described what she heard and why it mattered|She claimed deliberate harm|She accused every musician
What did the musician promise?|To raise the suggestion with the group|That everyone had already agreed|To cancel all performances
What is the status of the proposed arrangement?|A trial to discuss|A permanent rule|A confirmed legal decision''',
'When will they speak again?|The following weekend|The same morning|In six months',
'''C|She asked him ___ the suggestion with the group.|to discuss|discussing;discussed|Ask + object + to-infinitive.
T|Complete: He asked us not ___ (make) noise late at night.|to make||Negative reported request.
O|Собери: Можешь сказать, когда заканчивается репетиция?|Could you tell me when the rehearsal ends||Statement order inside the indirect question.
C|She asked me ___ the volume.|to lower|lowered;that lowering|Reported request structure.
T|Переведи: Он попросил нас прийти раньше.|He asked us to come earlier||Ask + object + to + base verb.
C|Could you tell me where the meeting ___?|is|does is;is it|Indirect question uses normal subject-verb order.''',
'''C|The manager asked her ___ the document until it was checked.|not to send|to not sending;not send|Negative request with not to.
T|Complete: Could you tell me when the shop ___ (close)?|closes||Embedded question with statement order.
T|Переведи: Она попросила нас не обещать дату.|She asked us not to promise a date||Preserve negative request.''',
'Describe a fictional noise issue using observations instead of accusations.|Ask a neighbour for a change and propose a trial period.|Report a request to a third person without adding a promise.|Explain the difference between a suggestion and an agreement.|Role-play a follow-up discussion in which the trial did not work.',
'Write a polite message about a fictional disturbance with one specific request.|Write a short summary of a conversation distinguishing proposed and agreed items.|Prepare a follow-up note asking whether a trial arrangement helped.',
'She asked the group to finish earlier on weekdays. They had not yet agreed, so they arranged a follow-up conversation.','Передать просьбу, включая отрицательную, и составить косвенный вопрос; не приписывать партнёру неподтверждённое согласие.','rehearsal /rɪˈhɜːsəl/; compromise /ˈkɒmprəmaɪz/; practise weak to in asked me to.','She asked the group not to practise late at night and suggested a follow-up conversation.')
if __name__=='__main__':
 (a.ROOT/'data/curriculum/month06-2.json').write_text(json.dumps(a.lessons,ensure_ascii=False,indent=2)+'\n')
