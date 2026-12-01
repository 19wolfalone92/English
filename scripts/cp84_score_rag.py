import hashlib,json,re,sys
from pathlib import Path
out=Path(sys.argv[1]);p=out/'predictions.json';rows=json.loads(p.read_text());assert len(rows)==30
exam={r['id']:r for r in json.loads(Path('research/teacher_exam.json').read_text())};hold={r['id']:r for r in json.loads(Path('research/cp84_retrieval_holdout.json').read_text())}
def norm(s):return re.sub(r'\s+',' ',s.strip()).lower().rstrip('.?!')
keyed=[];opened=[];selection=[]
for r in rows:
 if r['group']=='original_exam_RAG':
  q=exam[r['id']]
  if 'key' in q:keyed.append(dict(id=r['id'],pass_=norm(r['answer'])==norm(q['key']),answer=r['answer']))
  else:opened.append(dict(id=r['id'],status='HUMAN_REVIEW_REQUIRED'))
 else:
  q=hold[r['id']];chosen=None;valid=False
  if r['answer'] is not None:
   try:
    obj=json.loads(r['answer']);valid=isinstance(obj,dict) and set(obj)=={'id'} and obj['id'] in r['source_ids'];chosen=obj['id'] if valid else None
   except (TypeError,ValueError):pass
  expected=q['allowed'];ok=chosen in expected if expected else chosen is None
  selection.append(dict(id=r['id'],valid_selection=valid,chosen=chosen,correct=ok,abstained=chosen is None))
summary=dict(scope='Linux RAG experiment and authored source selection, not Android or independent educational pass',raw_baseline_keyed=7,keyed_pass=sum(x['pass_'] for x in keyed),keyed_total=len(keyed),open_review_required=len(opened),selector_correct=sum(x['correct'] for x in selection),selector_total=len(selection),selector_valid=sum(x['valid_selection'] for x in selection),predictions_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),keyed=keyed,open=opened,selector=selection)
(out/'score.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False))
