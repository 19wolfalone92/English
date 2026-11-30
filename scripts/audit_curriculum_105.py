#!/usr/bin/env python3
"""Audit actual candidate source and fallback evidence. No CEFR or elapsed-time claim."""
import argparse,csv,json,hashlib,statistics,collections,re,difflib,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];A=ROOT/'app/src/main/assets'
from compile_foundations_104 import load as foundations
from compile_foundation_practice_105 import load as supplements
from build_context_audio import load as contexts

def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def truth(s):return s=='True'
def main():
 p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();out=a.evidence;prior=a.prior
 r=json.loads((out/'route-105.json').read_text());count=r['counts'];base={int(x['day']):x for x in csv.DictReader((prior/'evidence/main-depth-300.csv').open())};ps={p['day']:p for p in contexts()};f={p['day']:p for p in foundations()};extra=supplements();aud=json.loads((A/'foundation_practice_audio/manifest.json').read_text());dur={(x['id'],x['kind']):x['seconds'] for x in aud};rows=[]
 for rr in r['route']:
  day=rr['day'];row=base[day];row.update(level=rr['level'],id=rr['id'],title=rr['title'],depth=rr['depth']);row.update(extra_listening_words=0,extra_listening_questions=0,extra_dictation_seconds=0,extra_listening_seconds=0,extra_objective_checks=0,estimated_additional_minutes_low='',estimated_additional_minutes_high='')
  if day<=60:
   x=extra[rr['id']];ls=dur[rr['id'],'listening'];ds=dur[rr['id'],'extra-dictation'];row.update(grammar_checks=4,speaking=2,writing=2,extra_listening_words=len(x['passage'].split()),extra_listening_questions=1,extra_dictation_seconds=ds,extra_listening_seconds=ls,extra_objective_checks=5,fallback_audio='240_FILE_SET: OLD_ARCHIVE_AND_NEW_BYTES_VERIFIED');# Incremental estimate: 2 passes of each extra recording + answering/checking; 3 new grammar/correction/order checks, 2 guided open tasks.
   low=2*(ls+ds)/60+1.5+3*.5+3+4;high=2*(ls+ds)/60+3+3*1.25+5+7
   row['estimated_additional_minutes_low']=round(low,2);row['estimated_additional_minutes_high']=round(high,2);row['workload_estimate_min']=round(float(row['workload_estimate_min'])+low,2);row['workload_note']='Lower planning estimate: historical base + two audio passes each, 1.5 min answering, 0.5 min per new grammar/correction/order check, 3 min extra speaking, 4 min extra writing. Upper increment separate; actual not measured.'
  elif 161<=day<=165:
   x=ps[day];row.update(source='legacy',thematic='True',structural_extended='True',content_field_proxy='True',words=len(x['words']),phrases=len(x['phrases']),grammar_checks=len(x['grammar']['exercises']),reading_words=len(' '.join(x['reading']['paragraphs']).split()),reading_questions=len(x['reading']['questions']),dialogue_turns=len(x['dialogue']),speaking=len(x['speaking']),writing=len(x['writing']),transfer=3,pronunciation='True',dictation='True',review_plan='True',fallback_audio='NOT_RENDERED_THIS_STAGE',workload_estimate_min='',workload_note='60-minute plan only; actual not measured',deficits='neural_audio;independent_CEFR;actual_duration;android')
  rows.append(row)
 assert len(rows)==300
 for k,v in [('thematic',201),('structural_extended',106),('content_field_proxy',85)]:assert sum(truth(x[k]) for x in rows)==v,(k,sum(truth(x[k]) for x in rows))
 with (out/'main-depth-300.csv').open('w',newline='') as h:w=csv.DictWriter(h,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 with (out/'migration-300.csv').open('w',newline='') as h:w=csv.DictWriter(h,fieldnames=r['migration'][0]);w.writeheader();w.writerows(r['migration'])
 months=[dict(month=m,thematic=sum(truth(x['thematic']) for x in rows[(m-1)*30:m*30]),extended=sum(truth(x['structural_extended']) for x in rows[(m-1)*30:m*30]),field_proxy=sum(truth(x['content_field_proxy']) for x in rows[(m-1)*30:m*30]),neural_main=0) for m in range(1,11)]
 assert sum(x['thematic'] for x in months)==count['main_thematic'] and sum(x['extended'] for x in months)==count['main_extended']
 # Check exact and near duplicate additional listening texts using word-bigram Jaccard; not semantic review.
 def bigrams(t):
  w=re.findall(r"[a-z]+",t.lower());return set(zip(w,w[1:]))
 passages=[(k,v['passage']) for k,v in extra.items()];assert len({t for k,t in passages})==60
 pairs=[]
 for i,(k,t) in enumerate(passages):
  x=bigrams(t)
  for kk,tt in passages[i+1:]:
   y=bigrams(tt);pairs.append((len(x&y)/len(x|y),k,kk))
 pairs.sort(reverse=True)
 # Preserve the old dialogue jobs and prior identity evidence; add missing authored contexts only.
 q=json.loads((prior/'evidence/neural-queue-104.json').read_text());known={j['id'] for j in q['jobs']+q['matching_prior']};old_jobs=json.dumps(q['jobs'],ensure_ascii=False);voices=[['af_heart','en-us'],['bm_george','en-gb'],['am_michael','en-us']];added=0
 for day,x in sorted(ps.items()):
  if x['id'] in known:continue
  roles=list(dict.fromkeys(t[0] for t in x['dialogue']));assert 2<=len(roles)<=3
  q['jobs'].append(dict(day=day,id=x['id'],level=x['level'],text_sha256=sha('\n'.join(t[1] for t in x['dialogue'])),dialogue=x['dialogue'],voices=dict(zip(roles,voices)),speed=.98,module=f'wolfie-neural-month{(day-1)//30+1:02}-supplement',state='PENDING_NO_AUDIO'));added+=1
 assert old_jobs==json.dumps(q['jobs'][:100],ensure_ascii=False) and added==50
 q['scope']='Queue only; main authored days incl gaps, historical 51 matching old route, no new neural recordings';q['through_day']=165;q['main_pending_through_day151']=151;q['main_pending_all_authored']=len(q['foundation_jobs'])+sum(j['day']>60 for j in q['jobs']);q['supplementary_pending']=sum(j['day']<=60 for j in q['jobs']);q['main_matching_prior']=0;q['foundation_supplement_jobs']=[dict(id=k,kind=kind,text=v[field],text_sha256=sha(v[field]),state='PENDING_NO_NEURAL_AUDIO') for k,v in extra.items() for kind,field in [('listening','passage'),('extra-dictation','dictation')]];assert q['main_pending_all_authored']==201 and q['supplementary_pending']==9
 (out/'neural-queue-105.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
 oldaudio=[]
 with zipfile.ZipFile(prior/'foundation-fallback-audio.zip') as z:
  assert z.testzip() is None
  man=next(x for x in z.namelist() if x.endswith('manifest.json'));prefix=man.removesuffix('manifest.json');oldaudio=json.loads(z.read(man));assert len(oldaudio)==120
  for x in oldaudio:assert hashlib.sha256(z.read(prefix+x['file'])).hexdigest()==x['sha256']
 m=dict(count,main_field_proxy=85,main_contiguous_thematic=next(i for i,x in enumerate(rows) if not truth(x['thematic'])),main_contiguous_extended=0,legacy_contiguous_extended=151,independently_qualified=0,foundation_full_extended=0,months=months,foundation_listening_passages=60,foundation_new_objective=300,foundation_new_open=120,foundation_estimate_low_range=[min(float(x['workload_estimate_min']) for x in rows[:60]),max(float(x['workload_estimate_min']) for x in rows[:60])],foundation_estimate_high_range=[round(min(float(base[i]['workload_estimate_min'])-float(base[i]['estimated_additional_minutes_low'])+float(base[i]['estimated_additional_minutes_high']) for i in range(1,61)),2),round(max(float(base[i]['workload_estimate_min'])-float(base[i]['estimated_additional_minutes_low'])+float(base[i]['estimated_additional_minutes_high']) for i in range(1,61)),2)],max_new_passage_bigram_jaccard=pairs[0],audio_new_fallback=120,audio_new_seconds=round(sum(x['seconds'] for x in aud),3),audio_total_fallback=240,audio_total_seconds=round(sum(x['seconds'] for x in aud+oldaudio),3),audio_new_neural=0,main_neural=0,professional_supplements=30,professional_definitions=90,scope='source/host field proxies; not independent CEFR, Android or learning-time qualification')
 (out/'curriculum-105.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');print(json.dumps(m,ensure_ascii=False))
if __name__=='__main__':main()
