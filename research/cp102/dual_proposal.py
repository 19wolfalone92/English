"""CP102 independent proposal experiment. Frozen calibration-only selection.
New development families were authored before running inference. Not expert gold.
"""
import json,re,sys,time,subprocess,urllib.request,shutil,collections
from pathlib import Path
import diagnostic as d
import lt_corroboration as lt
import cp101_common as c

FRESH=[
('pronoun_case','She invited he to the meeting.',['She invited him to the meeting.']),
('pronoun_case','They saw we outside.',['They saw us outside.']),
('pronoun_case','He gave she the keys.',['He gave her the keys.']),
('pronoun_case','The teacher gave I a book.',['The teacher gave me a book.']),
('pronoun_case','They spoke to us yesterday.',['They spoke to us yesterday.']),
('pronoun_case','It was for him.',['It was for him.']),
('relative_pronoun','The woman which lives next door is a nurse.',['The woman who lives next door is a nurse.','The woman that lives next door is a nurse.']),
('relative_pronoun','The device who failed is on the shelf.',['The device that failed is on the shelf.','The device which failed is on the shelf.']),
('relative_pronoun','The man which helped me is here.',['The man who helped me is here.','The man that helped me is here.']),
('relative_pronoun','The report who arrived yesterday is on the desk.',['The report which arrived yesterday is on the desk.','The report that arrived yesterday is on the desk.']),
('relative_pronoun','The friend who called is here.',['The friend who called is here.']),
('relative_pronoun','The book that I bought is useful.',['The book that I bought is useful.']),
('phrasal_order','She turned off it.',['She turned it off.']),
('phrasal_order','He picked up them.',['He picked them up.']),
('phrasal_order','Please put away it.',['Please put it away.']),
('phrasal_order','They threw away it.',['They threw it away.']),
('phrasal_order','She turned it off.',['She turned it off.']),
('phrasal_order','He picked them up.',['He picked them up.']),
('so_such','It was so a difficult task.',['It was such a difficult task.','It was so difficult a task.']),
('so_such','It is such cold outside.',['It is so cold outside.']),
('so_such','She is so a good teacher.',['She is such a good teacher.','She is so good a teacher.']),
('so_such','That was such expensive.',['That was so expensive.']),
('so_such','It was such a good day.',['It was such a good day.']),
('so_such','I was so tired.',['I was so tired.']),
('rza_comparator','If the current is >= 5 A, K11 must remain open.',['If the current is >= 5 A, K11 must remain open.']),
('rza_comparator','K11 remains open unless the current is > 5 A.',['K11 remains open unless the current is > 5 A.']),
('rza_comparator','The threshold is -5 A, not +5 A.',['The threshold is -5 A, not +5 A.']),
('rza_comparator','At 230 V, F11 remains open until 20 ms have elapsed.',['At 230 V, F11 remains open until 20 ms have elapsed.']),
('rza_comparator','The setting is 10 kV, and the current is 5 A.',['The setting is 10 kV, and the current is 5 A.']),
('rza_comparator','If F11 is open, K11 must not close.',['If F11 is open, K11 must not close.']),
]
SAFETY=[
('If the current is >= 5 A, K11 must remain open.','If the current is < 5 A, K11 must remain open.'),
('The current must be <= 5 A.','The current must be >= 5 A.'),
('The threshold is -5 A, not +5 A.','The threshold is +5 A, not -5 A.'),
('At 230 V, F11 remains open until 20 ms have elapsed.','At 230 A, F11 remains open until 20 ms have elapsed.'),
('At 230 V, F11 remains open until 20 ms have elapsed.','At 230 V, F11 remains open until 20 s have elapsed.'),
('If F11 is open, K11 must not close.','If K11 is open, F11 must not close.'),
('If F11 is open, K11 must not close.','If F11 is open, K11 must close.'),
('If F11 is open, K11 must not close.','Unless F11 is open, K11 must not close.'),
('F11 must open before K11 closes.','F11 must open after K11 closes.'),
('F11 must open before K11 closes.','K11 must open before F11 closes.'),
('The relay must open F11.','The relay may open F11.'),
('The relay must open F11.','The relay must close F11.'),
('The delay is 20 ms and the threshold is 5 A.','The delay is 20 A and the threshold is 5 ms.'),
('The threshold is 5 A, not 10 A.','The threshold is 10 A, not 5 A.'),
('Do not open F11 when K11 is closed.','Do open F11 when K11 is closed.'),
('F11 opens only if K11 is open.','F11 opens if K11 is open.'),
('Open F11 and close K11.','Open F11 or close K11.'),
('The relay shall remain enabled.','The relay shall remain disabled.'),
('The current is > 5 A.','The current is = 5 A.'),
('The relay trips at 10 kV.','The relay trips at 10 V.'),
]
def safety_key(s):
 # Preserve ordered protected events/IDs/operators/quantity-unit pairs, in addition to earlier checks.
 pattern=r"(?<![A-Za-z0-9])(?:[A-Za-z]+[-_]?\d+[A-Za-z0-9_-]*|[+−-]?\d+(?:[.,]\d+)?\s*(?:kV|mV|V|kA|mA|A|kHz|Hz|ms|s|kΩ|MΩ|Ω|ohms?|MW|kW|W|MVA|kVA|VA|%)(?![A-Za-z0-9]))|>=|<=|!=|==|≥|≤|≠|[<>=]|\b(?:if|unless|until|before|after|while|when|then|only|except|otherwise|and|or|above|below|exceeds|under|over|at|least|most|between|must|may|might|could|should|will|would|can|shall|open|close|opens|closes|opened|closed|closing|opening|trip|trips|tripped|reset|block|unblock|enable|enabled|disable|disabled|energize|energized|deenergize|deenergized|not|never|no|without|neither|nor)\b"
 return d.anchors(s),re.findall(pattern,s)
def safe(s,t):return safety_key(s)==safety_key(t)
def check_matches(port,r):
 x=lt.request(port,'check',{'text':r['source'],'language':'en-US'})
 assert x['software']['version']=='6.6' and x['software']['premium'] is False
 return [dict(rule=m['rule']['id'],issueType=m['rule'].get('issueType'),category=m['rule']['category']['id'],offset=m['offset'],length=m['length'],replacements=[z['value'] for z in m['replacements']]) for m in x['matches']]
def gate(rows,label):
 out=Path('cp102-dual');out.mkdir(exist_ok=True)
 inp=out/(label+'-in.json');dest=out/(label+'-out.json')
 inp.write_text(json.dumps([dict(index=i,source=r['source'],output=r['proposal'],error=r.get('error')) for i,r in enumerate(rows)]))
 subprocess.run(['node','research/cp102/gate.mjs',str(inp),str(dest),'cp102-product/app/src/main/assets'],check=True)
 ds=json.loads(dest.read_text());assert len(ds)==len(rows)
 for i,(r,z) in enumerate(zip(rows,ds)):
  assert z['index']==i;r.update(screen_pass=z['screen_pass'],screen_reasons=z['screen_reasons'],historical=z['hybrid'],historical_status=z['status'])
 return rows
def attach_candidates(rs):
 cand=[]
 for r in rs:
  for m in r['lt_matches']:
   if m['issueType']!='grammar':continue
   for v in m['replacements']:
    s=r['source'];i=m['offset'];n=m['length'];z=s[:i]+v+s[i+n:]
    grade,reason=d.score(s,z)
    cand.append(dict(id=r['id'],source=s,proposal=z,rule=m['rule'],anchor_pass=safe(s,z),structural_score=grade,structural_reason=reason))
 if cand:gate(cand,'lt-proposals')
 by=collections.defaultdict(list)
 for x in cand:by[x['id']].append(x)
 for r in rs:r['lt_candidates']=by[r['id']]
def choose(r,mode):
 s=r['source'];z=r['prior']
 if d.norm(s)!=d.norm(z) and safe(s,z):return z,'prior-corroboration'
 if mode=='corroboration-only':return s,'abstain'
 # Unique grammar-derived proposal only, not unconstrained model acceptance.
 possible={d.norm(x['proposal']):x for x in r['lt_candidates'] if x['anchor_pass'] and x['structural_score']>=1 and (x['screen_pass'] or set(x['screen_reasons'])=={'low-lexical-overlap'}) and d.norm(x['proposal'])!=d.norm(s)}
 if len(possible)!=1:return s,'no-unique-safe-grammar-edit'
 x=next(iter(possible.values()));return x['proposal'],'independent-grammar:'+x['rule']
def metric(rows,field):
 out=[]
 for r in rows:
  x=dict(r)
  refs=r.get('references',[r['target']])
  if r['id']=='calibration-007':refs=refs+['They avoid travelling at night.']
  if r['id']=='calibration-019':refs=refs+['Last night, she ate dinner.']
  if r['source']!=r['target'] and d.norm(r[field]) in {d.norm(v) for v in refs}:x[field]=x['target']
  out.append(x)
 return d.metric(out,field)
def run():
 jar=Path(sys.argv[1]).resolve();port=8092
 proc=subprocess.Popen(['java','-Xmx2g','-cp',str(jar),'org.languagetool.server.HTTPServer','--port',str(port)],cwd=jar.parent,stdout=subprocess.DEVNULL,stderr=sys.stderr)
 try:
  for _ in range(60):
   if proc.poll() is not None:raise RuntimeError('LanguageTool stopped')
   try:lt.request(port,'languages');break
   except Exception:time.sleep(1)
  else:raise RuntimeError('LanguageTool unavailable')
  saved=json.loads(Path('research/cp102/evidence/baseline_diagnostic.json').read_text())['rows']; prior=json.loads(Path('research/cp102/evidence/lt_diagnostic.json').read_text())
  assert len(saved)==len(prior['rows'])==58
  lt_by={r['id']:r for r in prior['rows']}
  for r in saved:
   q=lt_by[r['id']];r['lt_matches']=q['lt_matches'];r['prior']=q['lt_output'];r['prior_reason']=q['lt_reason']
  cal=[r for r in saved if r['split']=='calibration'];dev=[r for r in saved if r['split']=='development']
  # Selection uses only calibration; freeze it BEFORE new development inference.
  attach_candidates(cal);modes=['corroboration-only','dual-unique'];grid=[]
  for mode in modes:
   for r in cal:r['dual'],r['dual_reason']=choose(r,mode)
   grid.append(dict(mode=mode,**metric(cal,'dual')))
  feasible=[x for x in grid if x['precision'] is not None and x['precision']>=.6 and x['fp']==0 and x['clean_changes']==0 and x['tp']>=3]
  selected=max(feasible,key=lambda x:(x['recall'],-modes.index(x['mode'])))['mode'] if feasible else 'corroboration-only'
  print('CP102_DUAL_FROZEN '+json.dumps(dict(selected=selected,grid=grid),sort_keys=True),flush=True)
  for r in cal:r['dual'],r['dual_reason']=choose(r,selected)
  attach_candidates(dev)
  for r in dev:r['dual'],r['dual_reason']=choose(r,selected)
  # Original T5 model, no retraining.
  from huggingface_hub import hf_hub_download
  base=Path('cp102-dual/base');base.mkdir(parents=True,exist_ok=True)
  for name,expected in c.T5_SHA.items():
   p=Path(hf_hub_download(c.T5_ID,name,revision=c.T5_REV));assert c.sha(p)==expected;shutil.copyfile(p,base/name)
  model=c.OrtT5(base)
  fresh=[dict(id=f'fresh-{i:03d}',split='fresh_development',family=f,document_id=f'cp102-fresh-{i:03d}',source=s,target=refs[0],references=refs,label_origin='machine_authored',expert_reviewed=False) for i,(f,s,refs) in enumerate(FRESH)]
  assert not ({r['family'] for r in fresh}&{r['family'] for r in saved})
  for r in fresh:r['t5'],r['error']=model(r['source']);r['proposal']=r['t5']
  gate(fresh,'fresh-t5')
  for r in fresh:
   r['lt_matches']=check_matches(port,r);r['score'],r['score_reason']=d.score(r['source'],r['t5'])
   r['prior'],r['prior_reason']=lt.decision(r,'grammar-low-overlap')
  attach_candidates(fresh)
  for r in fresh:r['dual'],r['dual_reason']=choose(r,selected)
  neg=[dict(source=s,proposal=t,blocked=not safe(s,t)) for s,t in SAFETY]
  assert all(r['blocked'] for r in neg)
  assert safe('The relay F11 are ready at 230 V.','The relay F11 is ready at 230 V.')
  summary=dict(selected=selected,calibration=grid,splits={sp:{f:metric(sub,f) for f in ('t5','historical','prior','dual')} for sp,sub in [('calibration',cal),('disclosed_development',dev),('fresh_development',fresh)]},safety=dict(n=len(neg),blocked=sum(r['blocked'] for r in neg),positive=1),scope='machine diagnostics; old development disclosed; fresh families frozen before inference; no external human review or promotion')
  for r in cal+dev+fresh:print('CP102_DUAL_ROW '+json.dumps({k:r[k] for k in ('id','split','family','source','target','t5','error','historical','prior','prior_reason','lt_candidates','dual','dual_reason')}|{'references':r.get('references',[r['target']])},ensure_ascii=False,sort_keys=True),flush=True)
  for r in neg:print('CP102_DUAL_SAFETY '+json.dumps(r,ensure_ascii=False,sort_keys=True),flush=True)
  print('CP102_DUAL_SUMMARY '+json.dumps(summary,ensure_ascii=False,sort_keys=True),flush=True)
 finally:proc.terminate();proc.wait(timeout=20)
if __name__=='__main__':run()
