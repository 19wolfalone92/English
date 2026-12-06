"""Frozen bounded CPU research experiment; no independent expert exam claim."""
import hashlib,json,pathlib,subprocess,sys,unicodedata,os,tempfile
from huggingface_hub import snapshot_download
sys.path.insert(0,'research/cp109');sys.path.insert(0,'research/cp101')
from governor import Governor,Experiment
from cp101_common import synthetic,T5_ID,T5_REV
from generator_eval import evaluate
P=pathlib.Path
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def norm(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split())
def write(p,x):P(p).write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in x))
def log(k,x):print(k+' '+json.dumps(x,ensure_ascii=False,sort_keys=True),flush=True)
root=P('cp110-generator');root.mkdir(exist_ok=True)
allrows=[]
for corpus in ('cweb','jfleg'):
 rs=[json.loads(l) for p in sorted(P('research/cp104/evidence',corpus).glob('rows_*.jsonl')) for l in p.read_text().splitlines() if l.strip()]
 assert len(rs)=={'cweb':192,'jfleg':730}[corpus]
 for r in rs:
  d=r.pop('row_digest');assert d==digest(r);r['corpus']=corpus
 allrows.extend(rs)
selected=[]
for corpus in ('cweb','jfleg'):
 rs=[r for r in allrows if r['corpus']==corpus]
 selected.extend(sorted(rs,key=lambda r:hashlib.sha256(('CP110-fixed-42:'+r['id']).encode()).hexdigest())[:32])
assert len({r['id'] for r in selected})==64
known={norm(v) for r in allrows for v in [r['source']]+r['references']}
train=[{'source':r['source'],'target':r['target']} for r in synthetic('train') if norm(r['source']) not in known and norm(r['target']) not in known]
assert train and not any(norm(r['source']) in known or norm(r['target']) in known for r in train)
write(root/'train.jsonl',train);write(root/'eval.jsonl',selected);write(root/'inputs.jsonl',[{'id':r['id'],'source':r['source']} for r in selected])
model=P(snapshot_download(T5_ID,revision=T5_REV,allow_patterns=['config.json','generation_config.json','pytorch_model.bin','tokenizer.json','tokenizer_config.json','special_tokens_map.json','spiece.model','README.md']))
assert model.name==T5_REV
files={str(p.relative_to(model)):sha(p) for p in sorted(model.rglob('*')) if p.is_file()}
assert files['pytorch_model.bin']=='90ddeb20517df53f91ecda2a310465ebdf2eef5e6115d4dad5602c35b8c941e8'
ev=P('research/cp110/generator_eval.py');tr=P('research/cp110/generator_train.py');eh=sha(ev);th=sha(tr)
contract=dict(model=T5_ID,revision=T5_REV,model_files=files,train_sha=sha(root/'train.jsonl'),eval_sha=sha(root/'eval.jsonl'),input_sha=sha(root/'inputs.jsonl'),evaluator=eh,trainer=th,seed=42,train_rows=len(train),test_ids=[r['id'] for r in selected],test_scope='disclosed CP104 diagnostic; no independent final',steps=60,lr=.0002,clean_weight=2,beam=[1,4,8],gpu=0,wall_seconds=720)
(root/'contract.json').write_text(json.dumps(contract,sort_keys=True,indent=2));log('CP110_GENERATOR_CONTRACT',contract)
g=Governor(root/'governor.sqlite',approved_gpus=[],gpu_seconds_budget=0)
spec=Experiment('cp110-t5-lora-cpu-001','t5','cp109','Identity-weighted LoRA plus broader decoding improves candidate pool without sacrificing recall',digest(contract),digest([contract['train_sha'],contract['eval_sha']]),eh,42,0,720,'stored CP104 T5 and real base FP32')
# Independent in code, not in human annotation. No closed evaluation data is provided to trainer.
ad,reason=g.admit(spec,independent_evaluator=True);assert ad and reason=='ADMITTED'
log('CP110_GOVERNOR_ADMISSION',dict(id=spec.id,reason=reason,slots=ad['slots'],expires=ad['expires'],scope='fixed separate diagnostic scorer; not expert independent gold'))
pred=root/'pred.jsonl'
try:
 subprocess.run([sys.executable,str(tr.resolve()),str(model.resolve()),str((root/'inputs.jsonl').resolve()),str((root/'train.jsonl').resolve()),str(pred.resolve())],check=True,timeout=660,cwd='/tmp')
 assert sha(ev)==eh and sha(tr)==th and sha(root/'eval.jsonl')==contract['eval_sha'] and sha(root/'train.jsonl')==contract['train_sha']
 result=evaluate(root/'eval.jsonl',pred,'cweb',root/'result.json')
 # No promotion: scope disclosed; reject if top-quality declines or recall floor fails.
 reasons=[]
 for corpus in ('cweb','jfleg'):
  a=result[corpus]['base_greedy']['top'];b=result[corpus]['adapted_greedy']['top']
  if b['f05']<a['f05']:reasons.append(corpus+': F0.5 declined')
  if b['recall']<.35:reasons.append(corpus+': recall below .35')
  if b['precision'] is None or b['precision']<.60:reasons.append(corpus+': precision below .60')
  if b['f05']<.45:reasons.append(corpus+': F0.5 below .45')
  if result[corpus]['adapted_greedy']['clean_false_rate'] is None or result[corpus]['adapted_greedy']['clean_false_rate']>.02:reasons.append(corpus+': clean-change gate not met')
 reasons.append('independent meaning and teacher examination not available')
 status='DISCARDED' if len(reasons)>1 else 'EVALUATION_PENDING'
 receipt=dict(id=spec.id,decision=status,reasons=reasons,result_sha=sha(root/'result.json'),pred_sha=sha(pred),contract_sha=sha(root/'contract.json'))
 (root/'receipt.json').write_text(json.dumps(receipt,sort_keys=True))
 assert g.finish(spec.id,ad['token'],status=status,evidence_sha256=sha(root/'receipt.json'))
 log('CP110_GOVERNOR_FINAL',receipt)
 # Retain row-level outputs in CI logs for reproducing evaluation, no artifact upload.
 for line in pred.read_text().splitlines():print('CP110_GENERATOR_ROW '+line,flush=True)
except BaseException as e:
 p=root/'failure.txt';p.write_text(type(e).__name__+': '+str(e))
 g.finish(spec.id,ad['token'],status='FAILED',evidence_sha256=sha(p));raise
