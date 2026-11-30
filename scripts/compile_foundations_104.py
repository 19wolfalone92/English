#!/usr/bin/env python3
"""Compile manually authored foundation lessons, never synthesize lesson prose."""
import argparse,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data/foundations'; A=ROOT/'app/src/main/assets'
def load():
 rows=[]; p=None
 for line in (DATA/'lessons.txt').read_text().splitlines():
  if not line or line.startswith('#'):continue
  if line.startswith('@'):
   day,title,goal=line[1:].split('|'); day=int(day); p=dict(id=f'foundation-v1-{day:03d}',day=day,level='Pre-A1' if day<=15 else 'A1',title=title,goal=goal);rows.append(p);continue
  tag,value=line.split('|',1); assert p is not None
  key={'P':'pronunciation','G':'grammar','V':'words','F':'phrases','R':'reading','R2':'readingContinuation','D':'dialogue','Q':'readingCheck','Q2':'readingCheck2','Q3':'readingCheck3','X':'grammarCheck','T':'dictation','S':'speaking','W':'writing','N':'transfer'}[tag];assert key not in p
  if tag in ('V','F'): value=[x.split('=',1) for x in value.split(';')]
  if tag=='D':value=[x.split(':',1) for x in value.split('~')]
  if tag in ('Q','Q2','Q3','X'):
   q,opts,correct,explanation=value.split('|');value=dict(prompt=q,options=opts.split(';'),correct=int(correct),explanation=explanation)
  p[key]=value
 assert [p['day'] for p in rows]==list(range(1,61))
 fields={'id','day','level','title','goal','pronunciation','grammar','words','phrases','reading','readingContinuation','dialogue','readingCheck','readingCheck2','readingCheck3','grammarCheck','dictation','speaking','writing','transfer'}
 for p in rows:
  assert set(p)==fields,p['id'];assert len(p['words'])==8 and len(p['phrases'])==4 and len(p['dialogue'])>=4,p['id']
  for k in ('words','phrases','dialogue'):assert all(len(x)==2 and all(x) for x in p[k]),(p['id'],k)
  assert len(set(x[0].casefold() for x in p['words']))==8
  assert len(set(x[0].casefold() for x in p['phrases']))==4
  assert len(set(x[0] for x in p['dialogue']))>=2
  for k in ('readingCheck','readingCheck2','readingCheck3','grammarCheck'):
   q=p[k];assert len(q['options'])==3 and len(set(q['options']))==3 and 0<=q['correct']<3 and q['explanation']
  assert all(p[k] for k in fields)
 for k in ('title','reading','goal','transfer'):assert len(set(p[k] for p in rows))==60,k
 return rows

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();rows=load();raw='window.WOLFIE_FOUNDATION_DATA='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n';out=A/'foundations_data.js'
 if a.check:assert out.read_text()==raw,'compiled data mismatch'
 else:out.write_text(raw)
 print(json.dumps({'lessons':len(rows),'Pre-A1':15,'A1':45,'word_slots':480,'phrase_slots':240,'dialogues':60,'reading_questions':180,'grammar_questions':60,'scope':'authored foundation lessons; not 60-minute qualified'}))
if __name__=='__main__':main()
