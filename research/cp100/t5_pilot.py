import json,random,hashlib,time,pathlib,torch
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
from huggingface_hub import snapshot_download
torch.set_num_threads(2);torch.manual_seed(100);random.seed(100)
revision='a98f126664317cf2e68d33234c7072fdd6b289f3'
root=pathlib.Path(snapshot_download('visheratin/t5-efficient-tiny-grammar-correction',revision=revision,allow_patterns=['config.json','generation_config.json','pytorch_model.bin','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json','spiece.model','README.md']))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(root/'tokenizer.json')=='d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335'
print('CP100_BASE',json.dumps({p.name:sha(p) for p in root.iterdir() if p.is_file()}),flush=True)
tok=AutoTokenizer.from_pretrained(root,local_files_only=True)
model=AutoModelForSeq2SeqLM.from_pretrained(root,local_files_only=True)
print('CP100_PARAMS',sum(p.numel() for p in model.parameters()),flush=True)
def pairs(nouns,places):
 out=[]
 for noun in nouns:
  for place in places:
   correct=[f'The {noun} works in {place}.',f'The {noun} did not work in {place}.',f'The {noun} has arrived in {place}.',f'The {noun} is ready in {place}.']
   wrong=[f'The {noun} work in {place}.',f'The {noun} did not worked in {place}.',f'The {noun} have arrived in {place}.',f'The {noun} are ready in {place}.']
   out.extend(zip(wrong,correct));out.extend((s,s) for s in correct)
 return out
train=pairs(['teacher','engineer','driver','student','doctor','technician'],['London','Paris','Rome','Berlin'])
test=pairs(['nurse','inspector'],['Madrid','Oslo'])
assert not ({s.lower() for row in train for s in row}&{s.lower() for row in test for s in row})
def assess(tag):
 model.eval();out=[]
 with torch.inference_mode():
  for i in range(0,len(test),8):
   rows=test[i:i+8];x=tok([s for s,_ in rows],return_tensors='pt',padding=True)
   ids=model.generate(**x,max_new_tokens=64,do_sample=False,num_beams=1)
   out.extend(tok.batch_decode(ids,skip_special_tokens=True))
 wrong=[(s,t,o) for (s,t),o in zip(test,out) if s!=t];clean=[(s,t,o) for (s,t),o in zip(test,out) if s==t]
 m=dict(tag=tag,n=len(test),error_exact=sum(o==t for s,t,o in wrong),error_n=len(wrong),clean_false_changes=sum(o!=s for s,t,o in clean),clean_n=len(clean),output_sha256=hashlib.sha256(json.dumps(out).encode()).hexdigest())
 print('CP100_PILOT_METRIC',json.dumps(m),flush=True)
 return m
before=assess('baseline');optimizer=torch.optim.AdamW(model.parameters(),lr=2e-4)
rng=random.Random(100);model.train();start=time.monotonic();losses=[]
for i in range(80):
 rows=rng.sample(train,8);x=tok([s for s,_ in rows],return_tensors='pt',padding=True);y=tok(text_target=[t for _,t in rows],return_tensors='pt',padding=True)['input_ids'];y[y==tok.pad_token_id]=-100
 optimizer.zero_grad();loss=model(**x,labels=y).loss;assert torch.isfinite(loss);loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.0);optimizer.step();losses.append(float(loss.detach()))
 if (i+1)%10==0:print('CP100_PILOT_LOSS',i+1,losses[-1],flush=True)
after=assess('candidate')
dest=pathlib.Path('cp100-pilot-model');model.save_pretrained(dest,safe_serialization=True);tok.save_pretrained(dest)
print('CP100_PILOT_RESULT',json.dumps(dict(steps=80,train_n=len(train),test_n=len(test),elapsed=time.monotonic()-start,before=before,after=after,files={p.name:sha(p) for p in dest.iterdir() if p.is_file()},scope='synthetic diagnostic only; no external or semantic qualification; ephemeral weights; no promotion')),flush=True)
