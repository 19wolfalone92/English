#!/usr/bin/env python3
"""Original authored lesson for day 151, not independently CEFR reviewed."""
import author_month05 as a
import json
from pathlib import Path
a.lessons.clear()
a.lesson(151,'Reconnecting with an old friend','Встреча со старым другом','Различать жизненный опыт, конкретное событие в прошлом и отношения, продолжающиеся сейчас.','Present Perfect and Past Simple with since / for','Present Perfect (have/has + V3) сообщает об опыте без завершённого времени или о состоянии, которое продолжается сейчас. Past Simple обозначает завершённое событие в прошлом: We met in 2014. Since вводит начальную точку, for — длительность. С глаголом состояния know обычно используют Present Perfect Simple, а не Continuous.','We met at college in 2014. We have known each other since then.','Не говори I know her since 2014; правильно I have known her since 2014. Не смешивай have met и конкретное завершённое время last year.',
'''a college acquaintance|знакомый по колледжу
a mutual friend|общий друг
a reunion invitation|приглашение на встречу выпускников
a lasting friendship|долгая дружба
a shared memory|общее воспоминание
a brief exchange|короткий обмен сообщениями
a familiar voice|знакомый голос
a period of silence|период отсутствия общения
a long-distance friendship|дружба на расстоянии
a change of circumstances|изменение обстоятельств''',
'''We first met during a college project.|Мы впервые встретились во время учебного проекта.
I have known him since our first year at college.|Я знаю его с первого курса колледжа.
We have kept in touch through a mutual friend.|Мы поддерживали связь через общего друга.
When did you last speak to her in person?|Когда ты в последний раз разговаривал с ней лично?
We lost contact after the summer of 2018.|Мы потеряли связь после лета 2018 года.
Have you ever attended a reunion?|Ты когда-нибудь посещал встречу выпускников?
I have not heard his voice for several years.|Я не слышал его голос несколько лет.
Our circumstances have changed since we graduated.|Наши обстоятельства изменились с момента выпуска.
It was good to hear from you last night.|Было приятно получить от тебя сообщение вчера вечером.
We can catch up without trying to recreate the past.|Мы можем пообщаться и узнать новости, не пытаясь воссоздать прошлое.''',
'''Sam|Have you heard from Nina recently?|Ты недавно получал вести от Нины?
Alex|Yes, she sent me a reunion invitation yesterday.|Да, вчера она прислала приглашение на встречу выпускников.
Sam|How long have you known her?|Как долго ты её знаешь?
Alex|Since our first year at college. We worked on a project together in 2014.|С первого курса колледжа. В 2014 году мы вместе работали над проектом.
Sam|Have you seen her since graduation?|Ты видел её после выпуска?
Alex|Only once. We met at a station in 2019, but we have exchanged messages since then.|Только один раз. Мы встретились на вокзале в 2019 году, но с тех пор обменивались сообщениями.
Sam|Are you going to the reunion?|Ты собираешься на встречу выпускников?
Alex|I think so. I would like to hear how everyone is doing now.|Думаю, да. Хотелось бы узнать, как у всех сейчас дела.''',
'''Alex receives an unexpected invitation to a college reunion. Nina, an old friend, has organised the event with two former classmates. Alex has known Nina since their first year at college, when they worked together on a presentation. They graduated in 2017 and moved to different towns. For a while, they exchanged messages every week, but their conversations gradually became less frequent.

Last night Alex called Nina for the first time in several years. She explained that she had changed jobs and started taking evening classes. Alex told her about a recent move and asked whether anyone else from their group had replied. They discovered that they still had several mutual friends. They agreed to meet at the reunion, but neither expected the evening to feel exactly like their college days. Alex realised that keeping a friendship does not require living in the past; it requires showing an interest in the person who exists today.''',
'''Who organised the reunion?|Nina and two former classmates|Alex alone|A former teacher
When did Alex and Nina graduate?|In 2017|In 2014|Last night
How did they maintain contact for a while?|They exchanged messages every week|They lived in the same house|They attended classes together every evening
What does Alex realise about friendship?|It involves interest in the person today|It requires recreating every past event|It depends on daily meetings''',
'When did Nina send the invitation?|Yesterday|In 2019|At graduation',
'''C|I ___ Nina since my first year at college.|have known|know;have been knowing|A continuing state uses present perfect simple.
C|They ___ in 2017.|graduated|have graduated;has graduated|The finished year requires past simple.
T|Complete: We have lived in different towns ___ six years.|for||For introduces a duration.
O|Собери: Мы знаем друг друга с 2014 года.|We have known each other since 2014||Continuing state with since.
T|Переведи: Я ещё не ответил на приглашение.|I have not replied to the invitation yet|I haven't replied to the invitation yet|Unfinished current situation with yet.
C|When ___ you last meet him?|did|have;were|A specific completed event uses did + base form.''',
'''C|Our neighbours ___ each other for more than a decade.|have known|know;have been knowing|Continuing state with for.
T|Complete: She ___ (call) me at eight last night.|called||Finished time takes past simple.
T|Переведи: Мы поддерживаем связь с тех пор, как переехали.|We have kept in touch since we moved|We've kept in touch since we moved|Present perfect with a past starting event.''',
'Describe how you met someone you still know, using a fictional example if you prefer.|Ask a partner about an experience without naming a date.|Ask two follow-up questions about a specific meeting.|Explain a friendship that has changed over time without blaming either person.|Role-play the first two minutes of a reunion conversation.',
'Write a 90-word reply to an old friend, contrasting two finished events with two present results.|Write a short biography of a fictional friend using since and for.|Write a reunion invitation and one follow-up question that does not pressure the recipient.',
'We met in 2014. We have known each other since then, although we have lived in different towns for several years.','Использовать не менее двух корректных Past Simple и двух Present Perfect, различать since и for.','acquaintance /əˈkweɪntəns/; reunion /ˌriːˈjuːniən/; known /nəʊn/; practise the stressed syllables and silent k.','We have known each other since college, but we last met in person several years ago.')
if __name__=='__main__':
 (a.ROOT/'data/curriculum/month06-1.json').write_text(json.dumps(a.lessons,ensure_ascii=False,indent=2)+'\n')
