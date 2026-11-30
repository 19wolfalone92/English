#!/usr/bin/env python3
"""CP66-to-0.10.9 evidence; structural proxy only, no timing or independent CEFR claims."""
import argparse,csv,json,hashlib,statistics,re
from pathlib import Path
from compile_curriculum_batch import PACK_PREFIX,ASSETS
from audit_lesson_matrix_103 import load
p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();old=a.previous;out=a.output
sha=lambda x:hashlib.sha256(x.encode()).hexdigest()
cur=json.loads((out/'route-109.json').read_text());route=cur['route'];assert [x['day'] for x in route]==list(range(1,301));assert len({x['id'] for x in route})==300
packs={x['day']:x for f in ASSETS.glob('context_packs_*.js') for x in load(f)};assert set(packs)==set(range(1,301));checks={}
for f in ASSETS.glob('context_checks*.js'):
 raw=f.read_text();checks.update(json.loads(raw[raw.index('{"mission'):raw.rindex('}')+1]))
rows=list(csv.DictReader((old/'main-depth-300.csv').open()));assert len(rows)==300
new={int(r['day']) for r in rows if r['day'] and r['structural_extended']=='False' and int(r['day'])>60};supp={int(r['day']) for r in rows if r['structural_extended']=='True' and r['content_field_proxy']=='False'};assert len(new)==74 and len(supp)==21
for r,t in zip(rows,route):
 day=int(r['day']);assert t['day']==day and t['id']==r['id'];r.update(new_roleplay_closed='0',new_roleplay_open='0')
 if day<=60:
  r.update(foundation_objective_total='27',speaking=str(int(r['speaking'])+1),new_roleplay_closed='2',new_roleplay_open='1',workload_note='CP65 workload estimates historical only; new reading and roleplay time not measured; no 60-minute claim');assert t['depth']=='foundation-enriched-short';continue
 x=packs[day];g=x['grammar'];rd=x['reading'];n=len(' '.join(rd['paragraphs']).split());f=checks[x['id']];ex=g['exercises'];co=x.get('competency',{});struct=x['profile']=='extended-v1' and len(x['words'])==10 and len(x['phrases'])==10 and len(ex)==6 and len(f)==3 and len(x['dialogue'])==8 and n>=120 and len(rd['questions'])==4 and len(x['speaking'])==5 and len(x['writing'])==3
 proxy=struct and all(g.get(k) for k in ('title','rule','example','pattern','pitfall')) and all(isinstance(z[-1],str) and z[-1].strip() for z in ex+f) and bool(x.get('pronunciation')) and bool(x.get('dictation_script')) and bool(co.get('successCriteria')) and co.get('reviewDays')==[1,3,7]
 assert struct and proxy and t['depth']=='extended',day
 r.update(depth='extended',structural_extended='True',content_field_proxy='True',words='10',phrases='10',grammar_checks='6',reading_words=str(n),reading_questions='4',dialogue_turns='8',pronunciation='True',dictation='True',review_plan='True',deficits='neural_audio;independent_CEFR;actual_duration;android')
 if day in new:r.update(source='context-extended-109',fallback_audio='NOT_RENDERED_THIS_STAGE',workload_estimate_min='',workload_estimate_max='',workload_note='Extended structural standard; no measured workload or validated 60-minute duration')
 if day in supp:r.update(source='context-practice-supplement-109')
q=json.loads((old/'neural-queue-108.json').read_text());changes=[]
for j in q['jobs']:
 d=j['day'];h=sha('\n'.join(t[1] for t in packs[d]['dialogue']))
 if d in new:
  assert h!=j['text_sha256'];changes.append(dict(day=d,id=j['id'],previous_text_sha256=j['text_sha256'],new_text_sha256=h));j.update(text_sha256=h,dialogue=packs[d]['dialogue'],state='PENDING_NO_AUDIO')
 else:assert h==j['text_sha256'],d
assert {x['day'] for x in changes}==new
for j in q['matching_prior']:assert j['text_sha256']==sha('\n'.join(t[1] for t in packs[j['day']]['dialogue']))
q['prior_changed_text_history']=q['changed_text_history'];q.update(changed_text_days=74,changed_text_history=changes,scope='74 changed pending dialogue texts; no audio generated; 51 historical records retained; main neural audio 0/300');assert len(q['jobs'])==249 and len(q['matching_prior'])==51
(out/'neural-queue-109.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
for name,rr in [('main-depth-300.csv',rows),('foundation-60.csv',rows[:60]),('a2-60.csv',rows[60:120]),('b1-90.csv',rows[120:210]),('b2-90.csv',rows[210:]),('migration-300.csv',cur['migration'])]:
 with (out/name).open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=rr[0].keys());w.writeheader();w.writerows(rr)
months=[dict(month=m+1,thematic=30,extended=sum(r['structural_extended']=='True' for r in rows[m*30:m*30+30]),field_proxy=sum(r['content_field_proxy']=='True' for r in rows[m*30:m*30+30]),neural_main=0) for m in range(10)]
def grams(x):
 t=re.findall(r"[a-z]+(?:'[a-z]+)?",' '.join(x['reading']['paragraphs']).lower());return set(zip(t,t[1:],t[2:]))
g={d:grams(x) for d,x in packs.items()};maxsim=max((len(g[i]&g[j])/len(g[i]|g[j]),i,j) for i in new for j in packs if j!=i);assert maxsim[0]<0.15,maxsim
wc=[len(' '.join(packs[d]['reading']['paragraphs']).split()) for d in new];stats={**cur['counts'],'main_field_proxy':sum(m['field_proxy'] for m in months),'main_contiguous_thematic':300,'main_contiguous_extended':0,'main_extended_segment':[61,300],'legacy_contiguous_extended':300,'independently_qualified':0,'foundation_full_extended':0,'months':months,'extended_days_added':sorted(new),'field_only_days_added':sorted(supp),'b1_extended':90,'b2_extended':90,'remaining_extended':60,'remaining_field_proxy':60,'new_reading_word_counts':{'total':sum(wc),'min':min(wc),'median':statistics.median(wc),'max':max(wc)},'new_roleplay_closed':120,'new_roleplay_open':60,'max_new_vs_all_reading_trigram_jaccard':maxsim,'audio_new_neural':0,'main_neural':0,'scope':'host content field/count proxies; no independent CEFR, Android or learning-time qualification'}
assert stats['main_field_proxy']==240 and stats['main_extended']==240
(out/'curriculum-109.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n');print(json.dumps(stats,ensure_ascii=False))
