#!/usr/bin/env python3
"""Append authored material to legacy days 92–98 without moving existing cards or answer slots.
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
92:dict(words='''an inspection receipt|квитанция о диагностике
 a repair authorisation|разрешение на ремонт
 a temporary replacement|временная замена
 a collection notification|уведомление о готовности''',phrases='''You don't have to approve the repair immediately.|Вам не нужно сразу согласовывать ремонт.
Do I have to sign this repair authorisation?|Мне нужно подписать разрешение на ремонт?
Please list the parts and labour separately.|Пожалуйста, укажите детали и работу отдельно.
I must not lose the inspection receipt.|Мне нельзя потерять квитанцию о диагностике.
Can you send a collection notification by text?|Можете сообщить о готовности сообщением?''',dialogue='''Mila|Do I have to approve a repair today?|Мне нужно согласовать ремонт сегодня?
Assistant|No, you can wait until you receive the estimate.|Нет, можно дождаться предварительной стоимости.
Mila|Please list the parts and labour separately.|Пожалуйста, укажите детали и работу отдельно.
Assistant|Certainly. Keep this inspection receipt.|Конечно. Сохраните квитанцию о диагностике.''',extra='Before leaving the shop, Mila receives a receipt describing the device and the reported charging problem. She asks whether she must decide about the repair that day. The assistant explains that she can wait for the estimate, which will list the possible parts and labour separately. Mila keeps the receipt and asks for a written notification when the inspection is complete.',question=['When does Mila have to approve paid work?',['Immediately','She can wait for the estimate','Before the inspection'],1],rule='Must not выражает запрет; do not have to — отсутствие обязанности. Эти выражения не взаимозаменяемы. Вопрос о необходимости: Do I have to sign? После does употребляется have, а не has.',ex=[C('You ___ pay until you approve the estimate. There is no obligation.','do not have to|must not|has to',0,'No obligation: do not have to.'),T('Complete: Does the customer ___ (have to / sign) today?','have to sign','After does use have.'),O('Скажи: Мне не нужно решать сегодня.','I do not have to decide today','No obligation.')],can='Объяснить симптомы и уточнить условия разрешения ремонта.',success='Различить запрет и отсутствие обязанности, спросить о стоимости и подтверждении.'),
93:dict(words='''a flexible membership|гибкий абонемент
 a class attendance record|журнал посещения занятий
 a recovery day|день восстановления
 a realistic routine|реалистичный режим''',phrases='''I rarely have free time before nine.|У меня редко бывает свободное время до девяти.
I'm usually free on Thursday evenings.|Обычно я свободен по вечерам в четверг.
I sometimes change my work schedule.|Иногда у меня меняется рабочий график.
Can I book each class separately?|Можно записываться на каждое занятие отдельно?
I want a routine I can maintain.|Я хочу режим, которого смогу придерживаться.''',dialogue='''Ben|I'm usually free on Thursday evenings.|Обычно я свободен вечером в четверг.
Staff|You can book each class separately.|Можно записываться на каждое занятие отдельно.
Ben|I sometimes work late on Tuesdays.|Иногда я работаю допоздна по вторникам.
Staff|Then a flexible membership may suit you better.|Тогда гибкий абонемент может подойти вам лучше.''',extra='At the end of the session Ben writes two possible evenings in his calendar. He is usually free on Thursday, but Tuesday sometimes conflicts with work. The instructor encourages him to choose a realistic schedule and to review it after a month. Ben asks about a flexible membership, so he will not pay for a class that he knows he cannot attend.',question=['Why might a flexible membership suit Ben?',['His work schedule sometimes changes','He has no interest in exercise','He wants a yearly plan'],0],rule='Rarely и never обычно стоят перед смысловым глаголом; с be — после него: I am rarely late. Sometimes может стоять в начале предложения. Не добавляй not к never в стандартном английском.',ex=[C('I am ___ free on Thursday evenings.','usually|usual|usually am',0,'After am.'),T('Put rarely in the usual position: He misses a class.','he rarely misses a class','Before the main verb.'),O('Скажи: Иногда я работаю допоздна.','I sometimes work late','Frequency adverb.')],can='Обсудить регулярность, свободное время и пробные занятия.',success='Назвать привычки и согласовать выполнимое расписание.'),
94:dict(words='''a separate container|отдельная ёмкость
 an oven timer|таймер духовки
 a labelled ingredient|подписанный ингредиент
 a second attempt|вторая попытка''',phrases='''Read the whole recipe before starting.|Прочитай весь рецепт перед началом.
Keep the ingredients in separate containers.|Храни ингредиенты в отдельных ёмкостях.
Don't answer messages while measuring.|Не отвечай на сообщения во время измерения.
Set the timer before you leave the kitchen.|Установи таймер перед тем, как выйти из кухни.
Let's write down what went wrong.|Давай запишем, что пошло не так.''',dialogue='''Ben|Should I write the ingredients on the containers?|Мне подписать ингредиенты на ёмкостях?
Mila|Yes. Keep the salt separate from the sugar.|Да. Держи соль отдельно от сахара.
Ben|I'll set the timer now.|Я сейчас установлю таймер.
Mila|And don't answer messages while measuring.|И не отвечай на сообщения во время измерения.''',extra='Before the second attempt, they label the containers and read the complete recipe once more. Ben sets the timer and puts his phone on a shelf away from the table. After the cake is ready, he writes a short note about the mistake so that he can remember what to do differently next time.',question=['What does Ben do with his phone?',['Puts it away from the table','Uses it to measure','Leaves it in the oven'],0],rule='В последовательности инструкций используются first, then, next, finally. После before/after можно употреблять герундий: before mixing. Do not + base form для отрицательной инструкции.',ex=[C('___ the containers before mixing.','Label|To label|Labels',0,'Imperative.'),T('Complete: Do not ___ (touch) the hot tray.','touch','Do not + base verb.'),O('Скажи: Затем установи таймер.','Then set the timer','Sequence marker + imperative.')],can='Дать последовательную инструкцию и объяснить ошибку.',success='Использовать три положительные и две отрицательные инструкции.'),
95:dict(words='''a donation collection point|пункт сбора пожертвований
 a working desk lamp|исправная настольная лампа
 a damaged surface|повреждённая поверхность
 a reusable storage box|многоразовый ящик для хранения''',phrases='''This box is less bulky than the old one.|Этот ящик менее громоздкий, чем старый.
The lamp is still useful despite the scratch.|Лампа всё ещё полезна, несмотря на царапину.
I'd like to check the condition first.|Я хотел бы сначала проверить состояние.
The smaller boxes are easier to carry.|Маленькие ящики легче нести.
Please leave unwanted items at the donation point.|Пожалуйста, оставляйте ненужные вещи в пункте сбора.''',dialogue='''Ben|These smaller boxes are easier to carry.|Эти маленькие ящики легче нести.
Volunteer|They are less bulky than the large one.|Они менее громоздкие, чем большой.
Ben|Can I leave the book here for someone else?|Могу оставить здесь книгу для кого-нибудь ещё?
Volunteer|Yes, at the donation collection point.|Да, в пункте сбора пожертвований.''',extra='Before leaving, Ben compares two sets of boxes. The larger set is useful but difficult to carry on the bus. The smaller boxes are less bulky and fit inside his bag. He leaves his book at the donation point and thanks the volunteers. He has chosen an item according to his needs rather than its original price.',question=['Why does Ben prefer the smaller boxes?',['They are easier to carry','They have a higher price','They are broken'],0],rule='Less bulky означает меньшую степень громоздкости; easier — сравнительная степень easy. Для одинаковой степени употребляй as + adjective + as. Не сочетай more с окончанием -er.',ex=[C('These boxes are ___ bulky than the large ones.','less|least|few',0,'Less + adjective.'),T('Complete: The smaller bag is ___ (easy) to carry.','easier','Easy → easier.'),O('Скажи: Этот ящик не такой тяжёлый, как тот.','This box is not as heavy as that one','Not as ... as.')],can='Сравнить состояние и пригодность подержанных вещей.',success='Дать обоснованный выбор с less, -er и as ... as.'),
96:dict(words='''a collection confirmation|подтверждение получения
 a personal description|личное описание
 a lost-item reference|номер обращения о находке
 a private detail|личная подробность''',phrases='''Was there a small key inside the wallet?|Внутри бумажника был маленький ключ?
Were there any other identifying details?|Были ли другие отличительные признаки?
There was no name on the outside.|Снаружи не было имени.
Could you give me a lost-item reference?|Не могли бы вы дать номер обращения о находке?
I can describe the contents in private.|Я могу описать содержимое лично.''',dialogue='''Employee|Were there any other identifying details?|Были ли другие отличительные признаки?
Ben|There was a small key inside as well.|Внутри также был маленький ключ.
Employee|That matches our record. Here is your reference number.|Это совпадает с нашей записью. Вот номер обращения.
Ben|Thank you. I'll bring identification tomorrow.|Спасибо. Завтра принесу удостоверение личности.''',extra='The employee gives Ben a reference number and asks him not to publish personal details online. Ben writes down the number and agrees to describe the contents privately at the desk. When he collects the wallet, the employee records that the item has been returned. Ben checks that the wallet is his before thanking the staff.',question=['Why does Ben keep the reference number?',['To identify the lost-item record','To buy popcorn','To choose a seat'],0],rule='Отрицание: There was not a key / There were no keys. В вопросе was/were ставятся перед there. Any обычно употребляется в вопросах и отрицаниях, но не ограничивается ими.',ex=[C('___ there a name on the wallet?','Was|Were|Are',0,'Singular name.'),T('Complete: There ___ no tickets left in the pocket yesterday.','were','Plural tickets.'),O('Спроси: Внутри были какие-нибудь карточки?','Were there any cards inside','Were there + plural.')],can='Описать находку и запросить подтверждение.',success='Различить was/were, назвать три проверяемых признака без публикации личных данных.'),
97:dict(words='''a sewing repair quote|смета ремонта одежды
 a fabric sample|образец ткани
 a repair receipt|квитанция о ремонте
 a replacement fastening|сменная застёжка''',phrases='''Is a smaller repair quicker than a full replacement?|Небольшой ремонт быстрее полной замены?
The original fastening is stronger than this one.|Исходная застёжка прочнее этой.
I'd like the cheaper option if it is suitable.|Я хотел бы более дешёвый вариант, если он подходит.
Please let me know before the cost changes.|Пожалуйста, сообщите мне до изменения стоимости.
The collection date is more important than the colour.|Дата получения важнее цвета.''',dialogue='''Maya|Is changing the slider quicker than replacing the zip?|Замена бегунка быстрее замены молнии?
Tailor|Usually, yes, if the rest is in good condition.|Обычно да, если остальное в хорошем состоянии.
Maya|Please call me before the price changes.|Пожалуйста, позвоните до изменения цены.
Tailor|Of course. Keep the repair receipt until Friday.|Конечно. Сохраните квитанцию до пятницы.''',extra='Maya checks the written estimate and asks whether the collection date is the same for both repair options. The tailor says that a smaller repair is often quicker, but he needs to inspect the fastening first. Maya agrees to receive a call if the estimate changes. She keeps the receipt and makes a note of Friday in her calendar.',question=['What will the tailor do if the estimate changes?',['Call Maya','Replace the jacket without asking','Keep the receipt'],0],rule='Quick → quicker, strong → stronger, suitable → more suitable. Much перед сравнительной степенью усиливает различие: much cheaper. Не употребляй very cheaper.',ex=[C('The smaller repair may be ___ quicker.','much|very|most',0,'Much + comparative.'),T('Complete: This fastening is ___ (strong) than the other.','stronger','Short adjective + er.'),O('Скажи: Эта смета более подробная, чем та.','This estimate is more detailed than that one','Long adjective + more.')],can='Сравнить сроки и стоимость ремонта, согласовать изменения.',success='Сделать три корректных сравнения и подтвердить условия.'),
98:dict(words='''a sleeve length|длина рукава
 a fitting-room check|проверка в примерочной
 a replacement size|заменяющий размер
 a receipt reference|номер квитанции''',phrases='''The sleeves are not long enough.|Рукава недостаточно длинные.
This size is large enough but too loose.|Этот размер достаточно большой, но слишком свободный.
Could I check the sleeve length before deciding?|Можно проверить длину рукава, прежде чем решить?
Do I have enough time to exchange it?|У меня достаточно времени для обмена?
Please include the receipt reference on the new document.|Пожалуйста, укажите номер квитанции в новом документе.''',dialogue='''Sam|Could I check the sleeve length before deciding?|Можно проверить длину рукава, прежде чем решить?
Assistant|Of course. The fitting room is over there.|Конечно. Примерочная там.
Sam|These sleeves are long enough. Is the price the same?|Эти рукава достаточно длинные. Цена та же?
Assistant|Yes. I'll print a new receipt for the exchange.|Да. Я распечатаю новый чек на обмен.''',extra='Sam asks his brother to check the sleeve length before the exchange is final. The new shirt is comfortable and the sleeves are long enough. The assistant prints a receipt showing the original purchase and the replacement size. Sam keeps the document and decides to check measurements more carefully when buying clothes as gifts in the future.',question=['What does the new receipt show?',['The original purchase and replacement size','The assistant’s address','A different price only'],0],rule='Enough предшествует существительному, но следует за прилагательным: enough time, long enough. Too + adjective + to-infinitive выражает препятствие: too tight to wear comfortably.',ex=[C('The sleeves are not ___ enough.','long|length|longer than',0,'Adjective + enough.'),T('Complete: We have ___ time for the exchange. Use enough.','enough','Enough before noun.'),O('Скажи: Куртка слишком тесная, чтобы носить её удобно.','The jacket is too tight to wear comfortably','Too + adjective + to.')],can='Объяснить размер и уточнить условия обмена.',success='Применить too/enough в трёх конструкциях и подтвердить цену.')}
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
assert sorted(x['pack']['day'] for x in result)==list(range(92,99));DATA.mkdir(parents=True,exist_ok=True);(DATA/'month04-legacy-extensions.json').write_text(json.dumps(sorted(result,key=lambda r:r['pack']['day']),ensure_ascii=False,indent=2)+'\n')
print('Seven authored legacy extensions applied in place; old slots preserved. Not independent review.')
