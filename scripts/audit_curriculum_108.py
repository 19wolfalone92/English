#!/usr/bin/env python3
"""Audit the actual compiled candidate against CP65 matrices. Field proxy is not independent pedagogy."""
import argparse,csv,json,hashlib,statistics,re
from pathlib import Path
from compile_curriculum_batch import PACK_PREFIX,ASSETS
p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();old=a.previous;out=a.output
sha=lambda x:hashlib.sha256(x.encode()).hexdigest()
prev=json.loads((old/'route-107.json').read_text());cur=json.loads((out/'route-108.json').read_text());route=cur['route'];assert [x['day'] for x in route]==list(range(1,301));assert len({x['id'] for x in route})==300
new={r['day'] for r,t in zip(route,prev['route']) if r['depth']=='extended' and t['depth']!='extended'};assert new==set(range(152,159))|set(range(182,189))|{211}|set(range(221,230));assert all(r==t for r,t in zip(route,prev['route']) if r['day'] not in new)
packs={x['day']:x for f in ASSETS.glob('context_packs_*.js') for x in json.loads(f.read_text()[len(PACK_PREFIX):-3])};assert set(packs)==set(range(1,301))
found=json.loads((ASSETS/'foundations_data.js').read_text().split('=',1)[1].strip().rstrip(';'));assert len(found)==60
rows=list(csv.DictReader((old/'main-depth-300.csv').open()));assert len(rows)==300
for r in rows:r.update(new_reading_continuation_words='',new_reading_checks='',foundation_objective_total='')
for day in sorted(new):
 x=packs[day];r=rows[day-1];n=len(' '.join(x['reading']['paragraphs']).split());assert x['profile']=='extended-v1';assert len(x['words'])==10 and len(x['phrases'])==10 and len(x['grammar']['exercises'])==6 and len(x['reading']['questions'])==4 and len(x['dialogue'])==8
 assert x['pronunciation'] and x['dictation_script'] and x['competency']['reviewDays']==[1,3,7]
 r.update(source='context-extended-108',depth='extended',structural_extended='True',content_field_proxy='True',words='10',phrases='10',grammar_checks='6',reading_words=str(n),reading_questions='4',dialogue_turns='8',pronunciation='True',dictation='True',review_plan='True',fallback_audio='NOT_RENDERED_THIS_STAGE',workload_estimate_min='',workload_estimate_max='',workload_note='Extended structural standard; no measured workload or validated 60-minute duration',deficits='neural_audio;independent_CEFR;actual_duration;android')
for x in found:
 r=rows[x['day']-1];assert r['id']==x['id'];n=len(x['readingContinuation'].split());assert n>0 and x['readingCheck2'] and x['readingCheck3'];r.update(reading_words=str(len(x['reading'].split())+n),reading_questions='3',new_reading_continuation_words=str(n),new_reading_checks='2',foundation_objective_total='25',workload_note='CP65 estimate retained as historical baseline only; additional reading time not measured; no 60-minute claim',deficits='not_extended;neural_audio;independent_CEFR;actual_duration;android')
q=json.loads((old/'neural-queue-107.json').read_text());changes=[]
for x in q['jobs']:
 d=x['day'];h=sha('\n'.join(t[1] for t in packs[d]['dialogue']))
 if d in new:
  assert h!=x['text_sha256'];changes.append(dict(day=d,id=x['id'],previous_text_sha256=x['text_sha256'],new_text_sha256=h));x.update(text_sha256=h,dialogue=packs[d]['dialogue'],state='PENDING_NO_AUDIO')
 else:assert h==x['text_sha256']
assert {x['day'] for x in changes}==new
for x in q['matching_prior']:assert x['text_sha256']==sha('\n'.join(t[1] for t in packs[x['day']]['dialogue']))
q.update(changed_text_days=24,changed_text_history=changes,scope='24 changed pending dialogue texts; no audio generated; 51 historical records retained; main neural audio 0/300');assert len(q['jobs'])==249 and len(q['matching_prior'])==51
(out/'neural-queue-108.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
for r,t in zip(rows,route):assert int(r['day'])==t['day'] and r['depth']==t['depth'] and r['thematic']=='True'
for name,rr in [('main-depth-300.csv',rows),('foundation-60.csv',rows[:60]),('b1-90.csv',rows[120:210]),('b2-90.csv',rows[210:]),('migration-300.csv',cur['migration'])]:
 with (out/name).open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=rr[0].keys());w.writeheader();w.writerows(rr)
months=[]
for m in range(10):
 rr=rows[m*30:m*30+30];months.append(dict(month=m+1,thematic=sum(r['thematic']=='True' for r in rr),extended=sum(r['structural_extended']=='True' for r in rr),field_proxy=sum(r['content_field_proxy']=='True' for r in rr),neural_main=0))
def grams(x):
 t=re.findall(r"[a-z]+(?:'[a-z]+)?",' '.join(x['reading']['paragraphs']).lower());return set(zip(t,t[1:],t[2:]))
g={d:grams(x) for d,x in packs.items()};maxsim=max((len(g[i]&g[j])/len(g[i]|g[j]),i,j) for i in new for j in packs if j!=i);assert maxsim[0]<0.15,maxsim
wc=[len(' '.join(packs[d]['reading']['paragraphs']).split()) for d in new];stats={**cur['counts'],'main_field_proxy':sum(m['field_proxy'] for m in months),'main_contiguous_thematic':300,'main_contiguous_extended':0,'main_extended_segment':[61,211],'legacy_contiguous_extended':211,'independently_qualified':0,'foundation_full_extended':0,'months':months,'extended_days_added':sorted(new),'b1_extended':sum(r['depth']=='extended' for r in route[120:210]),'b2_extended':sum(r['depth']=='extended' for r in route[210:]),'remaining_extended':300-cur['counts']['main_extended'],'remaining_field_proxy':300-sum(m['field_proxy'] for m in months),'new_reading_word_counts':{'total':sum(wc),'min':min(wc),'median':statistics.median(wc),'max':max(wc)},'foundation_new_reading_words':sum(int(r['new_reading_continuation_words']) for r in rows[:60]),'foundation_new_reading_checks':120,'max_new_vs_all_reading_trigram_jaccard':maxsim,'audio_new_neural':0,'main_neural':0,'scope':'host content field/count proxies; no independent CEFR, Android or learning-time qualification'}
assert (stats['main_thematic'],stats['main_extended'],stats['main_field_proxy'],stats['b1_extended'],stats['b2_extended'])==(300,166,145,90,16)
(out/'curriculum-108.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n');print(json.dumps(stats,ensure_ascii=False))
