#!/usr/bin/env python3
"""Append individually authored material to remaining CP66 B2 contexts in legacy shards."""
import argparse,json
from pathlib import Path
from compile_curriculum_batch import ASSETS,DATA,PACK_PREFIX,compact,validate
DAYS=set(range(212,219))|set(range(242,249))|set(range(272,279))
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args();sections={}
 for b in (DATA/'b2-extension-109-legacy.txt').read_text().strip().split('\n===\n'):
  lines=b.splitlines();day=int(lines[0]);s={}
  for line in lines[1:]:k,v=line.split('|',1);s.setdefault(k,[]).append(v)
  assert day not in sections and {k:len(v) for k,v in s.items()}==dict(W=4,D=4,P=1,R=1,Q=1,E=3),day;sections[day]=s
 assert set(sections)==DAYS
 practice={int(d):(pr,di) for d,pr,di in (line.split("\t") for line in (DATA/"b2-practice-109.tsv").read_text().splitlines())};assert set(practice)==DAYS
 supplement={int(d):(pr,di) for d,pr,di in (line.split("\t") for line in (DATA/"context-practice-109.tsv").read_text().splitlines())};assert len(supplement)==21 and not set(supplement)&DAYS
 checks={}
 for cf in sorted(a.base.glob('context_checks*.js')):
  raw=cf.read_text();checks.update(json.loads(raw[raw.index('{"mission'):raw.rindex('}')+1]))
 seen=set();supp_seen=set()
 for f in sorted(a.base.glob('context_packs_*.js')):
  rows=json.loads(f.read_text()[len(PACK_PREFIX):-3]);target=[p for p in rows if p['day'] in DAYS]
  if not target and not any(p['day'] in supplement for p in rows):continue
  for p in target:
   day=p['day'];s=sections[day];assert p.get('profile')!='extended-v1';seen.add(day);ds=[v.split('|') for v in s['D']];assert set(t[0] for t in ds)==set(t[0] for t in p["dialogue"]),(day,ds,p["dialogue"])
   p['words'] += [v.split('|') for v in s['W']];p['dialogue']+=ds;p['phrases'] += [d[1:] for d in ds]+[s['P'][0].split('|')];p['reading']['paragraphs']+=s['R'];q,*opts=s['Q'][0].split('|');shift=day%3;p['reading']['questions'].append([q,opts[shift:]+opts[:shift],(-shift)%3])
   for v in s['E']:
    prompt,answer,why=v.split('|');p['grammar']['exercises'].append(['type',prompt,answer.split('~'),why]);
   if not p.get('pronunciation') or not p.get('dictation_script'):
    pron,dic=practice[day];p.setdefault('pronunciation',pron);p.setdefault('dictation_script',dic)
   assert p.get('pronunciation') and p.get('dictation_script'),day
   p['profile']='extended-v1';p['competency']=dict(prerequisites='Предыдущие темы курса; самостоятельное построение связных высказываний.',canDo=p['goal'],successCriteria=p['goal']+' Выполни 6 грамматических упражнений, 4 вопроса по тексту и 3 задания переноса; самостоятельно выполни задание речи и письма.',cefr='B2-not-independently-calibrated',reviewDays=[1,3,7]);p['quality']='authored-not-independently-reviewed';validate(p,checks[p['id']]);assert len({x[0].casefold() for x in p['words']})==10 and len({x[0].casefold() for x in p['phrases']})==10,day
  for p in rows:
   if p['day'] not in supplement:continue
   day=p['day'];assert p['profile']=='extended-v1' and not p.get('pronunciation') and not p.get('dictation_script'),day;pr,di=supplement[day];p['pronunciation']=pr;p['dictation_script']=di
   if not p.get('competency'):p['competency']=dict(prerequisites='Предыдущие темы курса.',canDo=p['goal'],successCriteria=p['goal']+' Самостоятельно ответь, выполни задания понимания, грамматики и переноса.',cefr=p['level']+'-not-independently-calibrated',reviewDays=[1,3,7])
   validate(p,checks[p['id']]);supp_seen.add(day)
  raw=PACK_PREFIX+compact(rows)+');\n';out=ASSETS/f.name
  if a.check:assert out.read_text()==raw,out
  else:out.write_text(raw)
 assert seen==DAYS and supp_seen==set(supplement)
 print('PASS 21 legacy B2 extension records + 21 practice/depth supplements; old materials retained; independent review not performed')
if __name__=='__main__':main()
