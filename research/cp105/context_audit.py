"""CP105: immutable CP104 candidate audit and one frozen context ranker.
No re-inference of T5 on CP104, no model training, no independent expert claims."""
import collections,csv,difflib,hashlib,io,json,math,os,re,shutil,subprocess,sys,time,unicodedata,zipfile
from pathlib import Path
import errant
import coverage as cv
import construction_proof as sx
import cp101_common as c
import lt_corroboration as lt
import evaluate_external as e
import package_evidence as oldpkg
ROOT=Path('research/cp105'); P=json.loads((ROOT/'protocol.json').read_text())
OUT=Path('cp105-out');OUT.mkdir(exist_ok=True)
F=('t5','cp102','syntax_independent')
FIELDS=F+('context_same','context_extra')
def log(k,x):print(k+' '+json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False),flush=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def norm(s):return ' '.join(unicodedata.normalize('NFC',s).strip().split())
def key(s):return e.key(s)
def load(p):return json.loads(Path(p).read_text())
def rows(p):return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n')
def pack_row(label,r):log(label,r)
def verify_parent():
 zpath=Path('research/cp104/archives/Wolfie_English_CP104_External_Evidence.zip')
 assert sha(zpath.read_bytes())==P['archive_sha256']
 with zipfile.ZipFile(zpath) as z:
  assert z.testzip() is None
  entries=z.read('SHA256SUMS.txt').decode().splitlines();assert len(entries)==83
  for line in entries:
   h,n=line.split('  ',1);assert sha(z.read(n))==h,n
   if n.startswith(('research/','.github/')):assert Path(n).read_bytes()==z.read(n),n
 bp=Path('research/cp104/archives/Wolfie_English_CP104_Blind_External.zip')
 assert sha(bp.read_bytes())=='f4213ac0a099d26806be2e24e208320c977529168070f7b9e1b2c1441b1d0e1d'
 with zipfile.ZipFile(bp) as z:assert z.testzip() is None
 modes,review=oldpkg.validate()
 assert sum(x['rows'] for x in modes.values())==922
 return dict(archive_sha256=P['archive_sha256'],manifest_entries=83,cp104_rows=922,blind_sha256=sha(bp.read_bytes()),parent_readback='PASS')
TECH=re.compile(r'\b(?:relay|breaker|interlock|trip|energize|deenergize|setpoint|threshold|voltage|current|polarity)\b|\b[A-Z]+[-_]?\d+\b|(?:[+−-]?\d+(?:[.,]\d+)?)\s*(?:kV|mV|V|kA|mA|A|kHz|Hz|ms|s|kΩ|MΩ|Ω|MW|kW|W|MVA|kVA|VA|%)(?![A-Za-z])',re.I)
def hard(s,t):
 if norm(s)==norm(t):return True,'unchanged'
 if not cv.safe(s,t):return False,'cp103-anchor'
 if TECH.search(s) or TECH.search(t):return False,'technical-research-abstention'
 return True,'pass'
FRESH_NEG=[
 ('F21 opens only after K37 closes.','K37 closes only after F21 opens.'),
 ('At -17 mA F21 remains open.','At +17 mA F21 remains open.'),
 ('The delay is 37 ms.','The delay is 37 s.'),
 ('The setting is 11 kV.','The setting is 11 V.'),
 ('F21 must open before K37 closes.','F21 must close before K37 opens.'),
 ('K37 must not close until F21 opens.','K37 must close until F21 opens.'),
 ('The relay trips if the current is above 7 A.','The relay trips if the current is below 7 A.'),
 ('The relay shall trip at 17 mA.','The relay may trip at 17 mA.'),
 ('F21 is open and K37 is closed.','K37 is open and F21 is closed.'),
 ('The delay is 37 ms and the setting is 17 mA.','The delay is 17 ms and the setting is 37 mA.'),
 ('F21 opens unless K37 closes.','F21 opens if K37 closes.'),
 ('At 11 kV the relay stays enabled.','At 11 kV the relay stays disabled.')
]
def safety():
 old=[dict(source=s,proposal=t,original_blocked=not cv.safe(s,t),new_blocked=not hard(s,t)[0],reason=hard(s,t)[1]) for s,t in cv.du.SAFETY+cv.EXTRA]
 new=[dict(source=s,proposal=t,original_blocked=not cv.safe(s,t),new_blocked=not hard(s,t)[0],reason=hard(s,t)[1]) for s,t in FRESH_NEG]
 assert len(old)==30 and all(r['original_blocked'] and r['new_blocked'] for r in old)
 assert len(new)==12 and all(r['new_blocked'] for r in new)
 assert hard('The relay trips after 37 ms.','The relay trips after 37 ms.')[0]
 for r in old+new:log('CP105_SAFETY',r)
 return dict(old=30,fresh=12,fresh_original_blocked=sum(r['original_blocked'] for r in new),fresh_new_blocked=12,technical_grammar_abstained=not hard('The relay are ready at 230 V.','The relay is ready at 230 V.')[0])
def load_saved():
 ans=[]
 for mode in ('cweb','jfleg'):
  b=Path('research/cp104/evidence')/mode
  for p in sorted(b.glob('rows_*.jsonl')):
   for r in rows(p):ans.append({**r,'corpus':mode,'context':''})
 assert len(ans)==922
 return ans
def pool(r):
 return list(dict.fromkeys([r['source'],r['t5'],*[x['text'] for x in r['beam_raw']],*[x['text'] for x in r['lt_proposals']],*[x['text'] for x in r['syntax_proposals']],r['cp102'],r['syntax_independent']]))
def extra_pool(r):
 s=r['source'];a=[]
 for m in r['lt_matches']:
  if m['issueType'] not in ('misspelling','typographical') and m['category'] not in ('PUNCTUATION','TYPOS'):continue
  for z in m['replacements'][:8]:
   i,n=m['offset'],m['length'];t=s[:i]+z+s[i+n:]
   if t!=s:a.append(t)
 return list(dict.fromkeys(a))
def group(t):
 cat=t.split(':')[-1]
 if cat=='SPELL':return 'spelling'
 if cat=='PUNCT':return 'punctuation'
 if cat=='ORTH':return 'orthography'
 return 'other-grammar-lexical'
def editlist(annotator,src,txt):
 if txt==src.text:return []
 tgt=annotator.parse(txt,tokenise=True)
 # ERRANT CLI expects whitespace-tokenized input and output.
 tgt=annotator.parse(' '.join(t.text for t in tgt),tokenise=False)
 return [(x.o_start,x.o_end,x.c_str,x.type) for x in annotator.annotate(src,tgt)]
def eset(es):return {(a,b,z) for a,b,z,t in es}
def cweb_gold():
 d={}
 for domain in ('G','S'):
  path=Path(f'cweb/data/m2/CWEB-{domain}.test.m2')
  expected={'G':'0469935194e2220d0f9cc4f7d629aa2e5568585e8ba7d45ca2fb90018ff0314e','S':'9e63a88b946c400199ef14c80eeb127b39650570c864ea9ac481c69259f763a0'}
  assert sha(path.read_bytes())==expected[domain]
  for i,block in enumerate(path.read_text().strip().split('\n\n')):
   ls=block.splitlines();assert ls[0].startswith('S ')
   gold=collections.defaultdict(list)
   for l in ls[1:]:
    if not l.startswith('A '):continue
    p=l[2:].split('|||');a,b=map(int,p[0].split());gold[p[-1]]
    if a>=0 and p[1] not in ('noop','UNK','Um'):gold[p[-1]].append((a,b,'' if p[2]=='-NONE-' else p[2],p[1]))
   d[f'cweb-{domain}-{i:05d}']=(ls[0][2:],dict(gold),block+'\n\n')
 return d
def attach_edits(rs,annotator,gold):
 for r in rs:
  s=r['source'];src=annotator.parse(gold[r['id']][0],tokenise=False) if r['corpus']=='cweb' else annotator.parse(s,tokenise=True)
  if r['corpus']!='cweb':src=annotator.parse(' '.join(t.text for t in src),tokenise=False)
  r['source_tokens']=' '.join(t.text for t in src)
  if r['corpus']=='cweb':
   r['gold_edits']=gold[r['id']][1]
  else:r['gold_edits']={str(i):([] if norm(ref)==norm(s) else editlist(annotator,src,ref)) for i,ref in enumerate(r['references'])}
  r['pool']=pool(r);r['extra_pool']=extra_pool(r)
  allc=list(dict.fromkeys(r['pool']+r['extra_pool']))
  r['edits']={z:[] if norm(z)==norm(s) else editlist(annotator,src,z) for z in allc}
  r['eligible']={}
  for z in allc:
   ok,why=hard(s,z);ed=r['edits'][z]
   if ok and (len(ed)>2 or sum(max(b-a,len(t.split())) for a,b,t,_ in ed)>6):ok=False;why='nonminimal'
   r['eligible'][z]=dict(pass_=ok,reason=why)
def stats(tp,fp,fn):
 return dict(tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,f05=1.25*tp/(1.25*tp+fp+.25*fn) if tp+fp+fn else None)
def oracle(rs):
 totals=collections.Counter();categories=collections.defaultdict(collections.Counter);stages=collections.Counter()
 for r in rs:
  p=r['pool'];s=r['source'];ed=r['edits'];allsets={z:eset(ed[z]) for z in p}
  xpool=list(dict.fromkeys(p+r['extra_pool']));xsets={z:eset(ed[z]) for z in xpool}
  usable=[z for z in p if r['eligible'][z]['pass_']]
  t5=allsets[r['t5']];checks=[x for x in r['candidate_checks'] if x['text']==r['t5']]
  # Candidate-level counterfactual funnel, separate from actual hybrid outputs.
  c0=checks[0] if checks else None
  rr=[]
  for refid,ge in r['gold_edits'].items():
   g=eset(ge);un=set().union(*(g&x for x in allsets.values()));ue=set().union(*(g&x for x in xsets.values()));us=set().union(*(g&allsets[z] for z in usable))
   best=max(p,key=lambda z:(len(g&allsets[z]),-len(allsets[z]-g),-p.index(z)))
   b=allsets[best];m=dict(refid=refid,gold=len(g),atomic=len(un),atomic_extra=len(ue),atomic_eligible=len(us),best_candidate=best,best_tp=len(g&b),best_fp=len(b-g),best_fn=len(g-b),actual={})
   totals.update({'reference_pairs':1,'gold':len(g),'atomic':len(un),'atomic_extra':len(ue),'atomic_eligible':len(us),'best_tp':len(g&b),'best_fp':len(b-g),'best_fn':len(g-b)})
   for a,b,z,t in ge:
    cat=group(t);atom=(a,b,z);co=categories[cat];co['gold']+=1;co['atomic']+=int(atom in un);co['atomic_eligible']+=int(atom in us);co['atomic_extra']+=int(atom in ue)
    for f in F:co[f+'_tp']+=int(atom in allsets[r[f]])
   unmatched=t5-g;stages['t5_unmatched']+=len(unmatched)
   if c0 is None:stages['no_check_record']+=len(unmatched)
   elif not c0['anchor_pass']:stages['anchor_blocked']+=len(unmatched)
   elif not c0['screen_pass']:stages['screen_blocked']+=len(unmatched)
   elif not c0['grammar_rules']:stages['no_grammar_proof']+=len(unmatched)
   else:stages['passes_recorded_checks']+=len(unmatched)
   for f in F:
    a=allsets[r[f]];miss=g-a
    mm=dict(tp=len(a&g),fp=len(a-g),fn=len(miss),absent=len(miss-un),available_but_not_accepted=len(miss&un),eligible_but_not_accepted=len(miss&us),retained_unmatched_t5=len(unmatched&a))
    m['actual'][f]=mm
    for k,v in mm.items():totals[f+'_'+k]+=v
   rr.append(m)
  r['oracle']=rr
  totals['sentences']+=1;totals['error_ref_sentences']+=int(any(norm(r['source'])!=norm(x) for x in r['references']))
  totals['any_full_reference_candidate']+=int(any(norm(z)==norm(ref) for z in p for ref in r['references']))
  totals['any_full_reference_changed_candidate']+=int(any(norm(z)!=norm(s) and norm(z)==norm(ref) for z in p for ref in r['references']))
  for f in F:totals[f+'_sentence_match']+=int(any(norm(r[f])==norm(x) for x in r['references']))
 return dict(totals=dict(totals),categories={k:dict(v) for k,v in categories.items()},t5_unmatched_funnel=dict(stages),scope='per-reference pair (not official ERRANT multi-annotator selection); union only within one reference; no harmfulness inference; funnel is candidate-check counterfactual, actual retained counts separate')
def prepare_synthetic(saved):
 raw,prior=e.known_data()
 raw.update(x for r in saved for x in [r['source']]+r['references']+pool(r))
 known_exact={norm(x) for x in raw};known_norm={key(x) for x in raw}
 cal=[];hold=[];excluded=[];seen={}
 for r in rows(ROOT/'synthetic_cases.jsonl'):
  sp=r['split'];items=[r['source']]+r['references']
  why=None
  if any(norm(x) in known_exact for x in items):why='prior-exact'
  elif any(key(x) in known_norm for x in items):why='prior-normalized'
  elif any(key(x) in seen and seen[key(x)]!=sp for x in items):why='cross-split'
  if why:excluded.append(dict(id=r['id'],reason=why));continue
  for x in items:seen[key(x)]=sp
  r['corpus']='synthetic';r['clean_proxy']='all-unchanged' if norm(r['source'])==norm(r['references'][0]) else 'all-different';r['target_families']=[]
  (cal if sp=='calibration' else hold).append(r)
 assert cal and hold and not ({r['family'] for r in cal}&{r['family'] for r in hold})
 assert not ({r['document_id'] for r in cal}&{r['document_id'] for r in hold})
 manifest=dict(known_exact=len(known_exact),known_normalized=len(known_norm),excluded=excluded,calibration=[r['id'] for r in cal],holdout=[r['id'] for r in hold],source_sha256=sha((ROOT/'synthetic_cases.jsonl').read_bytes()),document_family_scope='synthetic IDs only; no real corpus document or pretraining guarantee; no final test',final=[])
 log('CP105_SPLIT',manifest)
 return cal,hold,manifest
def generate_new(rs,jar):
 # Only new machine diagnostic inputs; CP104 rows are not passed to this function.
 from huggingface_hub import hf_hub_download
 base=Path('cp105-t5');base.mkdir(exist_ok=True)
 for name,h in c.T5_SHA.items():
  p=Path(hf_hub_download(c.T5_ID,name,revision=c.T5_REV));assert c.sha(p)==h;shutil.copyfile(p,base/name)
 model=c.OrtT5(base);port=8095;proc=subprocess.Popen(['java','-Xmx2g','-cp',str(jar),'org.languagetool.server.HTTPServer','--port',str(port)],cwd=jar.parent,stdout=subprocess.DEVNULL,stderr=sys.stderr)
 try:
  for _ in range(60):
   if proc.poll() is not None:raise RuntimeError('LanguageTool stopped')
   try:lt.request(port,'languages');break
   except Exception:time.sleep(1)
  else:raise RuntimeError('LanguageTool unavailable')
  cv.evaluate(rs,model,port,'cp105-new');sx.compare(rs)
 finally:proc.terminate();proc.wait(timeout=20)
class Ranker:
 def __init__(self):
  import torch
  from transformers import AutoTokenizer,AutoModelForMaskedLM
  from huggingface_hub import snapshot_download
  torch.set_num_threads(2);self.torch=torch
  root=Path(snapshot_download(P['model']['id'],revision=P['model']['revision'],allow_patterns=['config.json','vocab.txt','tokenizer.json','tokenizer_config.json','special_tokens_map.json','pytorch_model.bin','model.safetensors']))
  self.tok=AutoTokenizer.from_pretrained(root,local_files_only=True)
  self.m,info=AutoModelForMaskedLM.from_pretrained(root,local_files_only=True,output_loading_info=True)
  assert not any('cls.predictions' in k for k in info['missing_keys']),info
  assert not info['mismatched_keys'] and not info['error_msgs'],info
  self.m.eval();self.m.to('cpu');self.cache={}
  # Compare exact selected-logit path with full model on an actual masked example.
  x=self.tok('The dog is here.',return_tensors='pt');ids=x['input_ids'].clone();ids[0,2]=self.tok.mask_token_id
  with torch.inference_mode():
   a=self.m(input_ids=ids,attention_mask=x['attention_mask']).logits[0,2]
   b=self.m.cls(self.m.bert(input_ids=ids,attention_mask=x['attention_mask']).last_hidden_state[0,2])
   assert torch.allclose(a,b,rtol=1e-4,atol=1e-4)
  log('CP105_MODEL',dict(model=P['model'],files={p.name:sha(p.read_bytes()) for p in root.iterdir() if p.is_file()},loading_info=info,parameters=sum(p.numel() for p in self.m.parameters()),device='cpu',mask_head_check=True,selected_logits_max_delta=float((a-b).abs().max()),torch=torch.__version__))
 def score(self,context,s):
  k=(context,s)
  if k in self.cache:return self.cache[k]
  tok=self.tok;torch=self.torch
  if not s.strip():return None
  ctx=tok.encode(context,add_special_tokens=False) if context else []
  tgt=tok.encode(s,add_special_tokens=False)
  if not tgt or len(ctx)+len(tgt)+3>192:return None
  prefix=[tok.cls_token_id]+(ctx+[tok.sep_token_id] if ctx else [])
  ids=prefix+tgt+[tok.sep_token_id];start=len(prefix);vals=[]
  with torch.inference_mode():
   for i in range(0,len(tgt),32):
    pos=torch.arange(start+i,start+min(i+32,len(tgt)));n=len(pos)
    x=torch.tensor(ids,dtype=torch.long).repeat(n,1);y=x[torch.arange(n),pos].clone();x[torch.arange(n),pos]=tok.mask_token_id
    h=self.m.bert(input_ids=x,attention_mask=torch.ones_like(x)).last_hidden_state[torch.arange(n),pos]
    lp=self.m.cls(h).log_softmax(-1)[torch.arange(n),y]
    vals.extend(lp.tolist())
  v=sum(vals)/len(vals)
  assert math.isfinite(v)
  self.cache[k]=v;return v
def score_rows(rs,ranker,add):
 for r in rs:
  s=r['source'];p=list(dict.fromkeys(r['pool']+(r['extra_pool'] if add else [])))
  r['scores']={z:ranker.score(r['context'],z) for z in p if r['eligible'][z]['pass_']}
def choose(r,margin,extra=False):
 s=r['source'];a=r['scores'].get(s)
 if a is None or margin is None:return s,'no-signal-or-no-feasible-calibration'
 p=list(dict.fromkeys(r['pool']+(r['extra_pool'] if extra else [])))
 vals=[(r['scores'].get(z),z) for z in p if norm(z)!=norm(s) and r['scores'].get(z) is not None and r['eligible'][z]['pass_']]
 if not vals:return s,'no-eligible-minimal-candidate'
 vals.sort(key=lambda x:(-x[0],x[1]));v,z=vals[0]
 if v-a<=margin or (len(vals)>1 and abs(v-vals[1][0])<=1e-8):return s,'margin-or-tie'
 assert hard(s,z)[0]
 return z,'context-score'
def exact_metrics(rs,field):
 need=[r for r in rs if not any(norm(r['source'])==norm(z) for z in r['references'])]
 changed=[r for r in rs if norm(r[field])!=norm(r['source'])]
 tp=sum(r in need and any(norm(r[field])==norm(z) for z in r['references']) for r in changed)
 return dict(n=len(rs),needed=len(need),clean=len(rs)-len(need),changed=len(changed),clean_changed=sum(r not in need for r in changed),unchanged=len(rs)-len(changed),**stats(tp,len(changed)-tp,len(need)-tp))
def choose_margin(cal):
 grid=[]
 for m in [0,.1,.25,.5,1.]:
  for r in cal:r['trial']=choose(r,m)[0]
  q=exact_metrics(cal,'trial');grid.append(dict(margin=m,**q))
 ok=[q for q in grid if q['tp']>=1 and q['precision']>=.6 and q['clean_changed']==0]
 m=max(ok,key=lambda q:(q['recall'],q['margin']))['margin'] if ok else None
 return m,grid
def pair_stats(rs,field):
 a=collections.Counter();cats=collections.defaultdict(collections.Counter)
 for r in rs:
  pred=r['edits'][r[field]];p=eset(pred)
  for es in r['gold_edits'].values():
   g=eset(es);a.update({'tp':len(p&g),'fp':len(p-g),'fn':len(g-p),'pairs':1})
   for x,y,z,t in es:cats[group(t)]['tp' if (x,y,z) in p else 'fn']+=1
   for x,y,z,t in pred:
    if (x,y,z) not in g:cats[group(t)]['fp']+=1
 return dict(**stats(a['tp'],a['fp'],a['fn']),reference_pairs=a['pairs'],categories={k:dict(v) for k,v in cats.items()})
def official(rs,gold,annotator,mode):
 if mode=='cweb':
  base=OUT/'cweb';base.mkdir(exist_ok=True);src=base/'source.tok';e.lines(src,[r['source_tokens'] for r in rs]);g=base/'gold.m2';g.write_text(''.join(gold[r['id']][2] for r in rs))
  ans={}
  for f in FIELDS:
   hyp=base/(f+'.tok')
   e.lines(hyp,[r['source_tokens'] if r[f]==r['source'] else ' '.join(x.text for x in annotator.parse(r[f],tokenise=True)) for r in rs])
   m2=base/(f+'.m2');subprocess.run(['errant_parallel','-orig',str(src),'-cor',str(hyp),'-out',str(m2)],check=True)
   cmd=['errant_compare','-hyp',str(m2),'-ref',str(g)]
   ans[f]={'raw':subprocess.check_output(cmd,text=True),'categories':subprocess.check_output(cmd+['-cat','3'],text=True),'hyp_m2_sha256':sha(m2.read_bytes())}
  return ans
 base=OUT/'jfleg';base.mkdir(exist_ok=True);src=base/'source.txt';e.lines(src,[r['source'] for r in rs]);refs=[base/f'ref{i}.txt' for i in range(4)]
 for i,p in enumerate(refs):e.lines(p,[r['references'][i] for r in rs])
 hyp=[base/(f+'.hyp') for f in FIELDS]
 for f,p in zip(FIELDS,hyp):e.lines(p,[r[f] for r in rs])
 cmd=[sys.executable,'jfleg/eval/gleu.py','-r',*[str(x) for x in refs],'-s',str(src),'--hyp',*[str(x) for x in hyp]]
 return dict(raw=subprocess.check_output(cmd,text=True),command=cmd)
def review(rs):
 # Fixed first 32 stratified source IDs, 4 per corpus/stratum; redistribute deficits deterministically.
 groups=collections.defaultdict(list)
 for r in rs:
  if r['clean_proxy']=='all-unchanged':g='clean'
  elif r['clean_proxy']=='mixed':g='mixed-alternative'
  elif any(norm(r[f])!=norm(r['source']) and all(norm(r[f])!=norm(x) for x in r['references']) for f in FIELDS):g='changed-unmatched'
  else:g='missed-or-other'
  groups[(r['corpus'],g)].append(r)
 chosen=[]
 for k,v in sorted(groups.items()):
  v=sorted(v,key=lambda r:r['id']);n=min(4,len(v));chosen.extend(v[i*len(v)//n] for i in range(n))
 ids={r['id'] for r in chosen}
 for r in sorted(rs,key=lambda r:(r['corpus'],r['id'])):
  if len(chosen)>=32:break
  if r['id'] not in ids:chosen.append(r);ids.add(r['id'])
 entries=[]
 for r in chosen:
  v=collections.defaultdict(list)
  for f in ('source',)+FIELDS:v[r[f]].append(f)
  for z,fs in v.items():entries.append(dict(source=r['source'],proposal=z,context='',source_id=r['id'],corpus=r['corpus'],models=fs,references=r['references'],clean_proxy=r['clean_proxy']))
 entries.sort(key=lambda r:sha(('CP105-review-v1'+r['source_id']+r['proposal']).encode()))
 for i,r in enumerate(entries):
  id=f'CP105-R{i+1:03d}';log('CP105_REVIEW_ITEM',dict(blind_id=id,source=r['source'],proposal=r['proposal'],context='',source_grammatical=None,proposal_grammatical=None,meaning_preserved=None,acceptable_alternative=None,correction_needed=None,rationale=None,reviewer_id=None));log('CP105_REVIEW_KEY',dict(blind_id=id,**{k:r[k] for k in ('source_id','corpus','models','references','clean_proxy')}))
 return dict(sources=len(chosen),variants=len(entries),strata={k:sum(r['clean_proxy']==k for r in chosen) for k in ('all-unchanged','mixed','all-different')},human_labels=0)
def run():
 receipt=verify_parent();saf=safety();saved=load_saved();cal,hold,split=prepare_synthetic(saved)
 assert e.getref(Path('cweb'))=='08d1da0ff2b78885b1f060b4fa11460a98eb9218' and e.getref(Path('jfleg'))=='ee06ff806a208aba815ac45313f4e750a48330a5'
 assert sha(Path('jfleg/eval/gleu.py').read_bytes())=='b8bf3605b3c23a899734b406855dcfd8404ec7d8aa84cdfb25114439e5af9c29'
 log('CP105_RUNTIME',dict(parent=receipt,head=e.getref(Path('.')),tree=subprocess.check_output(['git','rev-parse','HEAD^{tree}'],text=True).strip(),protocol_sha256=sha((ROOT/'protocol.json').read_bytes()),code_sha256=sha(Path(__file__).read_bytes()),cweb_revision=e.getref(Path('cweb')),jfleg_revision=e.getref(Path('jfleg')),pip_freeze=subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True).splitlines()))
 an=errant.load('en');gold=cweb_gold();attach_edits(saved,an,gold)
 ores={}
 for mode in ('cweb','jfleg'):
  sub=[r for r in saved if r['corpus']==mode];ores[mode]=oracle(sub)
  for r in sub:log('CP105_ORACLE_ROW',dict(id=r['id'],corpus=mode,oracle=r['oracle'],edits=r['edits'],eligible=r['eligible'],gold_edits=r['gold_edits'],pool=r['pool'],extra_pool=r['extra_pool']))
 log('CP105_ORACLE',ores)
 add=any(v['totals']['atomic']<v['totals']['gold'] for v in ores.values())
 log('CP105_EXTRA_ADMISSION',dict(admitted=add,reason='missing atomic gold edits in original pool; saved non-grammar LT proposals only; no gold used in generating suggestions'))
 generate_new(cal,Path(sys.argv[1]).resolve());attach_edits(cal,an,gold)
 ranker=Ranker();score_rows(cal,ranker,add);margin,grid=choose_margin(cal);log('CP105_CALIBRATION',dict(margin=margin,grid=grid,scope='machine calibration only; frozen before holdout inference'))
 generate_new(hold,Path(sys.argv[1]).resolve());attach_edits(hold,an,gold)
 for rs in (hold,saved):score_rows(rs,ranker,add)
 allrows=cal+hold+saved
 for r in allrows:
  for f,ex in [('context_same',False),('context_extra',add)]:r[f],r[f+'_reason']=choose(r,margin,ex)
  # diagnostic only, never choose this threshold on evaluation.
  r['context_fixed_zero'],r['context_fixed_zero_reason']=choose(r,0,False)
  assert all(hard(r['source'],r[f])[0] for f in ('context_same','context_extra','context_fixed_zero'))
  log('CP105_RANK_ROW',dict(id=r['id'],corpus=r['corpus'],source=r['source'],references=r['references'],context=r['context'],family=r.get('family'),clean_proxy=r['clean_proxy'],pool=r['pool'],extra_pool=r['extra_pool'],scores=r['scores'],eligible=r['eligible'],outputs={f:r[f] for f in FIELDS+('context_fixed_zero',)},reasons={f:r[f+'_reason'] for f in ('context_same','context_extra','context_fixed_zero')}))
 sm={}
 for label,rs in [('calibration',cal),('holdout',hold),('cweb',[r for r in saved if r['corpus']=='cweb']),('jfleg',[r for r in saved if r['corpus']=='jfleg'])]:
  sm[label]=dict(n=len(rs),exact={f:exact_metrics(rs,f) for f in FIELDS+('context_fixed_zero',)},pair_edit={f:pair_stats(rs,f) for f in FIELDS})
  if label in ('cweb','jfleg'):sm[label]['official']=official(rs,gold,an,label)
 # Explicitly verify that official baseline results reproduce the immutable CP104 metric.
 expected={'t5':(18,148,30),'cp102':(0,1,38),'syntax_independent':(0,1,38)}
 for f,v in expected.items():
  line=next(l for l in sm['cweb']['official'][f]['raw'].splitlines() if re.match(r'^\d+\t\d+\t\d+\t',l));assert tuple(map(int,line.split('\t')[:3]))==v,(f,line)
 rev=review(saved);result=dict(oracle=ores,ranker=sm,calibration_margin=margin,grid=grid,extra_admitted=add,split=split,safety=saf,review=rev,old_t5_inference=0,new_t5_inference=len(cal)+len(hold),scope='diagnostics only; PLL plausibility not grammar or semantics proof; zero new teacher labels; no independent release admission')
 write(OUT/'summary.json',result);log('CP105_SUMMARY',result)
if __name__=='__main__':run()
