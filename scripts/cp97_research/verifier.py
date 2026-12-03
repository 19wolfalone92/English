import os,json,pathlib,time,statistics,resource,hashlib,collections
import numpy as np
import torch
from transformers import AutoConfig,AutoTokenizer,AutoModelForSequenceClassification
from huggingface_hub import model_info,snapshot_download
from scipy.optimize import minimize_scalar
from scipy.special import expit
from pathlib import Path
ID='textattack/distilbert-base-uncased-CoLA'
REV='a4987947954e3b9717c81605155d423c7b9be0a5'
info=model_info(ID,revision=REV,files_metadata=True)
assert info.sha==REV
names=['config.json','vocab.txt','tokenizer_config.json','special_tokens_map.json','pytorch_model.bin']
root=Path(snapshot_download(ID,revision=REV,allow_patterns=names))
manifest={}
for n in names:
    p=root/n
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    a=next(x for x in info.siblings if x.rfilename==n)
    assert p.stat().st_size==a.size
    if a.lfs:assert h==a.lfs.sha256
    manifest[n]={'sha256':h,'bytes':a.size}
print('CP97_VERIFIER_IDENTITY '+json.dumps(dict(repo=ID,revision=REV,files=manifest,license=str(getattr(info.card_data,'license',None)),torch=torch.__version__)))
torch.set_num_threads(2);torch.set_num_interop_threads(1)
cfg=AutoConfig.from_pretrained(root,trust_remote_code=False,local_files_only=True)
assert cfg.model_type=='distilbert' and cfg.num_labels==2
tok=AutoTokenizer.from_pretrained(root,trust_remote_code=False,local_files_only=True)
model=AutoModelForSequenceClassification.from_config(cfg,trust_remote_code=False)
# Never load arbitrary Python objects from the original .bin file.
state=torch.load(root/'pytorch_model.bin',map_location='cpu',weights_only=True)
missing,extra=model.load_state_dict(state,strict=False)
assert not missing and all(x.endswith('position_ids') for x in extra),(missing,extra)
del state
model.eval()
print('CP97_VERIFIER_CONFIG '+json.dumps(dict(labels=cfg.id2label,parameters=sum(p.numel() for p in model.parameters()))))
def score(texts):
    out=[];times=[]
    with torch.inference_mode():
        for i in range(0,len(texts),16):
            t=time.perf_counter();batch=tok(texts[i:i+16],padding=True,truncation=False,return_tensors='pt')
            assert batch['input_ids'].shape[1]<=512
            logits=model(**batch).logits.cpu().numpy()
            assert np.isfinite(logits).all()
            out.extend((logits[:,1]-logits[:,0]).astype(float).tolist());times.append((time.perf_counter()-t)*1000/len(logits))
    return np.array(out),times
rows=json.loads(Path('selection.json').read_text())
scores,times=score([r[k] for r in rows for k in ['good','bad']])
# CoLA label 1 = acceptable, 0 = unacceptable. Temperature trained only on calibration families.
y=np.tile([1,0],len(rows))
split=np.repeat([r['split'] for r in rows],2)
cal=split=='calibration'
def nll(t):
    return float(np.mean(np.logaddexp(0,scores[cal]/t)-y[cal]*scores[cal]/t))
T=float(minimize_scalar(nll,bounds=(.1,10),method='bounded').x)
p=expit(scores/T)
def metrics(mask):
    a=p[mask];b=y[mask];correct=(a>=.5)==b;bins=[];ece=0
    for lo,hi in zip(np.arange(0,1,.1),np.arange(.1,1.1,.1)):
        m=(a>=lo)&((a<hi) if hi<.99999 else (a<=1))
        if m.any():
            d=abs(a[m].mean()-b[m].mean());ece+=m.mean()*d
            bins.append(dict(lo=float(lo),hi=float(hi),n=int(m.sum()),confidence=float(a[m].mean()),observed=float(b[m].mean())))
    rc=[]
    for threshold in [.5,.75,.9,.95,.99]:
        m=np.maximum(a,1-a)>=threshold
        rc.append(dict(threshold=threshold,coverage=float(m.mean()),risk=float(1-correct[m].mean()) if m.any() else None,n=int(m.sum())))
    tp=int(((a>=.5)&(b==1)).sum());fp=int(((a>=.5)&(b==0)).sum());fn=int(((a<.5)&(b==1)).sum())
    return dict(n=len(a),accuracy=float(correct.mean()),brier=float(np.mean((a-b)**2)),ece=float(ece),precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn),f05=1.25*tp/(1.25*tp+.25*fn+fp) if tp+fp+fn else 0,reliability=bins,risk_coverage=rc)
for sp in ['development','calibration','validation','heldout']:
    ids=[i for i,r in enumerate(rows) if r['split']==sp]
    print('CP97_VERIFIER_METRICS '+json.dumps(dict(split=sp,temperature=T,pair_accuracy=float(np.mean([scores[2*i]>scores[2*i+1] for i in ids])),families=len({rows[i]['family'] for i in ids}),**metrics(split==sp))))
for i,r in enumerate(rows):
    print('CP97_VERIFIER_PAIR '+json.dumps(dict(split=r['split'],family=r['family'],index=r['index'],good_logit=float(scores[2*i]),bad_logit=float(scores[2*i+1]),good_p=float(p[2*i]),bad_p=float(p[2*i+1]))))
# JFLEG is development only. No grammatical or semantic ground truth inferred from reference matching.
src=Path('jfleg-external/test/test.src').read_text().splitlines()
old=[json.loads(l) for l in Path('docs/recovery/cp96/t5.jsonl').read_text().splitlines()]
assert len(src)==len(old)==747
from nltk.tokenize import TreebankWordDetokenizer,TreebankWordTokenizer
dt=TreebankWordDetokenizer();wt=TreebankWordTokenizer()
ids=[i for i,r in enumerate(old) if r['output'] is not None]
a,ta=score([s for i in ids for s in [dt.detokenize(src[i].split()),old[i]['output']]])
refs=[Path(f'jfleg-external/test/test.ref{j}').read_text().splitlines() for j in range(4)]
def norm(s):return ' '.join(wt.tokenize(dt.detokenize(s.split()))).casefold()
for j,i in enumerate(ids):
    ref={norm(r[i]) for r in refs}
    print('CP97_JFLEG_VERIFY '+json.dumps(dict(index=i,original_logit=float(a[2*j]),candidate_logit=float(a[2*j+1]),original_reference_match=norm(src[i]) in ref,candidate_reference_match=norm(old[i]['output']) in ref,changed=norm(src[i])!=norm(old[i]['output']))))
print('CP97_VERIFIER_RESOURCES '+json.dumps(dict(batch_per_sentence_ms_median=statistics.median(times+ta),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,scope='host FP32 classification, not Android or semantic verifier; BLiMP split by template family, 2 heldout families not independent learner exam; no CP95 activation')))
