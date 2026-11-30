#!/usr/bin/env python3
"""Compile independent contextual bilingual tasks and revision prompts; no timing claim."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'data/foundations/production-110.tsv'; OUT=ROOT/'app/src/main/assets/foundation_production.js'
def load():
 rows={}
 for i,line in enumerate(SRC.read_text().splitlines(),1):
  day,en,ru,reverse,answers,why,revision=line.split('|'); assert int(day)==i
  assert all(x.strip() for x in (en,ru,reverse,answers,why,revision))
  assert all(x.strip() for x in ru.split('~')+answers.split('~'))
  rows[f'foundation-v1-{i:03d}']={'direct':{'prompt':en,'answers':ru.split('~')},'reverse':{'prompt':reverse,'answers':answers.split('~')},'explanation':why,'revision':revision}
 for i,line in enumerate((ROOT/'data/foundations/prea1-support-110.tsv').read_text().splitlines(),1):
  day,gloss,*questions=line.split('|');assert int(day)==i and i<=15 and len(questions)==4 and gloss and all(questions)
  rows[f'foundation-v1-{i:03d}']['support']={'gloss':gloss,'questions':dict(zip(['r','r2','r3','xL'],questions))}
 assert sum('support' in r for r in rows.values())==15
 assert len(rows)==60
 for key in ('direct','reverse','revision'):
  assert len({json.dumps(x[key],ensure_ascii=False) for x in rows.values()})==60
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();rows=load();raw='window.WOLFIE_FOUNDATION_PRODUCTION='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n'
 if a.check:assert OUT.read_text()==raw
 else:OUT.write_text(raw)
 print('PASS 60 contextual translation pairs and revision criteria; deterministic compile')
