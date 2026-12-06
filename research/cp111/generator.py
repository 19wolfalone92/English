"""CP111 changed hypothesis: broader grammar families, rank8 LoRA, fixed CP110 diagnostic."""
import pathlib,sys,random,json,time,resource,base64
import torch
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
from peft import get_peft_model,LoraConfig,TaskType
from data import regression,splits,selected64,log,sha,digest
P=pathlib.Path
sys.path.insert(0,'research/cp109');sys.path.insert(0,'research/cp110')
from governor import Governor,Experiment
from generator_eval import evaluate
def main():
 torch.set_num_threads(2);torch.manual_seed(112);rng=random.Random(112)
 assert not torch.cuda.is_available()
 rows=regression();ds,manifest=splits(rows);selected=selected64(rows)
 # Only inflectional grammar families: avoid semantic-changing minimal pairs.
 allowed=('regular_plural_subject_verb_agreement','irregular_plural_subject_verb_agreement','distractor_agreement_','irregular_past_participle_verbs')
 tr=[r for r in ds['TRAIN'] if r['family_id'].startswith(allowed)]
 assert len(tr)>=96
 train=[(r['source_sentence'],r['reference_correction']) for r in tr]+[(r['reference_correction'],r['reference_correction']) for r in tr]
 root=P('cp111-generator');root.mkdir(exist_ok=True)
 cfg=dict(seed=112,rank=8,alpha=16,lr=.0001,steps=120,batch=8,clean_weight=1,train_rows=len(train),family_ids=sorted({r['family_id'] for r in tr}),label_scope='weak inflectional minimal pairs; semantic fidelity unverified',source='BLiMP CC BY 4.0')
 log('GEN_DATA',dict(config=cfg,train_sha256=digest(train),splits=manifest['digests']))
 gov=Governor(root/'governor.sqlite',approved_gpus=[],gpu_seconds_budget=0)
 exp=Experiment('cp111-t5-blimp-r8-001','t5','CP110','new inflectional families and reduced LR/rank8 improve candidate recall',digest(cfg),digest(train),sha('research/cp110/generator_eval.py'),112,0,1000,'CP110 exact stored 64-row base inference')
 ad,why=gov.admit(exp,independent_evaluator=True);assert ad and why=='ADMITTED'
 log('GEN_GOVERNOR_ADMISSION',dict(id=exp.id,reason=why,slots=ad['slots']))
 try:
  p=P(snapshot_download('visheratin/t5-efficient-tiny-grammar-correction',revision='a98f126664317cf2e68d33234c7072fdd6b289f3',allow_patterns=['config.json','generation_config.json','pytorch_model.bin','tokenizer.json','tokenizer_config.json','special_tokens_map.json','spiece.model']))
  assert sha(p/'pytorch_model.bin')=='90ddeb20517df53f91ecda2a310465ebdf2eef5e6115d4dad5602c35b8c941e8'
  assert sha(p/'tokenizer.json')=='d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335'
  tok=AutoTokenizer.from_pretrained(p,local_files_only=True)
  m=get_peft_model(AutoModelForSeq2SeqLM.from_pretrained(p,local_files_only=True),LoraConfig(task_type=TaskType.SEQ_2_SEQ_LM,r=8,lora_alpha=16,lora_dropout=0.,target_modules=['q','v'],bias='none'))
  opt=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=cfg['lr'])
  m.train();st=time.perf_counter()
  for i in range(cfg['steps']):
   b=rng.choices(train,k=8);x=tok([s for s,t in b],padding=True,return_tensors='pt');y=tok(text_target=[t for s,t in b],padding=True,return_tensors='pt')['input_ids'];y[y==tok.pad_token_id]=-100
   opt.zero_grad(set_to_none=True);loss=m(**x,labels=y).loss;assert torch.isfinite(loss);loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.);opt.step()
   if (i+1)%20==0:log('GEN_TRAIN',dict(step=i+1,loss=float(loss.detach()),elapsed=time.perf_counter()-st))
  m.save_pretrained(root/'adapter',safe_serialization=True)
  for path in sorted((root/'adapter').glob('*')):
   if path.name not in ('adapter_config.json','adapter_model.safetensors'):continue
   b=base64.b64encode(path.read_bytes()).decode();parts=[b[i:i+20000] for i in range(0,len(b),20000)]
   for i,x in enumerate(parts):log('GEN_WEIGHT_CHUNK',dict(name=path.name,part=i,n=len(parts),data=x,sha256=sha(path)))
   log('GEN_WEIGHT',dict(name=path.name,bytes=path.stat().st_size,sha256=sha(path)))
  saved=json.loads(P('research/cp110/evidence/generator.json').read_text())['tags']['CP110_GENERATOR_ROW']
  bas={}
  for r in saved:
   for k,v in r['variants'].items():
    if k.startswith('base_'):bas.setdefault(r['id'],{})[k]=v
  assert set(bas)=={r['id'] for r in selected} and all(len(v)==3 for v in bas.values())
  m.eval();pred=[]
  for r in selected:
   s=r['source'];rid=r['id'];vs=dict(bas[rid]);x=tok(s,return_tensors='pt')
   for name,c in [('adapted_greedy',dict(num_beams=1,num_return_sequences=1)),('adapted_beam4',dict(num_beams=4,num_return_sequences=4,early_stopping=True))]:
    st=time.perf_counter();out=[]
    if 2<=x['input_ids'].shape[1]<=256 and x['input_ids'][0,-1]==1 and all(3<=v<32000 for v in x['input_ids'][0,:-1].tolist()):
     with torch.inference_mode():z=m.generate(**x,do_sample=False,max_new_tokens=128,**c)
     for y in z.tolist():
      if not y or y[0]!=0 or 1 not in y[1:]:continue
      e=y.index(1,1)
      if any(not 3<=v<32000 for v in y[1:e]) or any(v!=0 for v in y[e+1:]):continue
      a=tok.decode(y[1:e],skip_special_tokens=True).strip()
      if a:out.append(a)
    vs[name]=dict(pool=list(dict.fromkeys(out)) or [s],seconds=time.perf_counter()-st,error=None if out else 'no valid EOS or unsupported input')
   pred.append(dict(id=rid,variants=vs));log('GEN_ROW',pred[-1])
  def write(p,rs):P(p).write_text(''.join(json.dumps(r,sort_keys=True,ensure_ascii=False)+'\n' for r in rs))
  write(root/'rows.jsonl',selected);write(root/'pred.jsonl',pred)
  out=evaluate(root/'rows.jsonl',root/'pred.jsonl','cweb',root/'result.json')
  reasons=[]
  for c,v in out.items():
   a=v['base_greedy']['top'];b=v['adapted_greedy']['top']
   if b['f05']<a['f05'] or b['recall']<.35 or b['precision'] is None or b['precision']<.60 or b['f05']<.45 or v['adapted_greedy']['clean_false_rate'] is None or v['adapted_greedy']['clean_false_rate']>.02:reasons.append(c+': fixed gates not met')
  status='DISCARDED' if reasons else 'EVALUATION_PENDING'
  receipt=dict(decision=status,reasons=reasons,scope='disclosed regression; stored base results; no independent semantic/teacher exam',results=out,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,adapter_sha256=sha(root/'adapter/adapter_model.safetensors'),train_digest=digest(train))
  (root/'receipt.json').write_text(json.dumps(receipt,sort_keys=True));log('GEN_RESULT',receipt)
  assert gov.finish(exp.id,ad['token'],status=status,evidence_sha256=sha(root/'receipt.json'));log('GEN_GOVERNOR_FINAL',dict(id=exp.id,status=status,sha256=sha(root/'receipt.json')))
 except BaseException as e:
  gov.finish(exp.id,ad['token'],status='FAILED',evidence_sha256=digest([type(e).__name__,str(e)]));raise
if __name__=='__main__':main()
