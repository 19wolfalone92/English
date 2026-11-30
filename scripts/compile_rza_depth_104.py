#!/usr/bin/env python3
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];paths=[ROOT/'data/professional/depth-01-13.tsv',ROOT/'data/professional/depth-14-30.tsv'];out=ROOT/'app/src/main/assets/professional_depth.js'
rows={}
for line in [line for p in paths for line in p.read_text().splitlines()]:
 n,terms,case,q,dictation,task=line.split('\t');n=int(n);key=f'RZA-{n:02d}';assert key not in rows
 terms=[t.split('|') for t in terms.split('~')];assert len(terms)==3 and all(len(t)==3 and all(t) for t in terms)
 prompt,a,b,c,index=q.split('|');idx=int(index);assert 0<=idx<=2 and len({a,b,c})==3
 rows[key]={'definitions':terms,'case':case,'check':{'prompt':prompt,'options':[a,b,c],'correct':idx},'dictation':dictation,'transfer':task,'qualification':'authored-supplement-not-independent'}
assert set(rows)=={f'RZA-{n:02d}' for n in range(1,31)}
raw='window.WOLFIE_RZA_DEPTH='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n';a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');args=a.parse_args()
if args.check:assert out.read_text()==raw
else:out.write_text(raw)
print('PASS: 30 unique supplementary professional cases, 90 definitions, 30 reading checks, 30 dictations and 30 transfer tasks')
