#!/usr/bin/env python3
"""Compile human-authored thematic lessons, without generating lesson prose.
New thematic records use the unchanged 6/5/4/3/3/5/3 basic standard.
The 90-word minimum, exact IDs, transfer isolation, and distinct texts are enforced.
No claim of extended, independently reviewed, or 60-minute qualification.
"""
import argparse,json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data/curriculum'; A=ROOT/'app/src/main/assets'
PREFIX='window.WOLFIE_CONTEXT_PACKS=(window.WOLFIE_CONTEXT_PACKS||[]).concat('
CHECK='window.WOLFIE_CONTEXT_CHECKS=Object.assign(window.WOLFIE_CONTEXT_CHECKS||{},'
def load():
 out=[]; seen=set()
 for f in sorted(DATA.glob('thematic-106-*.txt')):
  for block in f.read_text().strip().split('\n===\n'):
   lines=block.strip().splitlines(); day,title,ru,goal=lines[0].split('|'); day=int(day); assert 151<=day<=300 and day not in seen;seen.add(day)
   sections={}
   for line in lines[1:]:
    k,v=line.split('|',1);sections.setdefault(k,[]).append(v)
   assert set(sections)==set('W D P R Q L G E T S Y N'.split()),(day,sections.keys())
   def one(k):assert len(sections[k])==1,(day,k);return sections[k][0]
   words=[v.split('|') for v in sections['W']];dialogue=[v.split('|') for v in sections['D']];extra=one('P').split('|');phrases=[x[1:] for x in dialogue]+[extra];paragraphs=sections['R'];grammar=one('G').split('|');pron,dictation=one('N').split('|');level='B1' if day<=210 else 'B2'
   assert len(words)==6 and len(dialogue)==4 and len(phrases)==5 and len(paragraphs)>=2 and len(' '.join(paragraphs).split())>=90,(day,'size',len(' '.join(paragraphs).split()))
   assert all(len(x)==2 and all(x) for x in words+phrases);assert all(len(x)==3 and all(x) for x in dialogue);assert len(set(x[0] for x in dialogue))>=2;assert len(grammar)==5
   def q(v,i):
    p,*options=v.split('|'); assert len(options)==3 and len(set(x.casefold() for x in options))==3 and all(options); shift=(day+i)%3;return [p,options[shift:]+options[:shift],(-shift)%3]
   def e(v,i):
    p,right,wrong1,wrong2,why=v.split('|');return ['choice',*q('|'.join((p,right,wrong1,wrong2)),i),why]
   reading=[q(v,i) for i,v in enumerate(sections['Q'])]; listening=q(one('L'),3);ex=[e(v,i) for i,v in enumerate(sections['E'])];checks=[e(v,i+3) for i,v in enumerate(sections['T'])];assert len(reading)==len(ex)==len(checks)==3
   speaking=sections['S'];writing=sections['Y'];assert len(speaking)==5 and len(writing)==3
   assert len(set(x[0].casefold() for x in words))==6 and len(set(x[0].casefold() for x in phrases))==5
   pack=dict(id=f'mission-v2-{day:03}',day=day,level=level,title=title,ru=ru,goal=goal,version=1,quality='authored-not-independently-reviewed',grammar=dict(zip(['title','rule','pattern','example','pitfall'],grammar),exercises=ex),words=words,phrases=phrases,reading=dict(title=title,paragraphs=paragraphs,questions=reading),dialogue=dialogue,listening=listening,speaking=speaking,writing=writing,model=extra[0],pronunciation=pron,dictation_script=dictation,competency=dict(prerequisites='Предыдущие темы курса; базовые формы и связная речь.',canDo=goal,successCriteria='Ответить на вопросы по тексту; выполнить перенос грамматической конструкции; записать самостоятельный ответ по цели урока.',cefr=level+'-not-independently-calibrated',reviewDays=[1,3,7]))
   out.append((pack,checks))
 return sorted(out,key=lambda x:x[0]['day'])
if __name__=='__main__':
 rows=load(); print(json.dumps({'thematic_source_rows':len(rows),'days':[p['day'] for p,c in rows],'scope':'intermediate authored source; production compiled via compile_extended_106.py'},ensure_ascii=False))
