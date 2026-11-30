#!/usr/bin/env python3
"""Fresh authored internal practice exam bank; old form IDs and reports unchanged.
Option ordering is reproducible and independent of original author index. Not a secret exam.
"""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'data/exams/exams-110.txt'; OUT=ROOT/'app/src/main/assets/diagnostic_exams.js'
SKILLS={'V':'Vocabulary','G':'Grammar','R':'Reading','L':'Listening'}
RUBRICS={
'A1':{'speaking':['Передача нужных сведений','Понятность простых фраз','Ответ на реплику собеседника','Базовая грамматическая точность'],'writing':['Выполнение всех пунктов задания','Понятные простые предложения','Базовый порядок слов и формы','Читаемость и правописание']},
'A2':{'speaking':['Обмен конкретными сведениями','Поддержание простого взаимодействия','Связность и причины выбора','Понятность и языковая точность'],'writing':['Полнота практической информации','Связность простого сообщения','Уместность тона','Лексико-грамматическая точность']},
'B1':{'speaking':['Развёрнутость позиции и причины','Реакция на мнение партнёра','Связность и беглость','Грамматическая точность и диапазон'],'writing':['Аргументированность и выполнение задачи','Логическая организация','Уместность регистра','Диапазон и точность языка']},
'B2':{'speaking':['Анализ аргументов и доказательств','Гибкое взаимодействие и контраргумент','Связность развёрнутой позиции','Точность, диапазон и понятность'],'writing':['Оценка доказательств и альтернатив','Связная аргументация и структура','Регистр и лексическая точность','Грамматический диапазон и точность']}}
SCALE='Ручная оценка каждого критерия 0–3: 0 — доказательств нет; 1 — частично и с существенными пробелами; 2 — в основном выполнено, отдельные ошибки; 3 — выполнено убедительно. 0–12 отдельно по каждому открытому навыку. Автоматический балл CEFR не присваивается.'
def load():
 forms=[]; f=None; counters={}
 for n,raw in enumerate(SRC.read_text().splitlines(),1):
  if not raw.strip():continue
  parts=raw.split('|'); k=parts[0]
  if k.startswith('@'):
   level=k[1:];letter,title=parts[1:];assert level in RUBRICS and letter in ('a','b');f={'id':f'diagnostic-{level}-{letter}-v3','level':level,'form':letter,'title':title,'examProfile':'authored-v3','items':[],'rubric':{**RUBRICS[level],'scale':SCALE}}; forms.append(f);counters={s:0 for s in SKILLS};continue
  assert f is not None,n
  if len(parts)==2 and k in ('R','L','W','S'):
   field={'R':'passage','L':'listeningScript','W':'writing','S':'speaking'}[k];assert field not in f,n;f[field]=parts[1];continue
  assert k in SKILLS and len(parts) in (3,4),n
  counters[k]+=1; id=k.lower()+str(counters[k]); q={'id':id,'skill':SKILLS[k],'prompt':parts[1]}
  if len(parts)==4:
   options=parts[2].split('~');correct=int(parts[3]);assert len(options)==3 and len(set(options))==3 and 0<=correct<3,n
   key=f['id']+'|'+id; order=sorted(range(len(options)),key=lambda i:hashlib.sha256((key+'|'+str(i)).encode()).digest());q.update(options=[options[i] for i in order],correct=order.index(correct))
  else:
   q['answers']=parts[2].split('~');assert all(q['answers']),n
  f['items'].append(q)
 assert len(forms)==8 and len({f['id'] for f in forms})==8
 assert len({q['prompt'] for f in forms for q in f['items']})==192
 for f in forms:
  assert all(f.get(k) for k in ('passage','listeningScript','writing','speaking'));assert len(f['items'])==24
  assert all(sum(q['skill']==skill for q in f['items'])==6 for skill in SKILLS.values())
 return forms
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();rows=load();raw='window.WOLFIE_DIAGNOSTIC_EXAMS='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n'
 if a.check:assert OUT.read_text()==raw
 else:OUT.write_text(raw)
 print('PASS 8 fresh authored forms, 192 objective items (48/skill), 16 open prompts; no CEFR claim')
