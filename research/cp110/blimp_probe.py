"""Pinned BLiMP external grammatical minimal-pair diagnostic, no tuning."""
import hashlib,json,os,pathlib,random,resource,sys,time,unicodedata
import torch
from huggingface_hub import snapshot_download
from laya import Agent
P=pathlib.Path
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def norm(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split())
def log(k,x):print(k+' '+json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False),flush=True)
torch.manual_seed(42);random.seed(42);torch.set_num_threads(2)
known=set()
for corpus in ('cweb','jfleg'):
 for p in P('research/cp104/evidence',corpus).glob('rows_*.jsonl'):
  for l in p.read_text().splitlines():
   r=json.loads(l);known.update(norm(x) for x in [r['source']]+r['references'])
families=sorted(P('blimp/data').glob('*.jsonl'),key=lambda p:hashlib.sha256(('CP110-42:'+p.name).encode()).hexdigest())[:12]
assert len(families)==12
pairs=[]
for p in families:
 rs=[json.loads(l) for l in p.read_text().splitlines() if l.strip()]
 rs=[r for r in rs if norm(r['sentence_good']) not in known and norm(r['sentence_bad']) not in known]
 rs=sorted(rs,key=lambda r:hashlib.sha256(('CP110-42:'+r['sentence_good']+'\0'+r['sentence_bad']).encode()).hexdigest())[:2]
 assert len(rs)==2
 for r in rs:pairs.append(dict(family=p.stem,good=r['sentence_good'],bad=r['sentence_bad']))
assert len(pairs)==24
log('CP110_BLIMP_PROTOCOL',dict(n=len(pairs),pairs_sha256=hashlib.sha256(json.dumps(pairs,sort_keys=True).encode()).hexdigest(),blimp_revision='3e56b06fcabca9b30822fc66435fca6b1aa40bb1',families=[p.stem for p in families],scope='external authored minimal pairs; exact overlap CP104 checked; prior BLiMP/pretraining exposure unverified; not final exam'))
model_id=os.environ['CP110_LAYA_MODEL'];rev=os.environ['CP110_LAYA_REV']
assert (model_id,rev) in [('convaiinnovations/laya','ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5'),('convaiinnovations/laya-multilingual','d271d5625fc09acfb6e28398584275fdbec9134f')]
root=P(snapshot_download(model_id,revision=rev,allow_patterns=['rl_agent_config.json','model.safetensors','tokenizer/*','encoder/*']))
assert root.name==rev
files={str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
expected={'convaiinnovations/laya':'891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c','convaiinnovations/laya-multilingual':'9d628fd971b700382ac6f65920a86f149777b2e748e0c955fb3b19695aa8f204'}
assert files['model.safetensors']==expected[model_id]
agent=Agent(str(root.resolve()),device='cpu',vegaml=False,expected_sha256=files)
rows=[]
for i,pair in enumerate(pairs):
 outs=[]
 for reverse in [False,True]:
  good_first=(i%2==0)!=reverse
  a,b=(pair['good'],pair['bad']) if good_first else (pair['bad'],pair['good'])
  q={'grammar':{'type':'choice','instructions':'Which sentence is grammatical in standard English? Select the grammatical sentence, not the more stylish one.','criteria':{'A':'Sentence A','B':'Sentence B','unclear':'Cannot determine'}}}
  st=time.perf_counter();out=agent.predict(json.dumps({'sentence_A':a,'sentence_B':b}),q);elapsed=time.perf_counter()-st
  choice=out['answers']['grammar']['choice'];gold='A' if good_first else 'B'
  outs.append(dict(choice=choice,gold=gold,correct=choice==gold,answer=out['answers']['grammar'],usage=out['usage'],seconds=elapsed))
 row=dict(id=i,family=pair['family'],pair=pair,outputs=outs,both_correct=all(x['correct'] for x in outs))
 rows.append(row);log('CP110_BLIMP_ROW',row)
log('CP110_BLIMP_SUMMARY',dict(model=model_id,revision=rev,weights=files['model.safetensors'],n=len(rows),calls=2*len(rows),correct_calls=sum(x['correct'] for r in rows for x in r['outputs']),both_correct=sum(r['both_correct'] for r in rows),unclear=sum(x['choice']=='unclear' for r in rows for x in r['outputs']),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,scope='external grammar diagnostic; no calibration or independent semantic labels'))
