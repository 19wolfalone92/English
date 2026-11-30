#!/usr/bin/env python3
"""Verify CP64 missing-day closure against current compiled inventory and preserve historic audio jobs."""
import argparse,csv,json,hashlib,statistics,re,itertools
from pathlib import Path
from compile_b2_107 import load,DATA,A
from compile_curriculum_batch import PACK_PREFIX
p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();old=a.previous;out=a.output
sha=lambda x:hashlib.sha256(x.encode()).hexdigest()
prev=json.loads((old/'route-106.json').read_text());cur=json.loads((out/'route-107.json').read_text());route=cur['route'];assert [x['day'] for x in route]==list(range(1,301));assert len({x['id'] for x in route})==300;assert all(x['depth']!='scaffold' for x in route)
new={p['day']:(p,c) for f in DATA.glob('b2-107-*.txt') for p,c in load(f)};missing={r['day'] for r in prev['route'] if r['depth']=='scaffold'};assert len(new)==63 and set(new)==missing
packs={x['day']:x for f in A.glob('context_packs_*.js') for x in json.loads(f.read_text()[len(PACK_PREFIX):-3])};assert set(packs)==set(range(1,301));assert all(packs[d]==x[0] for d,x in new.items());assert all(r==route[r['day']-1] for r in prev['route'] if r['day'] not in new)
rows=list(csv.DictReader((old/'main-depth-300.csv').open()));assert len(rows)==300
q=json.loads((old/'neural-queue-106.json').read_text());prevjobs={x['id']:x for x in q['jobs']};prior={x['id']:x for x in q['matching_prior']}
for day,(x,c) in sorted(new.items()):
 r=rows[day-1];assert r['depth']=='scaffold';n=len(' '.join(x['reading']['paragraphs']).split());assert n>=90 and len(x['words'])==6 and len(x['phrases'])==5 and len(x['grammar']['exercises'])==3 and len(x['reading']['questions'])==3 and len(x['dialogue'])==4 and len(c)==3
 assert x['pronunciation'] and x['dictation_script'] and x['competency']['reviewDays']==[1,3,7]
 r.update(id=x['id'],title=x['ru'],source='context-basic-b2-107',depth='thematic',thematic='True',structural_extended='False',content_field_proxy='False',words='6',phrases='5',grammar_checks='3',reading_words=str(n),reading_questions='3',dialogue_turns='4',speaking='5',writing='3',transfer='3',pronunciation='True',dictation='True',review_plan='True',fallback_audio='NOT_RENDERED_THIS_STAGE',workload_estimate_min='',workload_estimate_max='',workload_note='Basic thematic content only; 60-minute load not verified',deficits='extended-volume;neural_audio;independent_CEFR;actual_duration;android')
 voices=dict(zip(dict.fromkeys(t[0] for t in x['dialogue']),[['af_heart','en-us'],['bm_george','en-gb']]));assert x['id'] not in prevjobs and x['id'] not in prior
 q['jobs'].append(dict(day=day,id=x['id'],level='B2',text_sha256=sha('\n'.join(t[1] for t in x['dialogue'])),dialogue=x['dialogue'],voices=voices,speed=1.0,module=f'wolfie-neural-month{(day-1)//30+1:02d}',state='PENDING_NO_AUDIO'))
for r,t in zip(rows,route):assert int(r['day'])==t['day'] and r['depth']==t['depth'] and r['thematic']=='True'
for x in q['jobs']:
 assert x['text_sha256']==sha('\n'.join(t[1] for t in packs[x['day']]['dialogue']))
 if x['id'] in prevjobs:assert x==prevjobs[x['id']]
for x in prior.values():assert x['text_sha256']==sha('\n'.join(t[1] for t in packs[x['day']]['dialogue']))
q['jobs'].sort(key=lambda x:x['day']);q.update(through_day=300,main_pending_all_authored=300,scope='Queue only; 63 new dialogues, no new recordings; historic 51 old-route matches retained.',changed_text_days=0);assert len(q['jobs'])==249 and len(q['matching_prior'])==51 and len(q['foundation_jobs'])==60 and len(q['foundation_supplement_jobs'])==120
(out/'neural-queue-107.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
for name,rr in [('main-depth-300.csv',rows),('migration-300.csv',cur['migration'])]:
 with (out/name).open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=rr[0].keys());w.writeheader();w.writerows(rr)
months=[]
for m in range(10):
 rr=rows[m*30:m*30+30];months.append(dict(month=m+1,thematic=sum(r['thematic']=='True' for r in rr),extended=sum(r['structural_extended']=='True' for r in rr),field_proxy=sum(r['content_field_proxy']=='True' for r in rr),neural_main=0))
def grams(x):
 t=re.findall(r"[a-z]+(?:'[a-z]+)?",' '.join(x['reading']['paragraphs']).lower());return set(zip(t,t[1:],t[2:]))
g={d:grams(x) for d,x in packs.items()};pairs=[(len(g[i]&g[j])/len(g[i]|g[j]),i,j) for i in sorted(new) for j in packs if j!=i];maxsim=max(pairs);assert maxsim[0]<0.15,maxsim
wordcounts=[len(' '.join(x['reading']['paragraphs']).split()) for x,c in new.values()]
stats={**cur['counts'],'main_field_proxy':sum(m['field_proxy'] for m in months),'main_contiguous_thematic':300,'main_contiguous_extended':0,'legacy_contiguous_extended':151,'independently_qualified':0,'foundation_full_extended':0,'months':months,'new_B2_days':sorted(new),'new_reading_word_counts':{'total':sum(wordcounts),'min':min(wordcounts),'median':statistics.median(wordcounts),'max':max(wordcounts)},'max_new_vs_all_reading_trigram_jaccard':maxsim,'foundation_estimate_low_range':[min(float(r['workload_estimate_min']) for r in rows[:60]),max(float(r['workload_estimate_min']) for r in rows[:60])],'foundation_estimate_high_range':[min(float(r['workload_estimate_max']) for r in rows[:60]),max(float(r['workload_estimate_max']) for r in rows[:60])],'audio_total_fallback':240,'audio_new_fallback':0,'audio_new_neural':0,'audio_historical_dialogue_bytes':30,'audio_historical_metadata_only':21,'main_neural':0,'professional_supplements':30,'professional_definitions':90,'scope':'host content field/count proxies; no independent CEFR, Android or learning-time qualification'}
assert (stats['main_thematic'],stats['main_extended'],stats['main_field_proxy'])==(300,142,121)
(out/'curriculum-107.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n');print(json.dumps(stats,ensure_ascii=False))
