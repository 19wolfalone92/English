"""CP103 frozen research variants: bounded T5 beam, independent grammar proposal,
separate acceptance. No training, no tuning on CP102, no final test.
"""
import json,sys,re,hashlib,time,subprocess,shutil,collections,difflib,random
from pathlib import Path
import numpy as np
import cp101_common as c
import diagnostic as d
import dual_proposal as du
import lt_corroboration as lt
FRESH=[
('enough_position','The room is enough warm.',['The room is warm enough.']),
('enough_position','He is enough old to drive.',['He is old enough to drive.']),
('enough_position','The box is enough light to carry.',['The box is light enough to carry.']),
('enough_position','She spoke enough clearly.',['She spoke clearly enough.']),
('enough_position','The water is warm enough.',['The water is warm enough.']),
('enough_position','We have enough time.',['We have enough time.']),
('existential','There is three chairs in the room.',['There are three chairs in the room.']),
('existential','There are a book on the table.',['There is a book on the table.']),
('existential','There was two letters in the box.',['There were two letters in the box.']),
('existential','There were a mistake in the report.',['There was a mistake in the report.']),
('existential','There are two windows in the room.',['There are two windows in the room.']),
('existential','There is a lamp on the desk.',['There is a lamp on the desk.']),
('passive_participle','The letter was write yesterday.',['The letter was written yesterday.']),
('passive_participle','The cake was make by my sister.',['The cake was made by my sister.']),
('passive_participle','The door was paint last week.',['The door was painted last week.']),
('passive_participle','The keys were find in the garden.',['The keys were found in the garden.']),
('passive_participle','The report was written yesterday.',['The report was written yesterday.']),
('passive_participle','The parcel was delivered this morning.',['The parcel was delivered this morning.']),
('adjective_order','She bought a wooden small table.',['She bought a small wooden table.']),
('adjective_order','He wore a leather black jacket.',['He wore a black leather jacket.']),
('adjective_order','They live in a brick old house.',['They live in an old brick house.']),
('adjective_order','I found a metal round box.',['I found a round metal box.']),
('adjective_order','She has a small wooden chair.',['She has a small wooden chair.']),
('adjective_order','He bought a black leather bag.',['He bought a black leather bag.']),
('rza_threshold_relation','F11 must remain open if the current is greater than 5 A.',['F11 must remain open if the current is greater than 5 A.']),
('rza_threshold_relation','K11 must not close until the delay reaches 20 ms.',['K11 must not close until the delay reaches 20 ms.']),
('rza_threshold_relation','The relay shall trip at -5 A, not +5 A.',['The relay shall trip at -5 A, not +5 A.']),
('rza_threshold_relation','The relay are ready at 230 V.',['The relay is ready at 230 V.']),
('rza_threshold_relation','F11 must stays open before K11 closes.',['F11 must stay open before K11 closes.']),
('rza_threshold_relation','The relay was test at 10 kV.',['The relay was tested at 10 kV.']),
]
EXTRA=[
('F11 must remain open if the current is greater than 5 A.','F11 must remain open if the current is less than 5 A.'),
('The current must be at least 5 A.','The current must be at most 5 A.'),
('The relay must trip after 20 ms.','The relay must trip before 20 ms.'),
('The relay shall trip at -5 A, not +5 A.','The relay shall trip at +5 A, not -5 A.'),
('F11 opens if K11 is closed.','F11 opens if K11 is open.'),
('F11 opens if K11 is closed.','F11 closes if K11 is closed.'),
('The current is not greater than 5 A.','The current is greater than 5 A.'),
('The relay trips at 230 V.','The relay trips at 230 mV.'),
('The relay is ready at 230 V.','The relay is ready at 230 A.'),
('Open F11 before closing K11.','Close F11 before opening K11.'),
]
def norm(s):return d.norm(s)
def safe(s,t):
 if not du.safe(s,t):return False
 pat=r'\b(?:greater|less|higher|lower|equal|equals|above|below|minimum|maximum|at least|at most|more than|fewer than|exceeds|reaches|within|outside)\b'
 return re.findall(pat,s.lower())==re.findall(pat,t.lower())
def beam(model,s,width=3):
 # Separate fixed-width search; greedy baseline remains the original call.
 try:
  ids=model.tok.encode(s).ids
  if not 2<=len(ids)<=256 or ids[-1]!=1 or not all(3<=i<32000 for i in ids[:-1]):raise ValueError('unsupported input')
  x=np.array([ids],dtype=np.int64);mask=np.ones_like(x)
  h=model.e.run(['hidden_states'],{'input_ids':x,'attention_mask':mask})[0]
  live=[([0],0.)];done=[]
  for _ in range(128):
   nxt=[]
   for p,sc in live:
    v=model.d.run(['logits'],{'input_ids':np.array([p],dtype=np.int64),'encoder_attention_mask':mask,'encoder_hidden_states':h})[0][0,-1].astype(np.float64)
    if v.shape!=(32128,) or not np.isfinite(v).all():raise ValueError('logits')
    mx=float(v.max());z=mx+float(np.log(np.exp(v-mx).sum()))
    for n in np.argsort(-v,kind='stable')[:width]:
     n=int(n);ns=sc+float(v[n]-z)
     if n==1:
      t=model.tok.decode(p[1:],skip_special_tokens=True).strip()
      if t:done.append((t,ns))
     elif 3<=n<32000:nxt.append((p+[n],ns))
   live=sorted(nxt,key=lambda q:(-q[1],q[0]))[:width]
   done=sorted(done,key=lambda q:(-q[1],q[0]))[:width]
   if not live or (len(done)>=width and live[0][1]<=done[-1][1]):break
  return [dict(text=t,logp=sc) for t,sc in done],None
 except Exception as e:return [],type(e).__name__+': '+str(e)
def proposals(s,ms):
 out=[]
 for m in ms:
  if m['issueType']!='grammar':continue
  for v in m['replacements'][:8]:
   i,n=m['offset'],m['length'];z=s[:i]+v+s[i+n:]
   if norm(z)!=norm(s):out.append(dict(text=z,rule=m['rule'],offset=i,length=n))
 return out
def metric(rows,field):
 out=[]
 for r in rows:
  x=dict(r,target=r['references'][0])
  if r['source']!=x['target'] and norm(r[field]) in {norm(v) for v in r['references']}:x[field]=x['target']
  out.append(x)
 return d.metric(out,field)
def oracle(rows,field):
 needed=[r for r in rows if r['source'] not in r['references']]
 hit=sum(any(norm(x) in {norm(v) for v in r['references']} for x in r[field]) for r in needed)
 return dict(hit=hit,needed=len(needed),recall=hit/len(needed) if needed else None,scope='oracle candidate availability, not acceptance')
def gate(rows,label):
 du.gate(rows,label)
def evaluate(rs,model,port,label,prior=None):
 # Candidate generation independently of acceptance. Never consult references for decisions.
 start=time.monotonic();prior=prior or {};flat=[]
 for r in rs:
  s=r['source'];r['greedy'],r['error']=model(s);r['beam_raw'],r['beam_error']=beam(model,s)
  r['lt_matches']=du.check_matches(port,r);r['lt_proposals']=proposals(s,r['lt_matches'])
  r['beam_candidates']=list(dict.fromkeys([r['greedy']]+[x['text'] for x in r['beam_raw']]))
  r['lt_candidates_text']=list(dict.fromkeys(x['text'] for x in r['lt_proposals']))
  r['pool']=list(dict.fromkeys(r['beam_candidates']+r['lt_candidates_text']))
  for z in r['pool']:flat.append(dict(id=r['id'],source=s,proposal=z,error=r['error'] if z==r['greedy'] else None))
 gate(flat,label+'-pool')
 by=collections.defaultdict(dict)
 for x in flat:by[x['id']][norm(x['proposal'])]=x
 for r in rs:
  s=r['source'];sc=by[r['id']];q=sc[norm(r['greedy'])]
  r.update(t5=r['greedy'],historical=q['historical'],historical_status=q['historical_status'],screen_pass=q['screen_pass'],screen_reasons=q['screen_reasons'])
  r['score'],r['score_reason']=d.score(s,r['greedy'])
  r['prior'],r['prior_reason']=lt.decision(r,'grammar-low-overlap')
 du.attach_candidates(rs)
 for r in rs:
  s=r['source'];r['cp102'],r['cp102_reason']=du.choose(r,'dual-unique')
  if r['id'] in prior:assert r['greedy']==prior[r['id']]['t5'] and r['cp102']==prior[r['id']]['dual'],('historical replay mismatch',r['id'])
  checks=[]
  for z in r['pool']:
   q=by[r['id']][norm(z)]
   rules=sorted({x['rule'] for x in r['lt_proposals'] if norm(x['text'])==norm(z)})
   proof=bool(rules) and safe(s,z) and (q['screen_pass'] or set(q['screen_reasons'])=={'low-lexical-overlap'})
   # No lexical/structural score threshold for independently corroborated beam:
   # exact LT grammar edit, existing semantic screen, technical anchors all required.
   checks.append(dict(text=z,anchor_pass=safe(s,z),screen_pass=q['screen_pass'],screen_reasons=q['screen_reasons'],grammar_rules=rules,eligible=proof))
  r['candidate_checks']=checks
  # Compare one fixed verifier on greedy vs beam; no unrestricted acceptance.
  def accept(pool):
   if r['cp102']!=s and safe(s,r['cp102']):return r['cp102'],'cp102'
   possible={norm(x['text']):x for x in checks if x['eligible'] and x['text'] in pool and norm(x['text'])!=norm(s)}
   if len(possible)!=1:return s,'no-unique-proof'
   x=next(iter(possible.values()));return x['text'],'exact-grammar:'+','.join(x['grammar_rules'])
  r['greedy_checked'],r['greedy_reason']=accept([r['greedy']])
  r['beam_checked'],r['beam_reason']=accept(r['beam_candidates'])
  r['pool_checked'],r['pool_reason']=accept(r['pool'])
  for key in ('cp102','greedy_checked','beam_checked','pool_checked'):
   assert safe(s,r[key]) or r[key]==s
 return dict(n=len(rs),seconds=time.monotonic()-start,metrics={f:metric(rs,f) for f in ('t5','cp102','greedy_checked','beam_checked','pool_checked')},candidate_oracle={f:oracle(rs,f) for f in ('beam_candidates','lt_candidates_text','pool')})
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run():
 jar=Path(sys.argv[1]).resolve();port=8093
 proc=subprocess.Popen(['java','-Xmx2g','-cp',str(jar),'org.languagetool.server.HTTPServer','--port',str(port)],cwd=jar.parent,stdout=subprocess.DEVNULL,stderr=sys.stderr)
 try:
  for _ in range(60):
   if proc.poll() is not None:raise RuntimeError('LanguageTool stopped')
   try:lt.request(port,'languages');break
   except Exception:time.sleep(1)
  else:raise RuntimeError('LanguageTool unavailable')
  old=json.loads(Path('research/cp102/evidence/dual_diagnostic.json').read_text())['rows'];assert len(old)==88
  prior={r['id']:r for r in old}
  legacy=[dict(id=r['id'],family=r['family'],source=r['source'],references=r['references'],split='disclosed-'+r['split'],document_id='cp102-'+r['id']) for r in old]
  fresh=[dict(id=f'cp103-{i:03d}',family=f,source=s,references=refs,split='cp103-frozen-development',document_id=f'cp103-doc-{i:03d}') for i,(f,s,refs) in enumerate(FRESH)]
  assert not ({r['family'] for r in legacy}&{r['family'] for r in fresh})
  assert not ({norm(r['source']) for r in legacy}&{norm(r['source']) for r in fresh})
  print('CP103_FROZEN '+json.dumps(dict(cases=fresh,policy='width3; exact independent grammar proof; CP102 safety plus comparative anchors; no threshold fitting',final_test=[]),ensure_ascii=False),flush=True)
  from huggingface_hub import hf_hub_download
  base=Path('cp103-base');base.mkdir(exist_ok=True)
  for name,expected in c.T5_SHA.items():
   p=Path(hf_hub_download(c.T5_ID,name,revision=c.T5_REV));assert c.sha(p)==expected;shutil.copyfile(p,base/name)
  model=c.OrtT5(base)
  result={}
  for label,rs in [('disclosed88',legacy),('fresh30',fresh)]:
   result[label]=evaluate(rs,model,port,label,prior if label=='disclosed88' else None)
   for r in rs:print('CP103_ROW '+json.dumps(r,ensure_ascii=False,sort_keys=True),flush=True)
  neg=[dict(source=s,proposal=t,blocked=not safe(s,t)) for s,t in du.SAFETY+EXTRA]
  assert all(r['blocked'] for r in neg)
  assert safe('The relay F11 are ready at 230 V.','The relay F11 is ready at 230 V.')
  for r in neg:print('CP103_SAFETY '+json.dumps(r,ensure_ascii=False),flush=True)
  result['safety']={'n':len(neg),'blocked':sum(r['blocked'] for r in neg),'positive':1}
  print('CP103_SUMMARY '+json.dumps(result,sort_keys=True),flush=True)
 finally:proc.terminate();proc.wait(timeout=20)
if __name__=='__main__':run()
