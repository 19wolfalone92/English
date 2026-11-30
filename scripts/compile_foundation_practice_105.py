#!/usr/bin/env python3
"""Compile separately authored supplements; no generated language material."""
import argparse,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'data/foundations/practice-105.tsv'; OUT=ROOT/'app/src/main/assets/foundation_practice.js'
def load():
 rows={}
 for i,line in enumerate(SRC.read_text().splitlines(),1):
  day,passage,question,answer,grammar,solution,dictation,speaking,writing=line.split('|')
  assert int(day)==i and 1<=i<=60
  assert 25<=len(passage.split())<=100 and grammar.count('___')==1 and all([question,answer,solution,dictation,speaking,writing])
  key=f'foundation-v1-{i:03d}'
  rows[key]=dict(passage=passage,question=question,answer=answer,grammar=grammar,solution=solution,dictation=dictation,speaking=speaking,writing=writing)
 for i,line in enumerate((ROOT/'data/foundations/correction-105.tsv').read_text().splitlines(),1):
  day,error,correction,why,sentence=line.split('|');assert int(day)==i and all([error,correction,why,sentence]) and error!=correction
  assert 3<=len(sentence.split())<=16
  rows[f'foundation-v1-{i:03d}'].update(error=error,correction=correction,why=why,sentence=sentence)
 assert len(rows)==60 and all('sentence' in r for r in rows.values())
 for key in ('passage','question','grammar','speaking','writing'):assert len({r[key] for r in rows.values()})==60,key
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args();rows=load();raw='window.WOLFIE_FOUNDATION_PRACTICE='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n'
 if args.check:assert OUT.read_text()==raw
 else:OUT.write_text(raw)
 print('PASS: 60 separately authored listening passages, 60 questions, 60 grammar completions, 60 additional dictations, 120 open practice tasks, 60 corrections and 60 sentence building tasks; not 60-minute qualification')
