#!/usr/bin/env python3
"""Append manually authored pronunciation/dictation to 20 existing lessons; never alter stable IDs."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data/curriculum'; A=ROOT/'app/src/main/assets'
PREFIX='window.WOLFIE_CONTEXT_PACKS=(window.WOLFIE_CONTEXT_PACKS||[]).concat('
SUP={int(day):(pron,dic) for day,pron,dic in (x.split('\t') for x in (DATA/'depth-supplement-104.tsv').read_text().splitlines())}
assert set(SUP)==set(range(61,81))
COMP={69:('Introductions, present simple, short answers','Представить родственника и задать нейтральные вопросы при знакомстве.','Ask three appropriate questions and introduce one person without inventing personal information.'),70:('Polite requests, would like, preference','Выразить поддержку и предложить выбор между разговором и отдыхом.','Offer two choices, acknowledge the response, and avoid assuming the other person wants advice.')}
def enrich(p):
 if p['day'] not in SUP:return False
 day=p['day'];p['pronunciation'],p['dictation_script']=SUP[day]
 if day in COMP:
  a,b,c=COMP[day];p['competency']={'prerequisites':a,'canDo':b,'successCriteria':c,'cefr':'A2-not-independently-calibrated','reviewDays':[1,3,7]}
 return True

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args();seen=set();inv=json.loads((DATA/'inventory.json').read_text());files=set()
 for batch in inv['batches']:
  path=DATA/batch['file'];rows=json.loads(path.read_text());changed=False
  for row in rows:
   p=row['pack'];old=json.dumps(p,ensure_ascii=False)
   if enrich(p):seen.add(p['day']);changed|=old!=json.dumps(p,ensure_ascii=False)
  if changed:
   assert not args.check,path;path.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
  if set(batch['days'])&set(SUP):files.add(batch['shard'])
 for path in A.glob('context_packs_*.js'):
  raw=path.read_text();rows=json.loads(raw[len(PREFIX):-3]);changed=False
  for p in rows:
   old=json.dumps(p,ensure_ascii=False)
   if enrich(p):seen.add(p['day']);changed|=old!=json.dumps(p,ensure_ascii=False)
  if changed:
   assert not args.check,path;path.write_text(PREFIX+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+');\n')
 assert seen==set(SUP);print('PASS: 20 manually authored depth supplements; no profile or original exercise changes')
if __name__=='__main__':main()
