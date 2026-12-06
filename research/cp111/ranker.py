"""CP111 bounded CPU ranking-head experiment, no release candidate."""
import os,sys,pathlib,time,random,json,base64,resource
import torch
from torch import nn
from torch.nn import functional as F
from transformers import AutoTokenizer,AutoModelForMaskedLM
from huggingface_hub import snapshot_download
from safetensors.torch import save_file
from data import regression,splits,pool,selected64,log,sha,digest
from scorer import official
P=pathlib.Path
sys.path.insert(0,'research/cp109')
from governor import Governor,Experiment
SEED=111
REV='e202cd790ed869c2af754c3ce19de62ccb3d5f26'
ID='google/bert_uncased_L-4_H-256_A-4'
EXPECTED={'config.json':'61716a972c73e9cc1d6f1165e27e577c1f4012a3cc480e431f427a78d5071ece','pytorch_model.bin':'01671831dfec6818302153919efbfd6ee4ad91dd9fba7f3649bdd6cb7b0f16e4','vocab.txt':'07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3'}
def main():
 torch.manual_seed(SEED);random.seed(SEED);torch.set_num_threads(2)
 assert not torch.cuda.is_available()
 rows=regression();ds,manifest=splits(rows)
 root=P('cp111-ranker');root.mkdir(exist_ok=True)
 log('DATA',manifest);(root/'data.json').write_text(json.dumps(manifest,sort_keys=True))
 cfg=dict(seed=SEED,model=ID,revision=REV,weights=EXPECTED,lr=.003,epochs=8,hidden=64,loss='pairwise softplus',features='frozen BERT CLS source/candidate cross-encoding; no candidate-position input',calibration=[0,.1,.25,.5,1,2,4],scope='weak grammaticality only; no human final')
 gov=Governor(root/'governor.sqlite',approved_gpus=[],gpu_seconds_budget=0)
 exp=Experiment('cp111-bert-pairwise-head-001','bert','CP110', 'learn candidate preference on non-CP104 families without veto collapse',digest(cfg),digest(manifest),sha('research/cp111/scorer.py'),SEED,0,1200,'CP105 MLM and stored CP104 greedy/beam')
 ad,why=gov.admit(exp,independent_evaluator=True);assert ad and why=='ADMITTED'
 log('GOVERNOR_ADMISSION',dict(id=exp.id,reason=why,slots=ad['slots']))
 try:
  modelpath=P(snapshot_download(ID,revision=REV,allow_patterns=list(EXPECTED)+['tokenizer_config.json','tokenizer.json','special_tokens_map.json']))
  assert modelpath.name==REV and all(sha(modelpath/k)==v for k,v in EXPECTED.items())
  tok=AutoTokenizer.from_pretrained(modelpath,local_files_only=True)
  model,loading=AutoModelForMaskedLM.from_pretrained(modelpath,local_files_only=True,output_loading_info=True)
  model.eval();assert sum(p.numel() for p in model.parameters())==11201594
  assert not loading['missing_keys'] and not loading['mismatched_keys'] and not loading['error_msgs']
  log('BERT',dict(parameters=sum(p.numel() for p in model.parameters()),files=EXPECTED,loading=loading,torch=torch.__version__))
  for p in model.parameters():p.requires_grad_(False)
  def embed(items):
   vals=[]
   for i in range(0,len(items),32):
    b=items[i:i+32];x=tok([s for s,c in b],[c for s,c in b],padding=True,truncation=True,max_length=256,return_tensors='pt')
    with torch.no_grad():vals.append(model.bert(**x).last_hidden_state[:,0].detach())
   return torch.cat(vals)
  def inputs(rs):
   return [(s,c) for r in rs for s in (r['source_sentence'],r['reference_correction']) for c in (r['reference_correction'],r['source_sentence'])]
  head=nn.Sequential(nn.Linear(256,64),nn.GELU(),nn.Linear(64,1))
  xt=embed(inputs(ds['TRAIN'])).reshape(-1,2,256)
  xd=embed(inputs(ds['DEVELOPMENT'])).reshape(-1,2,256)
  xc=embed(inputs(ds['CALIBRATION'])).reshape(-1,2,256)
  opt=torch.optim.AdamW(head.parameters(),lr=cfg['lr'],weight_decay=.01)
  def acc(x):
   with torch.no_grad():
    z=head(x).squeeze(-1);return float((z[:,0]>z[:,1]).float().mean())
  best=None;best_a=-1;initial=acc(xd);start=time.perf_counter()
  for epoch in range(cfg['epochs']):
   head.train();ls=[]
   for idx in torch.randperm(len(xt)).split(64):
    z=head(xt[idx]).squeeze(-1);loss=F.softplus(z[:,1]-z[:,0]).mean()
    assert torch.isfinite(loss);opt.zero_grad();loss.backward();opt.step();ls.append(float(loss.detach()))
   head.eval();v=acc(xd);log('TRAIN',dict(epoch=epoch+1,loss=sum(ls)/len(ls),development_pair_accuracy=v))
   if v>best_a:best_a=v;best={k:v.detach().clone() for k,v in head.state_dict().items()}
  head.load_state_dict(best);head.eval()
  with torch.no_grad():z=head(xc).squeeze(-1);delta=(z[:,0]-z[:,1]).tolist()
  # Each original minimal pair contributes one erroneous and one clean source.
  needed=delta[0::2];clean=[-x for x in delta[1::2]]
  grid=[]
  for t in cfg['calibration']:
   tp=sum(x>t for x in needed);fp=sum(x>t for x in clean);fn=len(needed)-tp
   p=tp/(tp+fp) if tp+fp else None;r=tp/len(needed);f=1.25*tp/(1.25*tp+fp+.25*fn)
   grid.append(dict(threshold=t,tp=tp,fp=fp,fn=fn,precision=p,recall=r,f05=f,clean_false_rate=fp/len(clean)))
  eligible=[x for x in grid if x['precision'] is not None and x['precision']>=.6 and x['recall']>=.35 and x['f05']>=.45 and x['clean_false_rate']<=.02]
  threshold=max(eligible,key=lambda x:x['f05'])['threshold'] if eligible else None
  log('CALIBRATION',dict(grid=grid,threshold=threshold,scope='weak grammar labels; semantic gate not evaluated'))
  path=root/'head.safetensors';save_file({k:v.contiguous() for k,v in best.items()},str(path))
  b64=base64.b64encode(path.read_bytes()).decode();parts=[b64[i:i+20000] for i in range(0,len(b64),20000)]
  for i,b in enumerate(parts):log('WEIGHT_CHUNK',dict(part=i,n=len(parts),data=b,sha256=sha(path)))
  log('WEIGHT',dict(bytes=path.stat().st_size,sha256=sha(path),parameters=sum(p.numel() for p in head.parameters()),training_seconds=time.perf_counter()-start,development_initial=initial,development_best=best_a,blimp_regression_accuracy=acc(embed(inputs(ds['REGRESSION_BLIMP'])).reshape(-1,2,256))))
  # New actual inference across all 922; source remains candidate.
  allpairs=[(r['source'],c) for r in rows for c in pool(r)];st=time.perf_counter()
  with torch.no_grad():scores=head(embed(allpairs)).squeeze(-1).tolist()
  rank_time=time.perf_counter()-st
  preds={'rank_unrestricted':{},'rank_calibrated':{}}
  rr={};cursor=0
  for r in rows:
   pp=pool(r);ss=scores[cursor:cursor+len(pp)];cursor+=len(pp)
   z=max(range(len(pp)),key=lambda i:ss[i]);d=ss[z]-ss[0];rid=r['id']
   preds['rank_unrestricted'][rid]=pp[z]
   preds['rank_calibrated'][rid]=pp[z] if threshold is not None and d>threshold else r['source']
   rr[rid]=dict(id=rid,candidates=pp,scores=ss,selected=pp[z],calibrated=preds['rank_calibrated'][rid],decision='ABSTAIN' if threshold is None else ('ACCEPT' if z and d>threshold else 'REJECT'),semantic=None)
  # Same 64-source pool, new CP105-style MLM scoring without context (CP104 public rows have no guaranteed context).
  def pll(s):
   x=tok(s,return_tensors='pt',truncation=False)
   ids=x['input_ids'][0]
   if len(ids)>256 or len(ids)<3:return None
   ix=torch.arange(1,len(ids)-1);sums=[]
   for q in ix.split(32):
    a=ids.repeat(len(q),1);a[torch.arange(len(q)),q]=tok.mask_token_id
    with torch.no_grad():
     z=model(input_ids=a,attention_mask=torch.ones_like(a)).logits
     lp=z[torch.arange(len(q)),q].log_softmax(-1)[torch.arange(len(q)),ids[q]]
    sums.extend(lp.tolist())
   return sum(sums)/len(sums)
  cache={};sub=selected64(rows);p64={'mlm_new':{},'rank_new':{},'greedy':{},'beam':{}}
  st=time.perf_counter()
  for r in sub:
   rid=r['id'];pp=pool(r);ls=[]
   for s in pp:
    if s not in cache:cache[s]=pll(s)
    ls.append(cache[s])
   eligible=[i for i,x in enumerate(ls) if x is not None]
   z=max(eligible,key=lambda i:ls[i]) if eligible else 0
   rr[rid]['mlm_scores']=ls;rr[rid]['mlm_selected']=pp[z]
   p64['mlm_new'][rid]=pp[z];p64['rank_new'][rid]=preds['rank_unrestricted'][rid];p64['greedy'][rid]=r['t5'];p64['beam'][rid]=max(r['beam_raw'],key=lambda x:x['logp'])['text'] if r['beam_raw'] else r['source']
  mlm_time=time.perf_counter()-st
  for r in rr.values():log('RANK_ROW',r)
  result=official(rows,preds,root/'official_full');small=official(sub,p64,root/'official_64')
  receipt=dict(config=cfg,data=manifest['digests'],weights=sha(path),rank_rows=len(rr),mlm_rows=len(sub),rank_seconds=rank_time,mlm_seconds=mlm_time,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,full=result,subset=small,threshold=threshold,release='NO GO')
  (root/'receipt.json').write_text(json.dumps(receipt,sort_keys=True));log('RESULT',receipt)
  assert gov.finish(exp.id,ad['token'],status='EVALUATION_PENDING' if threshold is not None else 'DISCARDED',evidence_sha256=sha(root/'receipt.json'))
  log('GOVERNOR_FINAL',dict(id=exp.id,sha256=sha(root/'receipt.json'),status='EVALUATION_PENDING' if threshold is not None else 'DISCARDED'))
 except BaseException as e:
  gov.finish(exp.id,ad['token'],status='FAILED',evidence_sha256=digest([type(e).__name__,str(e)]));raise
if __name__=='__main__':main()
