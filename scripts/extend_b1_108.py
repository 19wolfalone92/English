#!/usr/bin/env python3
"""Append authored B1 material to the existing fourteen legacy contexts.
Use --base with the CP65 assets to reproduce, --check to verify production data.
No automatic English generation, no claim of independent CEFR or elapsed time.
"""
import argparse, json, copy
from pathlib import Path
from compile_curriculum_batch import ASSETS, DATA, PACK_PREFIX, CHECK_PREFIX, compact, validate
DAYS=set(range(152,159))|set(range(182,189))
def parse(path):
 return json.loads(path.read_text()[len(PACK_PREFIX):-3])
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--check',action='store_true');a=ap.parse_args()
 sections={}
 for b in (DATA/'b1-extension-108.txt').read_text().strip().split('\n===\n'):
  lines=b.splitlines();day=int(lines[0]);s={}
  for line in lines[1:]: k,v=line.split('|',1);s.setdefault(k,[]).append(v)
  assert day not in sections and {k:len(v) for k,v in s.items()}==dict(W=4,D=4,P=1,R=1,Q=1,E=3,N=1),day
  sections[day]=s
 assert set(sections)==DAYS
 checks={}
 for cf in sorted(a.base.glob("context_checks*.js")):
  raw=cf.read_text();checks.update(json.loads(raw[raw.index('{"mission'):raw.rindex('}')+1]))
 seen=set()
 for f in sorted(a.base.glob('context_packs_*.js')):
  rows=parse(f);target=[p for p in rows if p['day'] in DAYS]
  if not target:continue
  for p in target:
   day=p['day'];s=sections[day];assert p.get('profile')!='extended-v1';seen.add(day)
   ds=[v.split('|') for v in s['D']];assert set(t[0] for t in ds)==set(t[0] for t in p['dialogue'])
   p['words'] += [v.split('|') for v in s['W']];p['dialogue']+=ds;p['phrases'] += [d[1:] for d in ds]+[s['P'][0].split('|')];p['reading']['paragraphs']+=s['R'];q,*opts=s['Q'][0].split('|');shift=day%3;p['reading']['questions'].append([q,opts[shift:]+opts[:shift],(-shift)%3])
   for v in s['E']:
    prompt,answer,why=v.split('|');p['grammar']['exercises'].append(['type',prompt,[answer],why]);
   p['pronunciation'],p['dictation_script']=s['N'][0].split('|');p['profile']='extended-v1';p['competency']=dict(prerequisites='Предыдущие темы курса; базовые формы и связная речь.',canDo=p['goal'],successCriteria=p['goal']+' Выполни 6 грамматических упражнений, 4 вопроса по тексту и 3 задания переноса; самостоятельно выполни задание речи и письма.',cefr='B1-not-independently-calibrated',reviewDays=[1,3,7]);validate(p,checks[p['id']]);assert len({x[0].casefold() for x in p['words']})==10 and len({x[0].casefold() for x in p['phrases']})==10,day
  raw=PACK_PREFIX+compact(rows)+');\n';out=ASSETS/f.name
  if a.check:assert out.read_text()==raw,out
  else:out.write_text(raw)
 assert seen==DAYS
 print('PASS 14 B1 extended structural records; retained checks and prior material; independent review not performed')
if __name__=='__main__':main()
