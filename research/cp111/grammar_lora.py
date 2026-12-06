"""CP111 hypothesis 2: adapt BERT attention for grammar scoring, not semantic acceptance."""
import sys,pathlib,random,time,base64,json,re,resource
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
from ranker import ID,REV,EXPECTED
class LoRALinear(nn.Module):
 def __init__(self,base,rank=8):
  super().__init__();self.base=base;self.a=nn.Linear(base.in_features,rank,bias=False);self.b=nn.Linear(rank,base.out_features,bias=False)
  nn.init.normal_(self.a.weight,std=.02);nn.init.zeros_(self.b.weight);self.scale=2
 def forward(self,x):return self.base(x)+self.scale*self.b(self.a(x))
class Grammar(nn.Module):
 def __init__(self,base):
  super().__init__();self.encoder=base.bert
  for p in self.encoder.parameters():p.requires_grad_(False)
  for layer in self.encoder.encoder.layer[-2:]:
   for k in ('query','value'):setattr(layer.attention.self,k,LoRALinear(getattr(layer.attention.self,k)))
  self.head=nn.Sequential(nn.Linear(512,64),nn.GELU(),nn.Linear(64,1))
 def forward(self,**x):
  h=self.encoder(**x).last_hidden_state;mask=x['attention_mask'].unsqueeze(-1)
  avg=(h*mask).sum(1)/mask.sum(1).clamp(min=1)
  return self.head(torch.cat([h[:,0],avg],dim=-1)).squeeze(-1)
def main():
 seed=113;torch.manual_seed(seed);random.seed(seed);torch.set_num_threads(2)
 assert not torch.cuda.is_available()
 rows=regression();ds,manifest=splits(rows)
 root=P('cp111-grammar-lora');root.mkdir(exist_ok=True)
 cfg=dict(model=ID,revision=REV,weights=EXPECTED,seed=seed,rank=8,layers='last 2 q,v',epochs=3,batch_pairs=16,lr=.0005,objective='softplus pairwise + 0.5 BCE grammar',calibration=[0,.1,.25,.5,1,2,4,6,8],labels='BLiMP grammaticality only; source-aware semantic judgments unavailable')
 gov=Governor(root/'governor.sqlite',approved_gpus=[],gpu_seconds_budget=0)
 exp=Experiment('cp111-bert-grammar-lora-002','bert','CP111 frozen CLS head','adapt attention and separate grammaticality from semantics',digest(cfg),digest(manifest),sha('research/cp111/scorer.py'),seed,0,1200,'CP111 frozen ranker and CP105 original MLM')
 ad,why=gov.admit(exp,independent_evaluator=True);assert ad and why=='ADMITTED'
 log('GRAM_GOVERNOR_ADMISSION',dict(id=exp.id,reason=why,slots=ad['slots']))
 try:
  p=P(snapshot_download(ID,revision=REV,allow_patterns=list(EXPECTED)+['tokenizer_config.json','tokenizer.json','special_tokens_map.json']))
  assert p.name==REV and all(sha(p/k)==v for k,v in EXPECTED.items())
  tok=AutoTokenizer.from_pretrained(p,local_files_only=True)
  base=AutoModelForMaskedLM.from_pretrained(p,local_files_only=True)
  assert sum(p.numel() for p in base.parameters())==11201594
  m=Grammar(base);params=[v for v in m.parameters() if v.requires_grad]
  opt=torch.optim.AdamW(params,lr=cfg['lr'],weight_decay=.01)
  def score(strings):
   x=tok(strings,padding=True,truncation=True,max_length=256,return_tensors='pt')
   return m(**x)
  def pairs(rs):
   return [s for r in rs for s in (r['reference_correction'],r['source_sentence'])]
  def eval_pairs(rs):
   m.eval();vs=[]
   with torch.no_grad():
    ss=pairs(rs)
    for i in range(0,len(ss),64):vs.extend(score(ss[i:i+64]).tolist())
   return torch.tensor(vs).reshape(-1,2)
  def acc(z):return float((z[:,0]>z[:,1]).float().mean())
  best=None;best_a=-1;initial=acc(eval_pairs(ds['DEVELOPMENT']));start=time.perf_counter()
  for ep in range(cfg['epochs']):
   m.train();losses=[]
   for ix in torch.randperm(len(ds['TRAIN'])).split(cfg['batch_pairs']):
    batch=[ds['TRAIN'][int(i)] for i in ix];z=score(pairs(batch)).reshape(-1,2)
    labels=torch.tensor([1.,0.]).expand_as(z)
    loss=F.softplus(z[:,1]-z[:,0]).mean()+.5*F.binary_cross_entropy_with_logits(z,labels)
    assert torch.isfinite(loss);opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(params,1.);opt.step();losses.append(float(loss.detach()))
   a=acc(eval_pairs(ds['DEVELOPMENT']));log('GRAM_TRAIN',dict(epoch=ep+1,loss=sum(losses)/len(losses),development_pair_accuracy=a,elapsed=time.perf_counter()-start))
   if a>best_a:best_a=a;best={k:v.detach().clone() for k,v in m.named_parameters() if v.requires_grad}
  with torch.no_grad():
   for k,v in m.named_parameters():
    if k in best:v.copy_(best[k])
  z=eval_pairs(ds['CALIBRATION']);d=(z[:,0]-z[:,1]).tolist();grid=[]
  for t in cfg['calibration']:
   tp=sum(x>t for x in d);fp=sum(-x>t for x in d);fn=len(d)-tp
   prec=tp/(tp+fp) if tp+fp else None;rec=tp/len(d);f=1.25*tp/(1.25*tp+fp+.25*fn)
   grid.append(dict(threshold=t,tp=tp,fp=fp,fn=fn,precision=prec,recall=rec,f05=f,clean_false_rate=fp/len(d)))
  eligible=[x for x in grid if x['precision'] is not None and x['precision']>=.6 and x['recall']>=.35 and x['f05']>=.45 and x['clean_false_rate']<=.02]
  threshold=max(eligible,key=lambda x:x['f05'])['threshold'] if eligible else None
  log('GRAM_CALIBRATION',dict(grid=grid,threshold=threshold,scope='weak grammar only; clean negative known bad, not arbitrary grammatical paraphrase'))
  path=root/'grammar_lora.safetensors';save_file({k:v.contiguous() for k,v in best.items()},str(path))
  b64=base64.b64encode(path.read_bytes()).decode();parts=[b64[i:i+20000] for i in range(0,len(b64),20000)]
  for i,b in enumerate(parts):log('GRAM_WEIGHT_CHUNK',dict(part=i,n=len(parts),data=b,sha256=sha(path)))
  reg=acc(eval_pairs(ds['REGRESSION_BLIMP']))
  length_baseline=sum(len(r['reference_correction'])>len(r['source_sentence']) for r in ds['DEVELOPMENT'])/len(ds['DEVELOPMENT'])
  log('GRAM_WEIGHT',dict(bytes=path.stat().st_size,sha256=sha(path),parameters=sum(p.numel() for p in params),development_initial=initial,development_best=best_a,blimp_regression_accuracy=reg,length_only_longer_accuracy=length_baseline,training_seconds=time.perf_counter()-start,config=cfg,data=manifest['digests']))
  alltexts=list(dict.fromkeys(c for r in rows for c in pool(r)));st=time.perf_counter();sc={};m.eval()
  with torch.no_grad():
   for i in range(0,len(alltexts),32):
    b=alltexts[i:i+32];sc.update(zip(b,score(b).tolist()))
  pred={'grammar_unrestricted':{},'grammar_calibrated':{}}
  risk=dict(changed=0,numeric_changed=0,negation_changed=0,modal_changed=0)
  def anchors(t):
   return (re.findall(r'\b\d+(?:[.,]\d+)?\b',t),re.findall(r"\b(?:not|never|no|cannot|\w+n't)\b",t.casefold()),re.findall(r'\b(?:can|could|may|might|must|shall|should|will|would)\b',t.casefold()))
  for r in rows:
   pp=pool(r);ss=[sc[x] for x in pp];s=r['source'];rid=r['id']
   # deterministic content-based tie policy; independent of candidate order
   def choose(p):return max(p,key=lambda c:(sc[c],c==s,c))
   z=choose(pp);assert z==choose(list(reversed(pp)))
   accepted=z!=s and threshold is not None and sc[z]-sc[s]>threshold
   pred['grammar_unrestricted'][rid]=z;pred['grammar_calibrated'][rid]=z if accepted else s
   if z!=s:
    risk['changed']+=1
    a,b=anchors(s),anchors(z)
    for j,k in enumerate(('numeric_changed','negation_changed','modal_changed')):risk[k]+=int(a[j]!=b[j])
   log('GRAM_ROW',dict(id=rid,candidates=pp,scores=ss,selected=z,calibrated=pred['grammar_calibrated'][rid],semantic=None,decision='ABSTAIN' if threshold is None else ('ACCEPT' if accepted else 'REJECT')))
  elapsed=time.perf_counter()-st
  result=official(rows,pred,root/'official')
  receipt=dict(weights=sha(path),rank_rows=len(rows),candidate_texts=len(alltexts),inference_seconds=elapsed,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,threshold=threshold,official=result,anchor_diagnostics=risk,semantic='UNVERIFIED; anchor changes are flags, not independent gold',release='NO GO')
  (root/'receipt.json').write_text(json.dumps(receipt,sort_keys=True));log('GRAM_RESULT',receipt)
  status='EVALUATION_PENDING' if threshold is not None else 'DISCARDED'
  assert gov.finish(exp.id,ad['token'],status=status,evidence_sha256=sha(root/'receipt.json'));log('GRAM_GOVERNOR_FINAL',dict(id=exp.id,status=status,sha256=sha(root/'receipt.json')))
 except BaseException as e:
  gov.finish(exp.id,ad['token'],status='FAILED',evidence_sha256=digest([type(e).__name__,str(e)]));raise
if __name__=='__main__':main()
