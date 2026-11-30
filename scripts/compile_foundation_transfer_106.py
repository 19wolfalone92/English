#!/usr/bin/env python3
"""Authored final transfer checks; exact reference alternatives, no semantic or CEFR claim."""
import argparse,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; SRC=ROOT/'data/foundations/transfer-106.tsv'; OUT=ROOT/'app/src/main/assets/foundation_transfer.js'
def load():
 rows={}
 for n,line in enumerate(SRC.read_text().splitlines()):
  day,prompt,answers,why=line.split('|');day=int(day);assert day==n//3+1 and day<=60
  opts=answers.split(';');assert prompt and why and all(opts) and len({re.sub(r'\s+',' ',x.strip().casefold()).rstrip('.!?') for x in opts})==len(opts)
  key=f'foundation-v1-{day:03d}';rows.setdefault(key,[]).append({'prompt':prompt,'answers':opts,'explanation':why})
 assert len(rows)==60 and all(len(v)==3 for v in rows.values());assert len({r['prompt'] for v in rows.values() for r in v})==180
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args();rows=load();raw='window.WOLFIE_FOUNDATION_TRANSFER='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n'
 if args.check:assert OUT.read_text()==raw
 else:OUT.write_text(raw)
 print('PASS 180 separately authored transfer tasks; 60 foundation days; reference scoring only')
