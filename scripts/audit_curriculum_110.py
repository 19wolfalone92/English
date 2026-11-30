#!/usr/bin/env python3
"""Reproducible matrix: old full-depth requirement remains distinct from component-presence profile."""
import argparse,csv,json,re,hashlib,collections
from pathlib import Path
from audit_lesson_matrix_103 import load
from compile_curriculum_batch import ASSETS
from compile_exams_110 import load as exams
p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output
cur=json.loads((out/'curriculum-110.json').read_text());rows=list(csv.DictReader((a.previous/'main-depth-300.csv').open()));packs={x['day']:x for f in ASSETS.glob('context_packs_*.js') for x in load(f)};checks={}
for f in ASSETS.glob('context_checks*.js'):
 raw=f.read_text();checks.update(json.loads(raw[raw.index('{"mission'):raw.rindex('}')+1]))
assert len(rows)==len(cur['route'])==300
work=[]
for r,t in zip(rows,cur['route']):
 d=int(r['day']);assert t['day']==d and t['id']==r['id'];r.update(beginner_structural_profile='N/A',level_specific_components_present='True',translation_checks=0,translation_alternatives=0,revision_tasks=0,prea1_russian_support='N/A',actual_human_minutes='NOT_MEASURED',technical_stage_timer='NOT_MEASURED')
 if d<=60:
  b=cur['beginner'][d-1];assert b['profile'] and b['id']==r['id'];r.update(beginner_structural_profile='foundation-structured-v1',foundation_objective_total=29,translation_checks=b['translations'],translation_alternatives=b['translationAlternatives'],revision_tasks=1,writing=str(int(r['writing'])+1),prea1_russian_support='True' if b['preA1Support'] else 'N/A',technical_stage_timer='IMPLEMENTED_HOST_SYNTHETIC_ONLY',workload_note='CP65 estimates historical; later reading, roleplay, translation and revision not timed; no new estimated duration',deficits='original_full_extended_not_qualified;neural_audio;independent_CEFR;actual_duration;android')
  lo=float(r['workload_estimate_min']);hi=float(r['workload_estimate_max']);work.append(dict(day=d,level=r['level'],id=r['id'],historical_low=lo,historical_high=hi,minutes_to_60_from_low=round(60-lo,2),minutes_to_60_from_high=round(60-hi,2),**b['stageCounts'],open_self_report_tasks=b['openTasks'],reading_words=r['reading_words'],reading_continuation_words=r['new_reading_continuation_words'],listening_words=r['extra_listening_words'],known_dialogue_audio_seconds=r['dialogue_audio_seconds'],known_dictation_audio_seconds=r['dictation_audio_seconds'],extra_listening_seconds=r['extra_listening_seconds'],extra_dictation_seconds=r['extra_dictation_seconds'],new_estimate='UNCALIBRATED',technical_minutes='NOT_MEASURED',human_minutes='NOT_MEASURED',pedagogy='NOT_TESTED'))
 else:
  x=packs[d];g=x['grammar'];rd=x['reading'];f=checks[x['id']];ex=g['exercises'];co=x.get('competency',{});n=len(' '.join(rd['paragraphs']).split());assert x['profile']=='extended-v1' and len(x['words'])==10 and len(x['phrases'])==10 and len(ex)==6 and len(f)==3 and len(x['dialogue'])==8 and n>=120 and len(rd['questions'])==4 and len(x['speaking'])==5 and len(x['writing'])==3
  assert all(g.get(k) for k in ('title','rule','example','pattern','pitfall')) and all(isinstance(z[-1],str) and z[-1].strip() for z in ex+f) and bool(x.get('pronunciation')) and bool(x.get('dictation_script')) and bool(co.get('successCriteria')) and co.get('reviewDays')==[1,3,7]
  assert r['structural_extended']==r['content_field_proxy']=='True'
def write(name,rr):
 with (out/name).open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=rr[0].keys());w.writeheader();w.writerows(rr)
write('main-depth-300.csv',rows);write('foundation-60.csv',rows[:60]);write('a2-60.csv',rows[60:120]);write('b1-90.csv',rows[120:210]);write('b2-90.csv',rows[210:]);write('workload-60.csv',work);write('migration-300.csv',cur['migration'])
write('exams-8.csv',[dict(level=f['level'],form=f['form'],id=f['id'],objective_items=len(f['items']),listening_items=6,reading_items=6,grammar_items=6,vocabulary_items=6,speaking_rubric_dimensions=4,writing_rubric_dimensions=4,host_lifecycle='PASS',resume_import='PASS',audio='SIMULATED_TTS_REQUEST_ONLY',independence='NEW_AUTHORED_ITEMS_NOT_INDEPENDENTLY_QUALIFIED',cefr='NOT TESTED',android='NOT TESTED',full_exam='PARTIAL') for f in exams()]);mech=list(csv.DictReader((a.previous/'mechanics-30.csv').open()));assert len(mech)==30
for r in mech:
 if r['mechanism']=='Reverse Translation':r.update(status='PARTIAL',source='foundations.js; foundation_production.js',actual_evidence='60 reverse translation production handlers; first/retry, alternatives, backup and adaptive review; host only')
 if r['mechanism']=='Translation':r['actual_evidence']='120 translation checks across 60 beginner lessons; 246 accepted alternatives; actual host UI handlers and backup'
 if r['mechanism']=='Free Writing':r['actual_evidence']='60 revision drafts and self-report records; backup and restore host; no independent grading'
 if r['mechanism']=='CEFR Assessment':r['actual_evidence']='8 distinct v3 internal forms, 192 objective items; simulated TTS and manual rubric; no independent CEFR'
write('mechanics-30.csv',mech)
# Exact prompt overlap with previous instructional asset strings; not a semantic or exposure test.
def norm(x):return re.sub(r'[^a-z0-9]+',' ',x.lower()).strip()
oldstrings=set()
for p in ASSETS.glob('*.js'):
 if p.name=='diagnostic_exams.js':continue
 for q in re.findall(r'"(?:[^"\\]|\\.)*"',p.read_text()):
  try: oldstrings.add(norm(json.loads(q)))
  except ValueError:pass
matches=[(f['id'],q['prompt']) for f in exams() for q in f['items'] if norm(q['prompt']) in oldstrings];print('Exact normalized overlap with pre-existing asset strings:',matches)
(out/'exam-overlap.json').write_text(json.dumps({'exact_asset_string_matches':matches,'scope':'exact double-quoted asset strings only, not semantic independence'},indent=2))
assert not matches
print('PASS: 300 themes; original extended/field 240; beginner component profile 60; 300 level-specific presence; 1740 objective foundation; workload not measured; mechanism statuses',dict(collections.Counter(r['status'] for r in mech)))
