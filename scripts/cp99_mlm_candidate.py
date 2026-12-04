"""Research only: independent compact masked LM corroboration of bounded T5 edits.
No product change, no evaluation gold used for inference, no claim of semantic proof.
"""
import json,pathlib,time,statistics,collections,hashlib,tarfile,subprocess,re,os
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from nltk.tokenize import TreebankWordTokenizer,TreebankWordDetokenizer
from nltk.stem.snowball import EnglishStemmer
import torch
from transformers import AutoTokenizer,AutoModelForMaskedLM
from pathlib import Path
torch.set_num_threads(2);torch.set_num_interop_threads(1)
root=Path('mlm-model')
mt=AutoTokenizer.from_pretrained(root,local_files_only=True,trust_remote_code=False)
model,info=AutoModelForMaskedLM.from_pretrained(root,local_files_only=True,trust_remote_code=False,use_safetensors=False,output_loading_info=True)
missing=[x for x in info['missing_keys'] if not x.endswith('position_ids')]
assert not missing and not info.get('mismatched_keys'),info
model.eval()
print('CP99_MLM_MODEL',json.dumps(dict(parameters=sum(p.numel() for p in model.parameters()),missing=missing,unexpected=info['unexpected_keys'],hidden=model.config.hidden_size,layers=model.config.num_hidden_layers,source='google/bert_uncased_L-4_H-256_A-4@e202cd790ed869c2af754c3ce19de62ccb3d5f26')))
archive=Path('wi-locness.tar.gz')
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='d5cbf68cda3da0c3af69dd672614d07287bfe996b87da0c75051d5349d76c666'
with tarfile.open(archive,'r:gz') as a:
 m=[x for x in a.getmembers() if x.isfile() and x.name.endswith('/m2/ABCN.dev.gold.bea19.m2')];assert len(m)==1
 full=a.extractfile(m[0]).read().decode('utf-8')
blocks=[b for b in full.strip().split('\n\n') if b.startswith('S ')]
assert len(blocks)==4384
previous=set(sorted(range(len(blocks)),key=lambda i:hashlib.sha256(('wolfie-cp99-bea-dev-v1:'+str(i)).encode()).digest())[:512])
remaining=sorted(set(range(len(blocks)))-previous,key=lambda i:hashlib.sha256(('wolfie-cp99-mlm-v1:'+str(i)).encode()).digest())
splits={'calibration':sorted(remaining[:512]),'heldout':sorted(remaining[512:1024])}
assert not (set(splits['calibration'])&set(splits['heldout'])|previous&set(splits['calibration'])|previous&set(splits['heldout']))
tb=TreebankWordTokenizer();dt=TreebankWordDetokenizer();stem=EnglishStemmer()
tok=Tokenizer.from_file('model/tokenizer.json')
o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
enc=ort.InferenceSession('model/encoder_model_quant.onnx',o,providers=['CPUExecutionProvider']);dec=ort.InferenceSession('model/init_decoder_quant.onnx',o,providers=['CPUExecutionProvider'])
def t5(s):
 try:
  if len(s)>1024 or not s.strip() or '<' in s or '>' in s:raise ValueError('input bound')
  ids=tok.encode(s).ids
  if not 2<=len(ids)<=256 or ids[-1]!=1 or not all(3<=x<32000 for x in ids[:-1]):raise ValueError('input vocabulary')
  a=np.array([ids],dtype=np.int64);mask=np.ones_like(a)
  h=enc.run(['hidden_states'],{'input_ids':a,'attention_mask':mask})[0];p=[0]
  for step in range(128):
   v=dec.run(['logits'],{'input_ids':np.array([p],dtype=np.int64),'encoder_attention_mask':mask,'encoder_hidden_states':h})[0][0,-1]
   if v.shape!=(32128,) or not np.isfinite(v).all():raise ValueError('logits')
   n=int(np.argmax(v))
   if n==1:
    out=tok.decode(p[1:],skip_special_tokens=True).strip()
    if not out:raise ValueError('empty')
    return out,None
   if not 3<=n<32000:raise ValueError('output vocabulary')
   p.append(n)
  raise ValueError('no EOS')
 except Exception as e:return None,str(e)
pattern=re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*|[^\s]")
groups=[{'a','an'},{'am','is','are'},{'was','were'},{'has','have'},{'do','does'},{'i','me'},{'he','him'},{'she','her'},{'we','us'},{'they','them'}]
def allowed(a,b):
 x,y=a.lower(),b.lower()
 if x==y or not x.isalpha() or not y.isalpha() or a[1:]!=a[1:].lower() or b[1:]!=b[1:].lower():return False
 if any(x in g and y in g for g in groups):return True
 # Require ordinary inflectional surface patterns, not arbitrary lexical substitution.
 if not x.isascii() or not y.isascii() or min(len(x),len(y))<3:return False
 if stem.stem(x)!=stem.stem(y):return False
 return any(x.endswith(s)!=y.endswith(s) for s in ('s','es','ies','ed','ing'))
def variants(s,t):
 if not t:return []
 a=list(pattern.finditer(s));b=list(pattern.finditer(t))
 if len(a)!=len(b) or len(a)>100:return []
 out=[]
 for x,y in zip(a,b):
  if x.group()==y.group() or not allowed(x.group(),y.group()):continue
  # Preserve source case and all non-edited bytes; protect internal capitalized names.
  if x.start()>0 and x.group()[0].isupper():continue
  z=s[:x.start()]+y.group()+s[x.end():]
  if z not in out:out.append(z)
 return out[:8]
@torch.inference_mode()
def pll(s):
 t=mt(s,return_tensors='pt',add_special_tokens=True)
 ids=t['input_ids'][0]
 if len(ids)>128 or len(ids)<3 or int(mt.unk_token_id) in ids.tolist():return None
 positions=[i for i,k in enumerate(ids.tolist()) if k not in mt.all_special_ids]
 if not positions:return None
 vals=[]
 for start in range(0,len(positions),16):
  pos=positions[start:start+16]
  batch=ids.repeat(len(pos),1);j=torch.arange(len(pos));p=torch.tensor(pos)
  gold=batch[j,p].clone();batch[j,p]=mt.mask_token_id
  out=model(input_ids=batch,attention_mask=torch.ones_like(batch)).logits[j,p,:]
  v=torch.log_softmax(out,dim=-1)[j,gold]
  if not torch.isfinite(v).all():return None
  vals.extend(v.tolist())
 return sum(vals)/len(vals)
scorer=Path('cp98-scorer-path.txt').read_text().strip()
image=os.environ['CP99_M2_IMAGE']
def m2(hyp,gold):
 run=subprocess.run(['docker','run','--rm','--network','none','--read-only','-v',os.getcwd()+':/eval:ro','-w','/eval',image,'python',scorer,hyp,gold],capture_output=True,text=True,check=True)
 out=run.stdout
 return [float(re.search(k+r'\s*:\s*([0-9.]+)',out).group(1)) for k in ('Precision','Recall','F_0.5')]
def score(name,rows,kind,threshold=None):
 file=f'cp99-mlm-{name}-{kind}.hyp';gold=f'cp99-mlm-{name}.m2'
 def hypothesis(r):
  if kind=='baseline':return r['base']
  if kind=='raw-t5':return r['t5'] or r['source']
  return r['selected'] if r['delta'] is not None and r['delta']>=threshold else r['base']
 h=[hypothesis(r) for r in rows]
 def original_tokenized(r,x):return r['original'] if x.strip()==r['source'].strip() else ' '.join(tb.tokenize(x.replace('\n',' ').replace('\r',' ')))
 Path(file).write_text(''.join(original_tokenized(r,x)+'\n' for r,x in zip(rows,h)))
 metrics=m2(file,gold)
 changed=sum(x!=r['base'] for r,x in zip(rows,h))
 print('CP99_MLM_SCORE',json.dumps(dict(split=name,kind=kind,threshold=threshold,p=metrics[0],r=metrics[1],f=metrics[2],added=changed,sha256=hashlib.sha256(Path(file).read_bytes()).hexdigest())),flush=True)
 return metrics,changed
def prepare(name):
 sel=splits[name];gold=('\n\n'.join(blocks[i] for i in sel)+'\n\n').encode()
 Path(f'cp99-mlm-{name}.m2').write_bytes(gold)
 print('CP99_MLM_SPLIT',json.dumps(dict(split=name,n=len(sel),indices=sel,sha256=hashlib.sha256(gold).hexdigest())),flush=True)
 rows=[]
 for i in sel:
  original=blocks[i].splitlines()[0][2:];s=dt.detokenize(original.split());t,e=t5(s)
  rows.append(dict(id=i,source=s,original=original,t5=t,error=e,variants=variants(s,t)))
 Path('cp99-mlm-internal.json').write_text(json.dumps(rows,ensure_ascii=False))
 subprocess.run(['node','scripts/cp99_mlm_gate.mjs','cp99-mlm-internal.json','cp99-mlm-gated.json'],check=True)
 gate=json.loads(Path('cp99-mlm-gated.json').read_text())
 assert len(gate)==len(rows)
 for r,g in zip(rows,gate):
  assert r['id']==g['id'];r.update(base=g['base'],selected=g['base'],delta=None)
  if not g['variants']:continue
  baseline=pll(r['source'])
  if baseline is None:continue
  ranked=[]
  for v in g['variants']:
   value=pll(v)
   if value is not None:ranked.append((value-baseline,v))
  if ranked:r['delta'],r['selected']=max(ranked)
 print('CP99_MLM_COVERAGE',json.dumps(dict(split=name,n=len(rows),t5_fail=sum(r['error'] is not None for r in rows),scored=sum(r['delta'] is not None for r in rows),product_changed=sum(r['base']!=r['source'] for r in rows))),flush=True)
 return rows
# Thresholds frozen before inference. No held-out gold is used to choose one.
thresholds=[0.0,0.1,0.25,0.5,0.75,1.0,1.5,2.0]
cal=prepare('calibration');base,_=score('calibration',cal,'baseline');score('calibration',cal,'raw-t5')
res=[(t,*score('calibration',cal,f'gate-{i}',t)) for i,t in enumerate(thresholds)]
qual=[x for x in res if x[2]>=10 and x[1][0]>=max(.95,base[0]) and x[1][1]>=base[1]+.01]
chosen=max(qual,key=lambda x:(x[1][1],x[1][0],x[0])) if qual else max(res,key=lambda x:(x[1][2],x[1][0],x[0]))
print('CP99_MLM_CALIBRATION',json.dumps(dict(threshold=chosen[0],qualified=bool(qual),scope='fixed calibration only; diagnostic threshold when no qualification')),flush=True)
held=prepare('heldout');hb,_=score('heldout',held,'baseline');score('heldout',held,'raw-t5');hc,added=score('heldout',held,'selected',chosen[0])
go=bool(qual) and added>=10 and hc[0]>=max(.95,hb[0]) and hc[1]>=hb[1]+.01
print('CP99_MLM_DECISION',json.dumps(dict(qualified=go,calibration_qualified=bool(qual),heldout_base=hb,heldout_candidate=hc,added=added,scope='host-only; no independent semantics or Android proof; no product promotion')),flush=True)
