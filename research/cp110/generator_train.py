"""Bounded CP110 T5 FP32 decoding and LoRA training. No evaluation labels input."""
import argparse,base64,hashlib,json,pathlib,random,time,resource,sys
import torch
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
from peft import get_peft_model,LoraConfig,TaskType
P=pathlib.Path
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def load(p):return [json.loads(l) for l in P(p).read_text().splitlines() if l.strip()]
def log(k,x):print(k+' '+json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False),flush=True)
def write(p,x):
 with P(p).open('a') as f:f.write(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n')
def run(root,inp,train,out):
 torch.manual_seed(42);random.seed(42);torch.set_num_threads(2)
 assert not torch.cuda.is_available()
 tok=AutoTokenizer.from_pretrained(root,local_files_only=True)
 m=AutoModelForSeq2SeqLM.from_pretrained(root,local_files_only=True).cpu().eval()
 assert sha(P(root)/'pytorch_model.bin')=='90ddeb20517df53f91ecda2a310465ebdf2eef5e6115d4dad5602c35b8c941e8'
 assert sha(P(root)/'tokenizer.json')=='d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335'
 rows=load(inp);tr=load(train);assert all(set(r)=={'id','source'} for r in rows)
 def allowed(s):
  ids=tok(s,add_special_tokens=True)['input_ids']
  return 2<=len(ids)<=256 and ids[-1]==1 and all(3<=i<32000 for i in ids[:-1])
 tr=[r for r in tr if allowed(r['source']) and allowed(r['target'])]
 assert tr
 def infer(model,variants):
  model.eval()
  for row in rows:
   s=row['source'];data={'id':row['id'],'variants':{}}
   for name,cfg in variants:
    if not allowed(s):
     data['variants'][name]=dict(pool=[s],seconds=0,error='unsupported input');continue
    x=tok(s,return_tensors='pt');st=time.perf_counter()
    with torch.inference_mode():z=model.generate(**x,do_sample=False,max_new_tokens=128,**cfg)
    elapsed=time.perf_counter()-st
    # Failed or unfinished generation is retained as source, not hidden.
    outputs=[]
    for y in z.tolist():
     if not y or y[0]!=0 or 1 not in y[1:]:continue
     e=y.index(1,1)
     if any(not 3<=v<32000 for v in y[1:e]) or any(v!=0 for v in y[e+1:]):continue
     v=tok.decode(y[1:e],skip_special_tokens=True).strip()
     if v:outputs.append(v)
    outputs=[v for v in outputs if v]
    data['variants'][name]=dict(pool=list(dict.fromkeys(outputs)) or [s],seconds=elapsed,error=None if outputs else 'no valid EOS output')
   write(out,data)
 infer(m,[('base_greedy',dict(num_beams=1,num_return_sequences=1)),('base_beam4',dict(num_beams=4,num_return_sequences=4,early_stopping=True)),('base_diverse8',dict(num_beams=8,num_beam_groups=4,diversity_penalty=.5,num_return_sequences=8,early_stopping=True))])
 # Prior train split only, fixed twofold weight on clean identity examples.
 m=get_peft_model(m,LoraConfig(task_type=TaskType.SEQ_2_SEQ_LM,r=4,lora_alpha=8,lora_dropout=0.0,target_modules=['q','v'],bias='none'))
 count=sum(p.numel() for p in m.parameters() if p.requires_grad);assert count>0
 weights=[2 if x['source']==x['target'] else 1 for x in tr]
 rng=random.Random(42);optim=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=2e-4)
 m.train();st=time.perf_counter()
 losses=[]
 for i in range(60):
  batch=rng.choices(tr,weights=weights,k=8)
  x=tok([r['source'] for r in batch],return_tensors='pt',padding=True)
  labels=tok(text_target=[r['target'] for r in batch],return_tensors='pt',padding=True)['input_ids'];labels[labels==tok.pad_token_id]=-100
  optim.zero_grad(set_to_none=True);loss=m(**x,labels=labels).loss
  assert torch.isfinite(loss);loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.0);optim.step()
  losses.append(float(loss.detach()))
  if (i+1)%10==0:log('CP110_TRAIN_STEP',dict(step=i+1,loss=losses[-1],elapsed=time.perf_counter()-st))
 adapter=P(out).parent/'adapter';m.save_pretrained(adapter,safe_serialization=True)
 receipt={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in adapter.iterdir() if p.is_file()}
 log('CP110_ADAPTER',dict(trainable=count,steps=60,losses=losses,train_rows=len(tr),clean_rows=sum(x['source']==x['target'] for x in tr),seconds=time.perf_counter()-st,files=receipt))
 # A small adapter is a reproducibility payload; no Actions artifact storage.
 for name in ('adapter_config.json','adapter_model.safetensors'):
  p=adapter/name;b=p.read_bytes()
  if len(b)<=2*1024*1024:
   z=base64.b64encode(b).decode();parts=[z[i:i+20000] for i in range(0,len(z),20000)]
   for j,part in enumerate(parts):log('CP110_ADAPTER_CHUNK',dict(name=name,part=j,n=len(parts),data=part,sha256=sha(p)))
 infer(m,[('adapted_greedy',dict(num_beams=1,num_return_sequences=1)),('adapted_beam4',dict(num_beams=4,num_return_sequences=4,early_stopping=True))])
 log('CP110_GENERATOR_RUNTIME',dict(torch=torch.__version__,cuda=torch.cuda.device_count(),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,rows=len(rows)))
if __name__=='__main__':run(*sys.argv[1:])
