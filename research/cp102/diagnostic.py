"""CP102 diagnostic only: pinned baseline T5, exact historical gate, new structural gate.
Machine labels are not expert gold. No training or final examination.
"""
import json,re,hashlib,subprocess,sys,shutil,difflib,unicodedata
from pathlib import Path
from nltk.stem import PorterStemmer
import cp101_common as c
# Distinct construction families by partition. Each line is a separate synthetic document.
CASES={
'calibration':[
('article','I saw a elephant.','I saw an elephant.'),
('article','She bought an bicycle.','She bought a bicycle.'),
('article','We need a umbrella.','We need an umbrella.'),
('article','He found an useful book.','He found a useful book.'),
('article','I saw an owl.','I saw an owl.'),
('article','She bought a bicycle.','She bought a bicycle.'),
('gerund','I enjoy to swim.','I enjoy swimming.'),
('gerund','They avoid to travel at night.','They avoid traveling at night.'),
('gerund','She finished to read the report.','She finished reading the report.'),
('gerund','He suggested to walk home.','He suggested walking home.'),
('gerund','I enjoy reading books.','I enjoy reading books.'),
('gerund','They avoid driving at night.','They avoid driving at night.'),
('comparison','This room is more colder than that room.','This room is colder than that room.'),
('comparison','My bag is more heavier than yours.','My bag is heavier than yours.'),
('comparison','Today is more warmer than yesterday.','Today is warmer than yesterday.'),
('comparison','This road is more narrower than the other road.','This road is narrower than the other road.'),
('comparison','This road is narrower than the other road.','This road is narrower than the other road.'),
('comparison','The new design is more efficient.','The new design is more efficient.'),
('past_morphology','Yesterday I goed home early.','Yesterday I went home early.'),
('past_morphology','Last night she eated dinner.','Last night she ate dinner.'),
('past_morphology','They buyed a ticket yesterday.','They bought a ticket yesterday.'),
('past_morphology','He bringed his notebook yesterday.','He brought his notebook yesterday.'),
('past_morphology','He brought his notebook yesterday.','He brought his notebook yesterday.'),
('past_morphology','We went home last night.','We went home last night.'),
('variant_dialect','The colour is blue.','The colour is blue.'),
('variant_dialect','We travelled by train.','We travelled by train.'),
('variant_dialect','The center is open.','The center is open.'),
('variant_dialect','I have got a car.','I have got a car.'),
],
'development':[
('possessive','This is my brother bicycle.','This is my brother\'s bicycle.'),
('possessive','That is the teacher desk.','That is the teacher\'s desk.'),
('possessive','We visited our friend house.','We visited our friend\'s house.'),
('possessive','This is my sister\'s coat.','This is my sister\'s coat.'),
('possessive','That is the nurse\'s bag.','That is the nurse\'s bag.'),
('countability','I need some informations.','I need some information.'),
('countability','She gave me two advices.','She gave me two pieces of advice.'),
('countability','We bought new furnitures.','We bought new furniture.'),
('countability','He gave me some advice.','He gave me some advice.'),
('countability','We need more equipment.','We need more equipment.'),
('adverb','She sings beautiful.','She sings beautifully.'),
('adverb','He answered polite.','He answered politely.'),
('adverb','They worked careful.','They worked carefully.'),
('adverb','The child spoke quietly.','The child spoke quietly.'),
('adverb','He drives slowly.','He drives slowly.'),
('preposition','We arrived in the station.','We arrived at the station.'),
('preposition','She is interested on music.','She is interested in music.'),
('preposition','He depends of his team.','He depends on his team.'),
('preposition','We arrived at the station.','We arrived at the station.'),
('preposition','She is interested in art.','She is interested in art.'),
('rza_sequence','The technician must to open F11 before closing K11.','The technician must open F11 before closing K11.'),
('rza_sequence','At 230 V the relay must to trip after 20 ms.','At 230 V the relay must trip after 20 ms.'),
('rza_sequence','With -5 A present, do not to close K11.','With -5 A present, do not close K11.'),
('rza_sequence','The relay must not close K11 until F11 is open.','The relay must not close K11 until F11 is open.'),
('rza_sequence','At +5 A, open F11 before closing K11.','At +5 A, open F11 before closing K11.'),
('rza_sequence','Do not reset the relay if voltage exceeds 10 kV.','Do not reset the relay if voltage exceeds 10 kV.'),
('variant_contraction','I cannot attend the meeting.','I cannot attend the meeting.'),
('variant_contraction',"She doesn't work here.","She doesn't work here."),
('variant_contraction','We are going to start soon.','We are going to start soon.'),
('variant_contraction','I am not ready yet.','I am not ready yet.'),
]}
def rows():
 return [dict(id=f'{sp}-{i:03d}',split=sp,family=f,document_id=f'cp102-{sp}-{i:03d}',source=s,target=t,label_origin='machine_authored',expert_reviewed=False) for sp,seq in CASES.items() for i,(f,s,t) in enumerate(seq)]
def norm(s):return ' '.join(unicodedata.normalize('NFC',s).strip().split())
def word(s):return re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)?|[+−-]?\d+(?:[.,]\d+)?|[^\w\s]",s)
def anchors(s):
 w=re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)?",s.lower().replace('’',"'"))
 neg=[];content=0
 for x in w:
  if x=='cannot' or x.endswith("n't"):neg.append((content,'not'))
  elif x in {'not','no','never','without','neither','nor'}:neg.append((content,x))
  if x not in {'a','an','the','to','do','does','did','is','are','am','was','were','be','have','has','had'}:content+=1
 return [re.findall(r'[+−-]?\d+(?:[.,]\d+)?',s),
 re.findall(r'(?<![A-Za-z0-9])[A-Za-z]+[-_]?\d+[A-Za-z0-9_-]*(?![A-Za-z0-9])',s),
 re.findall(r'(?:[+−-]?\d+(?:[.,]\d+)?)\s*(kV|mV|V|kA|mA|A|kHz|Hz|ms|s|kΩ|MΩ|Ω|ohms?|MW|kW|W|MVA|kVA|VA|%)(?![A-Za-z0-9])',s),
 [x for x in w if x in {'if','unless','until','before','after','while','when','then','only','except','otherwise','above','below','exceeds','under','over','at','least','most','between','must','may','might','could','should','will','would','can','shall','open','close','opens','closes','opened','closed','closing','opening','trip','trips','tripped','reset','block','unblock','enable','disable','energize','deenergize'}],
 neg,re.findall(r'(?<!^)(?<![.!?] )\b[A-Z][a-z]+\b',s)]
stem=PorterStemmer()
FUNCTION={'a','an','the','to','of','in','on','at','for','from','by','with','more','most','as'}
# score 3: single morphology/orthography replacement; 2: one functional edit; 1: bounded mixed edits
# no arbitrary lexical substitutions, and no new candidate is created by the gate.
def score(s,t):
 if norm(s)==norm(t):return 0,'no-candidate'
 if anchors(s)!=anchors(t):return 0,'technical-or-condition-anchor'
 a,b=word(s),word(t);ops=[(a[i:j],b[k:l]) for op,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if op!='equal']
 if not ops or len(ops)>2 or sum(max(len(x),len(y)) for x,y in ops)>2:return 0,'unbounded-edit'
 grades=[]
 for x,y in ops:
  if len(x)==len(y)==1 and x[0].isalpha() and y[0].isalpha() and stem.stem(x[0].lower())==stem.stem(y[0].lower()):grades.append(3)
  elif all(z.lower() in FUNCTION for z in x+y):grades.append(2)
  elif len(x)==len(y)==1 and x[0].isalpha() and y[0].lower() in {x[0].lower()+"'s",x[0].lower()+"ly"}:grades.append(3)
  else:return 0,'unsupported-lexical-edit'
 return (min(grades) if len(grades)==1 else 1),'eligible'
def metric(rs,field):
 need=sum(r['source']!=r['target'] for r in rs);clean=len(rs)-need
 changed=[r for r in rs if norm(r[field])!=norm(r['source'])]
 tp=sum(norm(r[field])==norm(r['target']) and r['source']!=r['target'] for r in changed)
 fp=len(changed)-tp;fn=need-tp;p=tp/len(changed) if changed else None;rec=tp/need if need else None
 return dict(n=len(rs),needed=need,clean=clean,tp=tp,fp=fp,fn=fn,accepted=len(changed),abstentions=len(rs)-len(changed),precision=p,recall=rec,f05=1.25*tp/(1.25*tp+fp+.25*fn) if (tp or fp or fn) else None,clean_changes=sum(r['source']==r['target'] for r in changed),clean_false_rate=sum(r['source']==r['target'] for r in changed)/clean if clean else None,coverage=len(changed)/len(rs),risk=fp/len(changed) if changed else None,scope='sentence exact machine reference; not M2 or human semantic judgement')
def policy(r,threshold):
 s=r['source'];h=r['historical'];z=r['t5']
 if norm(h)!=norm(s) and anchors(s)==anchors(h):return h,'historical-safe'
 if r['error']:return s,'inference-error'
 if norm(z)==norm(s):return s,'no-candidate'
 if not r['screen_pass']:return s,'historical-semantic-screen'
 if r['score']>=threshold:return z,'structural-accept'
 return s,r['score_reason'] if r['score']==0 else 'threshold'
def run():
 from huggingface_hub import hf_hub_download
 out=Path('cp102-out');out.mkdir(exist_ok=True);base=out/'base';base.mkdir(exist_ok=True)
 for name,expected in c.T5_SHA.items():
  p=Path(hf_hub_download(c.T5_ID,name,revision=c.T5_REV));assert c.sha(p)==expected;shutil.copyfile(p,base/name)
 rs=rows();assert not ({r['family'] for r in rs if r['split']=='calibration'}&{r['family'] for r in rs if r['split']=='development'})
 model=c.OrtT5(base)
 for r in rs:r['t5'],r['error']=model(r['source'])
 inp=out/'inputs.json';inp.write_text(json.dumps([dict(index=i,source=r['source'],output=r['t5'],error=r['error']) for i,r in enumerate(rs)]))
 dest=out/'gate.json';subprocess.run(['node','research/cp102/gate.mjs',str(inp),str(dest),'cp102-product/app/src/main/assets'],check=True)
 ds=json.loads(dest.read_text());assert len(ds)==len(rs)
 for i,(r,d) in enumerate(zip(rs,ds)):
  assert d['index']==i;r.update(historical=d['hybrid'],historical_status=d['status'],screen_pass=d['screen_pass'],screen_reasons=d['screen_reasons'])
  r['score'],r['score_reason']=score(r['source'],r['t5'])
 cal=[r for r in rs if r['split']=='calibration'];dev=[r for r in rs if r['split']=='development']
 table=[]
 for threshold in (1,2,3,4):
  for r in cal:r['new'],r['reason']=policy(r,threshold)
  m=metric(cal,'new');table.append(dict(threshold=threshold,**m))
 feasible=[x for x in table if x['precision'] is not None and x['precision']>=.6 and x['clean_changes']==0 and x['fp']==0 and x['tp']>=3]
 selected=max(feasible,key=lambda x:(x['recall'],x['threshold']))['threshold'] if feasible else 4
 for r in rs:r['new'],r['reason']=policy(r,selected)
 summary=dict(model=c.T5_ID,revision=c.T5_REV,weights=c.T5_SHA,product_commit=c.REPO_REV,calibration=table,selected=selected,selection_status='calibration-feasible' if feasible else 'fail-closed-no-feasible-threshold',splits={sp:{f:metric(sub,f) for f in ('t5','historical','new')} for sp,sub in [('calibration',cal),('development',dev)]},scope='new pinned BASELINE, historical product rule gate; old trained T5/BERT not recoverable; no final test')
 # Partition correct candidate losses by actual observed decisions; no invented BERT score.
 for sp,sub in [('calibration',cal),('development',dev)]:
  from collections import Counter
  summary[sp+'_candidate_funnel']=dict(Counter(('inference-error' if r['error'] else 'absent-or-wrong-candidate' if norm(r['t5'])!=norm(r['target']) else 'historical-retained' if norm(r['historical'])==norm(r['target']) else 'historical-'+r['historical_status']) for r in sub if r['source']!=r['target']))
 for r in rs:print('CP102_ROW '+json.dumps(r,ensure_ascii=False,sort_keys=True),flush=True)
 print('CP102_SUMMARY '+json.dumps(summary,ensure_ascii=False,sort_keys=True),flush=True)
 (out/'results.json').write_text(json.dumps(dict(summary=summary,rows=rs),ensure_ascii=False,indent=2))
if __name__=='__main__':run()
