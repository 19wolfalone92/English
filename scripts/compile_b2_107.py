#!/usr/bin/env python3
"""Compile individually authored B2 thematic lessons. Existing basic threshold unchanged.
No generation of English prose, independent CEFR claims, or 60-minute claims.
"""
import argparse,json,re
from pathlib import Path
from compile_curriculum_batch import compact,question,exercise,validate,PACK_PREFIX,CHECK_PREFIX
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data/curriculum'; A=ROOT/'app/src/main/assets'
def load(path):
 out=[]; seen=set()
 for block in path.read_text().strip().split('\n===\n'):
  lines=block.strip().splitlines(); day,title,ru,goal=lines[0].split('|');day=int(day);assert 211<=day<=300 and day not in seen;seen.add(day)
  s={}
  for line in lines[1:]:
   k,v=line.split('|',1);s.setdefault(k,[]).append(v)
  assert set(s)==set('W D P R Q L G E T S Y N'.split()),(day,s.keys())
  def one(k):assert len(s[k])==1,(day,k);return s[k][0]
  words=[v.split('~') for v in one('W').split(';')];dialogue=[v.split('~') for v in s['D']];extra=one('P').split('~');phrases=[x[1:] for x in dialogue]+[extra];paragraphs=s['R'];grammar=one('G').split('~');pron,dictation=one('N').split('~')
  assert len(words)==6 and len(dialogue)==4 and len(phrases)==5 and len(paragraphs)>=2 and len(' '.join(paragraphs).split())>=90,(day,'size',len(' '.join(paragraphs).split()))
  assert all(len(x)==2 and all(x) for x in words+phrases);assert all(len(x)==3 and all(x) for x in dialogue);assert len(set(x[0] for x in dialogue))==2;assert len(grammar)==5
  def q(v,i):
   p,*options=v.split('~');assert len(options)==3;shift=(day+i)%3;row=[p,options[shift:]+options[:shift],(-shift)%3];question(row,str(day));return row
  def e(v,i):
   p,right,wrong1,wrong2,why=v.split('~');row=['choice',*q('~'.join((p,right,wrong1,wrong2)),i),why];exercise(row,str(day));return row
  reading=[q(v,i) for i,v in enumerate(s['Q'])];listening=q(one('L'),3);ex=[e(v,i) for i,v in enumerate(s['E'])];checks=[e(v,i+3) for i,v in enumerate(s['T'])];assert len(reading)==len(ex)==len(checks)==3
  speaking=one('S').split('~');writing=one('Y').split('~');assert len(speaking)==5 and len(writing)==3 and all(speaking+writing)
  assert len(set(x[0].casefold() for x in words))==6 and len(set(x[0].casefold() for x in phrases))==5
  assert not {x[1].casefold().strip() for x in ex}&{x[1].casefold().strip() for x in checks}
  pack=dict(id=f'mission-v2-{day:03}',day=day,level='B2',title=title,ru=ru,goal=goal,version=1,quality='authored-not-independently-reviewed',grammar=dict(zip(['title','rule','pattern','example','pitfall'],grammar),exercises=ex),words=words,phrases=phrases,reading=dict(title=title,paragraphs=paragraphs,questions=reading),dialogue=dialogue,listening=listening,speaking=speaking,writing=writing,model=extra[0],pronunciation=pron,dictation_script=dictation,competency=dict(prerequisites='Предыдущие темы курса; самостоятельное построение связных высказываний.',canDo=goal,successCriteria='Ответить на 3 вопроса по тексту, выполнить 3 задания переноса, обосновать собственную позицию устно и письменно.',cefr='B2-not-independently-calibrated',reviewDays=[1,3,7]))
  out.append((pack,checks))
 return sorted(out,key=lambda x:x[0]['day'])
def extend_108(rows):
 sources=[DATA/'b2-extension-108.txt',DATA/'b2-extension-109.txt',DATA/'b2-extension-109-technical.txt',DATA/'b2-extension-109-final.txt']; additions={}
 for block in '\n===\n'.join(source.read_text().strip() for source in sources).split('\n===\n'):
  lines=block.splitlines();day=int(lines[0]);s={}
  for line in lines[1:]: k,v=line.split('|',1);s.setdefault(k,[]).append(v)
  assert day not in additions and {k:len(v) for k,v in s.items()}==dict(W=4,D=4,P=1,R=1,Q=1,E=3),day
  additions[day]=s
 assert set(additions)=={211,*range(221,242),*range(251,272),*range(281,301)}
 for p,c in rows:
  day=p['day'];s=additions.get(day)
  if not s:continue
  d=[v.split('|') for v in s['D']];assert set(t[0] for t in d)==set(t[0] for t in p['dialogue'])
  p['words'] += [v.split('|') for v in s['W']];p['dialogue']+=d;p['phrases'] += [x[1:] for x in d]+[s['P'][0].split('|')];p['reading']['paragraphs']+=s['R'];q,*opts=s['Q'][0].split('|');shift=day%3;p['reading']['questions'].append([q,opts[shift:]+opts[:shift],(-shift)%3])
  for v in s['E']:
   prompt,answer,why=v.split('|');p['grammar']['exercises'].append(['type',prompt,answer.split('~'),why]);
  p['profile']='extended-v1';p['competency']['successCriteria']=p['goal']+' Ответить на 4 вопроса по тексту, выполнить 6 грамматических упражнений и 3 задания переноса; обосновать позицию устно и письменно.';validate(p,c);assert len({x[0].casefold() for x in p['words']})==10 and len({x[0].casefold() for x in p['phrases']})==10,day
 return rows
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args(); seen=set()
 for path in sorted(DATA.glob('b2-107-*.txt')):
  shard=path.stem.rsplit('-',1)[-1];assert re.fullmatch('[a-z]+',shard);rows=extend_108(load(path));days={p['day'] for p,c in rows};assert not days&seen;seen|=days
  outputs={A/f'context_packs_{shard}.js':PACK_PREFIX+compact([p for p,c in rows])+');\n',A/f'context_checks_{shard}.js':CHECK_PREFIX+compact({p['id']:c for p,c in rows})+');\n'}
  for dest,value in outputs.items():
   if args.check:assert dest.read_text()==value,dest
   else:dest.write_text(value)
  print('PASS',shard,len(rows),'thematic contexts including extended records; no independent B2 claim')
 expected={d for m in (211,241,271) for d in [m,*range(m+10,m+30)]}
 assert seen==expected,("missing",sorted(expected-seen),"unexpected",sorted(seen-expected))
 print('TOTAL',len(seen),sorted(seen))
if __name__=='__main__':main()
