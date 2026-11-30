#!/usr/bin/env python3
"""Incremental route/depth and workload audit; historical audio evidence is kept separate.
Inputs: previous verified CP63 matrix/queue, current JS export. No new audio generation.
"""
import argparse,csv,json,hashlib,statistics,re,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; A=ROOT/'app/src/main/assets'
P='window.WOLFIE_CONTEXT_PACKS=(window.WOLFIE_CONTEXT_PACKS||[]).concat('
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output;old=a.previous
 rows=list(csv.DictReader((old/'main-depth-300.csv').open()));assert len(rows)==300
 q=json.loads((old/'neural-queue-105.json').read_text());previous_job_ids={x['id'] for x in q['jobs']};previous_jobs={x['id']:x for x in q['jobs']};prior={x['id']:x for x in q['matching_prior']}
 packs={x['day']:x for f in A.glob('context_packs_*.js') for x in json.loads(f.read_text()[len(P):-3])};ext=json.loads((ROOT/'data/curriculum/month06-07-closure-106.json').read_text());new={r['pack']['day']:r for r in ext};assert len(new)==36 and set(new)==set(range(166,182))|set(range(191,211))
 old_route=json.loads((old/'route-105.json').read_text())['route'];current=json.loads((out/'route-106.json').read_text());route=current['route'];assert len(route)==300
 for day,r in enumerate(rows,1):
  assert int(r['day'])==day
  r['new_foundation_transfer_checks']='3' if day<=60 else '0';r['new_foundation_transfer_min_low']='1.5' if day<=60 else '';r['new_foundation_transfer_min_high']='3.0' if day<=60 else ''
  if day<=60:
   old_low=float(r['workload_estimate_min']);old_high=old_low+float(r['estimated_additional_minutes_high'])-float(r['estimated_additional_minutes_low'])
   r['workload_estimate_min']=f'{old_low+1.5:.2f}';r['workload_estimate_max']=f'{old_high+3:.2f}';r['workload_note']='Prior planning model + 3 short independent checks × 0.5–1 min. No time measured; targeted repeat depends on actual errors and excluded from estimate.'
  else:r['workload_estimate_max']=''
  if day in new:
   assert old_route[day-1]['depth']=='scaffold';x=packs[day];g=x['grammar'];reading=x['reading'];n=len(' '.join(reading['paragraphs']).split());c=new[day]['checks'];assert len(g['exercises'])==6 and len(c)==3 and len(x['dialogue'])==8 and len(x['words'])==10 and len(x['phrases'])==10 and n>=120 and len(reading['questions'])==4 and len(x['speaking'])==5 and len(x['writing'])==3
   proxy=all(g.get(k) for k in ('title','rule','pattern','example','pitfall')) and all(e[-1] for e in g['exercises']+c) and x.get('pronunciation') and x.get('dictation_script') and x['competency']['reviewDays']==[1,3,7] and x['competency']['successCriteria'];assert proxy
   r.update(id=x['id'],title=x['ru'],depth='extended',thematic='True',structural_extended='True',content_field_proxy='True',words='10',phrases='10',grammar_checks='6',reading_words=str(n),reading_questions='4',dialogue_turns='8',speaking='5',writing='3',transfer='3',pronunciation='True',dictation='True',review_plan='True',fallback_audio='NOT_RENDERED_THIS_STAGE',workload_estimate_min='',workload_note='Extended structural standard; no measured workload or validated 60-minute duration',deficits='neural_audio;independent_CEFR;actual_duration;android')
   voices=dict(zip(dict.fromkeys(t[0] for t in x['dialogue']),[['af_heart','en-us'],['bm_george','en-gb']]));assert len(voices)==2
   assert x['id'] not in prior and x['id'] not in previous_job_ids
   q['jobs'].append(dict(day=day,id=x['id'],level=x['level'],text_sha256=sha('\n'.join(t[1] for t in x['dialogue'])),dialogue=x['dialogue'],voices=voices,speed=1.0,module=f'wolfie-neural-month{(day-1)//30+1:02d}',state='PENDING_NO_AUDIO'))
  assert route[day-1]['depth']==r['depth'],(day,route[day-1],r)
  assert (r['thematic']=='True')==(route[day-1]['depth']!='scaffold')
 for x in q['jobs']:
  assert x['text_sha256']==sha('\n'.join(t[1] for t in packs[x['day']]['dialogue']))
  if x['id'] in previous_jobs:assert x==previous_jobs[x['id']]
 for id,x in prior.items():assert x['text_sha256']==sha('\n'.join(t[1] for t in packs[x['day']]['dialogue']))
 q['jobs'].sort(key=lambda x:x['day']);q['through_day']=210;q['main_pending_all_authored']=237;q['scope']='Queue only; 36 new dialogues, no new recordings; historic 51 old-route matches retained.';q['changed_text_days']=0
 assert len(q['jobs'])==186 and len(q['matching_prior'])==51 and len(q['foundation_jobs'])==60 and len(q['foundation_supplement_jobs'])==120
 (out/'neural-queue-106.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
 with (out/'main-depth-300.csv').open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 with (out/'migration-300.csv').open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=current['migration'][0].keys());w.writeheader();w.writerows(current['migration'])
 months=[]
 for m in range(10):
  rr=rows[m*30:m*30+30];months.append(dict(month=m+1,thematic=sum(r['thematic']=='True' for r in rr),extended=sum(r['structural_extended']=='True' for r in rr),field_proxy=sum(r['content_field_proxy']=='True' for r in rr),neural_main=0))
 def grams(x):t=re.findall(r"[a-z]+(?:'[a-z]+)?",' '.join(x['reading']['paragraphs']).lower());return set(zip(t,t[1:],t[2:]))
 pairs=[(len(grams(packs[i])&grams(packs[j]))/len(grams(packs[i])|grams(packs[j])),i,j) for i,j in itertools.combinations(sorted(new),2)]
 wordcounts=[len(' '.join(packs[i]['reading']['paragraphs']).split()) for i in new]
 stats={**current['counts'],'main_field_proxy':sum(m['field_proxy'] for m in months),'main_contiguous_thematic':next(r['day'] for r in route if r['depth']=='scaffold')-1,'main_contiguous_extended':0,'legacy_contiguous_extended':151,'independently_qualified':0,'foundation_full_extended':0,'months':months,'new_B1_days':sorted(new),'new_reading_word_counts':{'total':sum(wordcounts),'min':min(wordcounts),'median':statistics.median(wordcounts),'max':max(wordcounts)},'max_new_reading_trigram_jaccard':max(pairs),'foundation_estimate_low_range':[min(float(r['workload_estimate_min']) for r in rows[:60]),max(float(r['workload_estimate_min']) for r in rows[:60])],'foundation_estimate_high_range':[min(float(r['workload_estimate_max']) for r in rows[:60]),max(float(r['workload_estimate_max']) for r in rows[:60])],'audio_total_fallback':240,'audio_new_fallback':0,'audio_new_neural':0,'audio_historical_dialogue_bytes':30,'audio_historical_metadata_only':21,'main_neural':0,'professional_supplements':30,'professional_definitions':90,'scope':'host content field/count proxies; no independent CEFR, Android or learning-time qualification'}
 assert (stats['main_thematic'],stats['main_extended'],stats['main_field_proxy'],stats['main_contiguous_thematic'])==(237,142,121,210)
 (out/'curriculum-106.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n');print(json.dumps(stats,ensure_ascii=False))
if __name__=='__main__':main()
