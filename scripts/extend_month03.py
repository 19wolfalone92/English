#!/usr/bin/env python3
"""Append authored material to legacy days 62–68 without moving existing cards or answer slots.
Run from repository root. Outputs are reviewed against the canonical validator before publication.
"""
import json, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
ASSETS=ROOT/'app/src/main/assets'
DATA=ROOT/'data/curriculum'
PREFIX='window.WOLFIE_CONTEXT_PACKS=(window.WOLFIE_CONTEXT_PACKS||[]).concat('
CHECK_PREFIX='window.WOLFIE_CONTEXT_CHECKS=Object.assign(window.WOLFIE_CONTEXT_CHECKS||{},'
def read(f,prefix):
 s=f.read_text();assert s.startswith(prefix) and s.endswith(');\n'),f;return json.loads(s[len(prefix):-3])
def encode(x,prefix):return prefix+json.dumps(x,ensure_ascii=False,separators=(',',':'))+');\n'
def pairs(s):return [line.split('|') for line in s.strip().splitlines()]
def C(prompt,options,index,why):return ['choice',prompt,options.split('|'),index,why]
def T(prompt,answers,why):return ['type',prompt,answers.split('|'),why]
def O(prompt,answer,why):return ['order',prompt,answer.split()[::-1],answer,why]
D={
62:dict(words='''an alternative arrangement|альтернативная договорённость
 a work shift|рабочая смена
 a concert ticket confirmation|подтверждение билетов на концерт
 to confirm availability|подтвердить возможность встречи''',phrases='''Would you like me to check the booking?|Хочешь, я проверю бронирование?
I'd like to keep the original tickets if possible.|Мне хотелось бы сохранить исходные билеты, если возможно.
I can let you know by six.|Я могу сообщить тебе до шести.
Sunday works better for me.|Воскресенье подходит мне больше.
Could you confirm the time before we book lunch?|Можешь подтвердить время, прежде чем мы забронируем обед?''',dialogue='''Ben|That's good news. Would you like me to book a table for lunch?|Отличная новость. Хочешь, я забронирую столик на обед?
Mila|Yes, please, but let's check the forecast first.|Да, пожалуйста, но давай сначала проверим прогноз.
Ben|I'll send you the details after my shift.|Я пришлю тебе подробности после смены.
Mila|Great. We don't need to buy another pair of tickets.|Отлично. Нам не нужно покупать ещё два билета.''',extra='Before booking lunch, Ben checks his work schedule again. His Sunday shift ends in the morning, so he will be free by one o’clock. He offers to book a table, but Mila asks him to wait until they know the weather forecast. They keep the tickets and agree to send one final message on Saturday evening with the meeting time. Neither friend has to guess whether the new arrangement is definite.',question=['Why do they wait before booking lunch?',['They want to check the forecast','They have lost their tickets','They cannot read the menu'],0],rule='Would like + существительное: I’d like a table. Would like + to + глагол: I’d like to book a table. Для предложения помощи: Would you like me to check? Здесь me — исполнитель действия. Want подходит для прямого сообщения о желании, но в просьбе часто звучит менее мягко.',ex=[C('Would you like me ___ the reservation?','check|to check|checking',1,'Would like + object + to-infinitive.'),T('Complete politely: I would like ___ table for two.','a','A table is a singular countable noun.'),O('Предложи проверить время встречи.','Would you like me to check the time','После me нужна форма to check.')],can='Вежливо предложить новую дату, помощь и подтверждение деталей.',success='Сформулировать просьбу с would like, подтвердить время и объяснить причину переноса.'),
63:dict(words='''a paperback edition|издание в мягкой обложке
 a price range|ценовой диапазон
 a gift exchange deadline|срок обмена подарка
 a personal inscription|личная надпись''',phrases='''Is this edition within our price range?|Это издание укладывается в наш ценовой диапазон?
The box is too large to carry home.|Коробка слишком большая, чтобы нести её домой.
The card is large enough for both our messages.|Открытка достаточно большая для обоих наших посланий.
Do we have enough time to wrap it?|У нас достаточно времени, чтобы упаковать подарок?
We don't need to spend the whole budget.|Нам не нужно тратить весь бюджет.''',dialogue='''Ben|Do you think the paperback is interesting enough for Tara?|Думаешь, книга в мягкой обложке достаточно интересна для Тары?
Mila|Yes, and this one has a story she hasn't read.|Да, и в этой книге история, которую она не читала.
Ben|The assistant can include a gift receipt.|Продавец может вложить чек для обмена.
Mila|Perfect. Let's write something personal in the card.|Отлично. Давай напишем в открытке что-нибудь личное.''',extra='At the counter, Ben asks about the exchange policy. The assistant explains that the gift receipt does not show the price. Mila checks the cover and finds a short description of the story. She decides to leave enough space in the card for Ben to write his own message. They have money left, but they prefer to keep it rather than add an unnecessary gift. Their decision is based on Tara’s interests, not the size of the purchase.',question=['Why do they keep part of the budget?',['They want to buy a speaker later','They do not need an extra gift','The card is unavailable'],1],rule='Too + прилагательное + to-infinitive означает, что избыток свойства мешает действию: too heavy to carry. Прилагательное + enough + to-infinitive показывает достаточность: small enough to fit. Enough + существительное: enough space. Very не обязательно означает проблему.',ex=[C('The box is ___ heavy to carry on the bus.','too|enough|many',0,'Too heavy to carry describes a barrier.'),T('The card is big ___ for two messages.','enough','Enough follows big.'),O('Скажи: У нас достаточно места для открытки.','We have enough space for the card','Enough precedes a noun.')],can='Сравнить подарки с ограничением бюджета и объяснить выбор.',success='Дать два разных примера too/enough и обосновать покупку без превышения бюджета.'),
64:dict(words='''an opening photograph|фотография в начале экспозиции
 a camera lens|объектив фотоаппарата
 a street scene|уличная сцена
 an opening in the calendar|свободное время в календаре''',phrases='''Which picture do you find most interesting?|Какая фотография кажется тебе самой интересной?
What does this scene remind you of?|О чём тебе напоминает эта сцена?
Who took this photograph?|Кто сделал эту фотографию?
When do you usually have some free time?|Когда у тебя обычно бывает свободное время?
I'll check my schedule and get back to you.|Я проверю расписание и отвечу тебе.''',dialogue='''Alex|Which photograph do you like best in this room?|Какая фотография в этом зале нравится тебе больше всего?
Mila|The one of the station. What does it remind you of?|Та, где вокзал. О чём она тебе напоминает?
Alex|Family trips. Who takes the photographs in your family?|О семейных поездках. Кто фотографирует в твоей семье?
Mila|Usually me. I'll check my schedule and message you.|Обычно я. Я проверю расписание и напишу тебе.''',extra='Before leaving, Mila notices another photograph of an early morning street. She asks Alex who took it, and he points to the name printed beside the frame. He does not claim to know the photographer personally. They discuss whether they prefer pictures of people or buildings. Mila says she usually takes pictures of small details. Later, she checks her calendar and offers two possible times for coffee, without expecting Alex to accept either one immediately.',question=['What does Alex point to beside the frame?',['The camera price','The opening time','The photographer’s name'],2],rule='Вопрос к дополнению: What does Alex like? После does глагол без -s. Вопрос к подлежащему: Who takes the photographs? Здесь do/does не нужен. Если в конце нужен предлог, он остаётся: What does it remind you of? Which выбирает из известных вариантов; what задаёт более открытый вопрос.',ex=[C('___ took this photograph? The name is on the wall.','Who|Who did|Where',0,'Who is the subject of took.'),T('What does this picture remind you ___?','of','Remind someone of something.'),O('Спроси: Когда у тебя обычно есть свободное время?','When do you usually have free time','Do + subject + base form.')],can='Начать беседу по общему интересу и предложить встречу без давления.',success='Задать вопрос к подлежащему, два вопроса с do/does и договориться о следующем шаге.'),
65:dict(words='''an energy level|уровень сил
 a flexible arrangement|гибкая договорённость
 a weekend routine|порядок выходного дня
 a window seat in a café|место у окна в кафе''',phrases='''I prefer small gatherings to large events.|Я предпочитаю небольшие встречи большим мероприятиям.
I'd prefer not to go out late tonight.|Я предпочёл бы не выходить сегодня поздно.
Would a shorter walk work for you?|Тебе подойдёт более короткая прогулка?
We can decide on Sunday morning.|Мы можем решить утром в воскресенье.
I enjoy spending time with you, but I need some rest.|Мне нравится проводить с тобой время, но мне нужно отдохнуть.''',dialogue='''Alex|Would you prefer a short walk or breakfast on Sunday?|Ты предпочла бы короткую прогулку или завтрак в воскресенье?
Mila|I usually prefer walking to sitting indoors.|Обычно я предпочитаю прогулки сидению в помещении.
Alex|We can decide when we see the weather.|Можем решить, когда узнаем погоду.
Mila|That works for me. I don't want to make a firm plan yet.|Мне подходит. Пока я не хочу окончательно договариваться.''',extra='On Saturday evening, Mila sends a short message to confirm that she still wants to meet. Alex offers two options: a walk if the weather is dry, or breakfast in a sheltered café if it rains. Mila generally prefers walking to sitting indoors, but she is happy to choose a different plan when necessary. They agree to decide on Sunday morning. The conversation remains friendly because each person can express a preference without treating it as a demand.',question=['When do they intend to choose between the two options?',['On Friday','On Sunday morning','After the event'],1],rule='Prefer + noun/-ing описывает привычку; prefer A to B сравнивает однородные формы: prefer walking to driving. Would prefer to do — выбор сейчас или в конкретной ситуации. Отрицание: would prefer not to do. Вместо предпочтения можно предложить вариант вопросом Would a shorter walk work for you?',ex=[C('I would prefer ___ go out late tonight.','not to|to not going|not',0,'Would prefer not to + verb.'),T('She prefers walking ___ driving.','to','Both sides use -ing.'),O('Скажи: Я предпочитаю небольшие встречи большим мероприятиям.','I prefer small gatherings to large events','Prefer A to B.')],can='Выразить общее предпочтение и конкретное решение с учётом другого человека.',success='Различить prefer и would prefer, выразить отрицательное предпочтение и предложить альтернативу.'),
66:dict(words='''a firm commitment|твёрдая договорённость
 a suitable alternative|подходящая альтернатива
 an afternoon appointment|встреча во второй половине дня
 to decline respectfully|уважительно отказаться''',phrases='''I'd rather not commit to a late evening.|Я предпочёл бы не обещать позднюю встречу.
I'd rather meet on Saturday than stay out late tonight.|Я предпочёл бы встретиться в субботу, а не гулять допоздна сегодня.
Would you rather meet before lunch or after lunch?|Ты предпочёл бы встретиться до обеда или после?
Thanks for not taking it personally.|Спасибо, что не принял это на свой счёт.
Let's keep Saturday open until we know the time.|Давай пока не будем занимать субботу, пока не узнаем время.''',dialogue='''Alex|Would you rather meet before lunch or after lunch?|Ты предпочла бы встретиться до обеда или после?
Mila|After lunch, if that works for you.|После обеда, если тебе подходит.
Alex|Sure. I don't need an answer about the party.|Конечно. Мне не нужно, чтобы ты отвечала насчёт вечеринки.
Mila|Thanks. I'd rather agree on something I can really do.|Спасибо. Я предпочла бы договориться о том, что действительно смогу сделать.''',extra='On Saturday, Alex and Mila discuss the time of their walk. Alex offers a morning or afternoon meeting, and Mila chooses the afternoon because she wants a slow morning at home. They agree on a place near the park and leave the exact duration open. Alex does not ask Mila to explain every detail of her evening. Both understand that agreeing freely to one activity is better than making a promise just to avoid disappointing someone.',question=['Why does Mila choose an afternoon walk?',['She wants a slow morning','The park is closed in the morning','She has another party'],0],rule='Would rather + начальная форма без to: I’d rather walk. Отрицание would rather not + глагол. При сравнении: would rather walk than drive. Вопрос Would you rather A or B? даёт выбор. Эта схема относится к действию самого подлежащего; конструкции с другим подлежащим имеют другую грамматику.',ex=[C('Would you rather ___ before lunch or after lunch?','to meet|meeting|meet',2,'Would rather takes a bare infinitive.'),T('Complete: I would rather ___ (not / promise) anything yet.','not promise','Not comes before the base verb.'),O('Скажи: Я предпочёл бы прогуляться, а не идти на вечеринку.','I would rather walk than go to a party','Rather + base + than + base.')],can='Отказаться от приглашения, объяснить предпочтение и согласовать другое время.',success='Использовать rather без to в утверждении, отрицании и вопросе.'),
67:dict(words='''an exact pickup location|точное место, где нужно забрать кого-либо
 a written confirmation|письменное подтверждение
 an incorrect assumption|неверное предположение
 to clarify a detail|уточнить деталь''',phrases='''Could you confirm the exact meeting point?|Можешь подтвердить точное место встречи?
She asked me to repeat the address.|Она попросила меня повторить адрес.
He asked us not to arrive before four.|Он попросил нас не приезжать раньше четырёх.
I thought you said three thirty, but I wasn't sure.|Я подумал, что ты сказал половину четвёртого, но не был уверен.
Thanks for putting that in writing.|Спасибо, что написал это текстом.''',dialogue='''Ana|So we're meeting at four thirty near the station, right?|Значит, встречаемся в половине пятого возле вокзала, верно?
Ben|Exactly. Please wait by the main entrance.|Именно. Пожалуйста, жди у главного входа.
Ana|All right. You asked me to wait by the main entrance.|Хорошо. Ты попросил меня ждать у главного входа.
Ben|Thanks for checking. I'll see you on Friday.|Спасибо, что уточнила. Увидимся в пятницу.''',extra='In the written confirmation, Ben also gives the exact meeting point: the main entrance, not the bus stop beside the station. Ana repeats the time and place in her own words. Ben confirms both details. Later, Ana explains to a friend that Ben asked her to wait near the entrance. She has learned to check what she heard without blaming the speaker. If the meeting point changes, both friends will use a written message to avoid another misunderstanding.',question=['Where exactly should Ana wait?',['At the bus stop','At the main entrance','On the train'],1],rule='Ask + object + to-infinitive передаёт просьбу: He asked her to repeat the time. Для запрета: asked her not to wait. Объектные формы me/him/her/us/them обязательны вместо I/he/she/we/they. Не путай ask a question (задать вопрос) и ask someone to do something (попросить о действии).',ex=[C('Ben asked ___ to wait at the entrance.','she|her|hers',1,'Her is the object of asked.'),T('Complete: She asked them ___ (not / guess) the time.','not to guess','Ask + object + not to + verb.'),O('Передай просьбу: Он попросил меня подтвердить адрес.','He asked me to confirm the address','Ask + object + to-infinitive.')],can='Уточнить время и место и передать чужую просьбу без искажения.',success='Подтвердить два услышанных факта, использовать ask с объектом и не угадывать отсутствующие сведения.'),
68:dict(words='''a readable heading|читаемый заголовок
 a balanced layout|сбалансированная компоновка
 a constructive suggestion|конструктивное предложение
 to acknowledge effort|признать приложенные усилия''',phrases='''The heading looks clear even from a distance.|Заголовок выглядит понятным даже издалека.
You arranged the information very carefully.|Ты очень аккуратно расположил информацию.
Would you like one suggestion about the spacing?|Хочешь одно предложение по поводу интервалов?
I appreciate how much effort you put into this.|Я ценю, сколько усилий ты в это вложил.
The layout works well for a small poster.|Компоновка хорошо подходит для небольшого плаката.''',dialogue='''Nina|Would you like one suggestion about the spacing?|Хочешь одно предложение по поводу интервалов?
Leo|Yes, please. Is the text easy to read from a distance?|Да, пожалуйста. Текст легко читать издалека?
Nina|The heading is clear. You could leave a little more space below it.|Заголовок понятный. Можно оставить немного больше места под ним.
Leo|That helps. Thank you for explaining it so clearly.|Это помогает. Спасибо, что так понятно объяснила.''',extra='Leo asks Nina to look at the poster from the other side of the room. She can read the heading easily, but the smaller text is harder to see. She explains this carefully and suggests more space between the title and the next line. Leo makes a note of the idea rather than changing the whole design immediately. He appreciates that Nina describes what works well before offering a suggestion, and he asks another friend for feedback later.',question=['What is harder to see from across the room?',['The heading','The colours','The smaller text'],2],rule='Прилагательное после linking verbs be/look/sound описывает подлежащее: The poster looks clear. Наречие отвечает на «как?» при глаголе действия: She explained it clearly. Good — прилагательное, well — обычно наречие действия. Некоторые наречия имеют ту же форму, что прилагательное (fast, hard); не добавляй -ly автоматически.',ex=[C('The heading looks ___.','clearly|clear|clarity',1,'Looks links the subject to an adjective.'),T('She arranged the text ___ (careful/carefully).','carefully','The adverb describes how she arranged it.'),O('Скажи: Ты очень понятно объяснил эту идею.','You explained the idea very clearly','Clearly modifies explained.')],can='Дать конкретный комплимент, запросить разрешение на совет и ответить на обратную связь.',success='Различить adjective/adverb в четырёх примерах и написать уважительное сообщение с конкретной причиной.')}

# Exact source locations are discovered from existing packs. Preserve old prompt/card indices.
checks={}
for f in ASSETS.glob('context_checks*.js'):
 s=f.read_text();checks.update(json.loads(s[s.index('{\"mission-'):s.rfind('}')+1]))
result=[]
for f in sorted(ASSETS.glob('context_packs_*.js')):
 packs=read(f,PREFIX);changed=False
 for p in packs:
  if p['day'] not in D:continue
  d=D[p['day']];assert p.get('profile')!='extended-v1',f'Already extended {p["day"]}'
  for key in ('words','phrases','dialogue'):
   p[key]+= [list(map(str.strip,row)) for row in pairs(d[key])]
  p['reading']['paragraphs'].append(d['extra']);p['reading']['questions'].append(d['question']);p['grammar']['rule']+=' '+d['rule'];p['grammar']['exercises']+=d['ex'];p['profile']='extended-v1';p['quality']='authored-not-independently-reviewed';p['competency']={'prerequisites':'Базовые формы настоящего и прошедшего времени; изучить предыдущие занятия.','canDo':d['can'],'successCriteria':d['success'],'cefr':'A2-not-independently-calibrated','reviewDays':[1,3,7]}
  result.append({'pack':p,'checks':checks[p['id']],'source_shard':f.name});changed=True
 if changed:f.write_text(encode(packs,PREFIX),encoding='utf-8')
assert sorted(x['pack']['day'] for x in result)==list(range(62,69));DATA.mkdir(parents=True,exist_ok=True);(DATA/'month03-legacy-extensions.json').write_text(json.dumps(sorted(result,key=lambda r:r['pack']['day']),ensure_ascii=False,indent=2)+'\n')
print('Seven authored legacy extensions applied in place; old slots preserved. Not independent review.')
