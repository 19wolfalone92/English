"""Independent stage after structural checks. Adjudication is required, never inferred
from JSON, a model's own score or NLI alone. Frozen expectations are unchanged."""
import argparse,hashlib,json,zipfile
from pathlib import Path
DIMS=('grammar','meaning','explanation','context','action','exercise')
VALUES={'PASS','FAIL','NA','UNASSESSED'}
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def evaluate(authority,expected,raw,structural,review=None):
 identity=sha({'authority':authority,'reference':expected,'output':raw})
 result={'identity':identity,'structural_ok':bool(structural),'pedagogy':'UNASSESSED','delivery':'NOT_EVALUATED','mastery_update':False}
 if review is None:return result
 if review.get('identity')!=identity or set(review.get('criteria',{}))!=set(DIMS):raise ValueError('review must bind exact frozen input/output and all dimensions')
 criteria=review['criteria']
 for name,c in criteria.items():
  if c.get('grade') not in VALUES or not isinstance(c.get('reason'),str) or not c['reason'].strip():raise ValueError('incomplete review: '+name)
  if c['grade']=='NA' and name not in ('grammar','exercise'):raise ValueError('invalid NA: '+name)
  if name=='grammar' and authority['decision'] in ('CORRECT','KEEP','STYLE') and c['grade']=='NA':raise ValueError('grammar guidance cannot be NA for this action')
  if name=='exercise' and authority['practice_required'] and c['grade']=='NA':raise ValueError('mandatory practice cannot be NA')
  if name=='exercise' and not authority['practice_required'] and c['grade']=='NA' and expected['exercise']:raise ValueError('fixture contradiction')
 grades=[c['grade'] for c in criteria.values()]
 result['criteria']=criteria
 result['pedagogy']='FAIL' if 'FAIL' in grades else 'UNASSESSED' if 'UNASSESSED' in grades else 'PASS'
 result['delivery']='PASS' if structural and result['pedagogy']=='PASS' else 'FAIL' if not structural or result['pedagogy']=='FAIL' else 'NOT_EVALUATED'
 return result

def audit(original,continuation,probe,adjudication):
 with zipfile.ZipFile(original) as z: rows=json.loads(z.read('teacher_v3_corpus.json'))['rows']
 held={r['id']:r for r in rows if r['split']=='FRESH'};assert len(held)==12
 with zipfile.ZipFile(continuation) as z: trained=json.loads(z.read('results.json'))['trained_generation']
 with zipfile.ZipFile(probe) as z: base=[r for r in json.loads(z.read('results.json')) if r['split']=='FRESH']
 reviews=json.loads(Path(adjudication).read_text());assert len(reviews['reviews'])==24
 lookup={(r['variant'],r['id']):r for r in reviews['reviews']};assert len(lookup)==24
 out=[]
 for variant,gen in [('REJECTED_ADAPTER',trained),('BASE_NATURAL_REPLY',base)]:
  assert {x['id'] for x in gen}==set(held)
  for x in gen:
   h=held[x['id']];a=h['authority'];ref=h['target'];assert x['reference']==ref
   if variant=='REJECTED_ADAPTER':
    assert x['source']==a['source'] and x['state']==a['decision'];raw=x['text'];struct=x['verifier']['structural_ok'];assert x['verifier']['authority_sha256']==sha(a)
   else:
    assert x['authority']==a;raw=x['reply'];struct=not x['structural_reasons']
   row=evaluate(a,ref,raw,struct,lookup[variant,x['id']]);out.append({'variant':variant,'id':x['id'],**row})
 return {'scope':'retrospective manual assistant review of saved original outputs; not independent external expert certification or unseen evaluation','frozen_fresh_sha256':sha(list(held.values())),'rows':out,'counts':{v:{'n':sum(x['variant']==v for x in out),'structural':sum(x['variant']==v and x['structural_ok'] for x in out),'pedagogy':sum(x['variant']==v and x['pedagogy']=='PASS' for x in out),'delivery':sum(x['variant']==v and x['delivery']=='PASS' for x in out)} for v in ('REJECTED_ADAPTER','BASE_NATURAL_REPLY')}}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('original');p.add_argument('continuation');p.add_argument('probe');p.add_argument('adjudication');p.add_argument('output');a=p.parse_args();r=audit(a.original,a.continuation,a.probe,a.adjudication);Path(a.output).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
