#!/usr/bin/env python3
"""Extend independently authored thematic lessons with additional distinct material.
Uses the existing strict extended-v1 validator unchanged. No automatic prose.
"""
import argparse,json
from compile_thematic_106 import load as thematic, DATA
from compile_curriculum_batch import validate

def load():
 base={p['day']:(p,c) for p,c in thematic()}; rows=[]
 for b in (DATA/'extension-106.txt').read_text().strip().split('\n===\n'):
  lines=b.splitlines();day=int(lines[0]);p,c=base[day];s={}
  for line in lines[1:]:k,v=line.split('|',1);s.setdefault(k,[]).append(v)
  assert set(s)==set('W D P R Q E'.split()) and len(s['W'])==len(s['D'])==4 and len(s['P'])==len(s['R'])==len(s['Q'])==1 and len(s['E'])==3,day
  ds=[v.split('|') for v in s['D']];p['words'] += [v.split('|') for v in s['W']];p['dialogue']+=ds;p['phrases'] += [d[1:] for d in ds]+[s['P'][0].split('|')];p['reading']['paragraphs']+=s['R'];q,*opts=s['Q'][0].split('|');shift=day%3;p['reading']['questions'].append([q,opts[shift:]+opts[:shift],(-shift)%3]);
  for v in s['E']:
   prompt,answer,why=v.split('|');p['grammar']['exercises'].append(['order',prompt,answer.split()[::-1],answer,why] if prompt.startswith('Собери:') else ['type',prompt,[answer],why]);
  p['profile']='extended-v1';p['competency']['successCriteria']=p['goal']+' Проверить 6 грамматических упражнений, 4 вопроса по тексту и 3 задания переноса; самостоятельно выполнить одно из заданий речи и письма.';validate(p,c);rows.append(dict(pack=p,checks=c))
 assert len(rows)==len(base) and len({r['pack']['day'] for r in rows})==len(rows)
 return rows
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');args=a.parse_args();rows=load();raw=json.dumps(rows,ensure_ascii=False,indent=2)+'\n';path=DATA/'month06-07-closure-106.json';
 if args.check:assert path.read_text()==raw
 else:path.write_text(raw)
 print('PASS',len(rows),'extended authoring source; unchanged strict validator, no independent review')
