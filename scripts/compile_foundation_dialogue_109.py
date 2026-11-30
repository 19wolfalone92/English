#!/usr/bin/env python3
"""Compile separately authored constrained roleplay; no ASR or CEFR claim."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'data/foundations/dialogue-109.tsv'; OUT=ROOT/'app/src/main/assets/foundation_dialogue.js'
def load():
 rows={}
 for i,line in enumerate(SRC.read_text().splitlines(),1):
  day,scene,p0,a0,e0,p1,a1,e1,task=line.split('|'); assert int(day)==i
  turns=[]
  for prompt,raw,explanation in [(p0,a0,e0),(p1,a1,e1)]:
   answers=raw.split('~');assert prompt and explanation and all(answers) and len(answers)==len(set(answers)); turns.append(dict(prompt=prompt,answers=answers,explanation=explanation))
  rows[f'foundation-v1-{i:03d}']=dict(scene=scene,turns=turns,task=task)
 assert len(rows)==60 and len({r['scene'] for r in rows.values()})==60 and len({r['task'] for r in rows.values()})==60
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();rows=load();raw='window.WOLFIE_FOUNDATION_DIALOGUE='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n'
 if a.check:assert OUT.read_text()==raw
 else:OUT.write_text(raw)
 print('PASS 60 authored scenarios, 120 constrained reply prompts, 60 open roleplays; no speech or duration qualification')
