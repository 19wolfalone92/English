import json,csv,tarfile,hashlib,statistics,resource,time
from pathlib import Path
import numpy as np
from scipy.special import softmax
import onnxruntime as ort
from tokenizers import Tokenizer
from huggingface_hub import model_info,snapshot_download
ID='cross-encoder/nli-MiniLM2-L6-H768'
REV='b95119ce93d3e065de6214e38cd4a97b0f2f2c6d'
NAMES=['config.json','tokenizer.json','onnx/model_quint8_avx2.onnx']
info=model_info(ID,revision=REV,files_metadata=True);assert info.sha==REV
root=Path(snapshot_download(ID,revision=REV,allow_patterns=NAMES))
m={}
for n in NAMES:
    p=root/n
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    a=next(x for x in info.siblings if x.rfilename==n)
    assert a.size==p.stat().st_size
    if a.lfs:assert h==a.lfs.sha256
    m[n]=dict(bytes=a.size,sha256=h)
cfg=json.loads((root/'config.json').read_text());assert cfg['id2label']=={'0':'contradiction','1':'entailment','2':'neutral'}
print('CP97_NLI_IDENTITY '+json.dumps(dict(repo=ID,revision=REV,manifest=m,license=getattr(info.card_data,'license',None),labels=cfg['id2label'])))
tok=Tokenizer.from_file(str(root/'tokenizer.json'));tok.enable_padding(pad_id=1,pad_token='<pad>')
o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
session=ort.InferenceSession(str(root/NAMES[-1]),o,providers=['CPUExecutionProvider'])
times=[]
def score(rows):
    a=[]
    for i in range(0,len(rows),16):
        t=time.perf_counter();e=tok.encode_batch(rows[i:i+16]);assert max(len(r.ids) for r in e)<=512
        d={'input_ids':np.array([r.ids for r in e],np.int64),'attention_mask':np.array([r.attention_mask for r in e],np.int64),'token_type_ids':np.array([r.type_ids for r in e],np.int64)}
        logits=session.run(['logits'],{x.name:d[x.name] for x in session.get_inputs()})[0]
        assert logits.shape==(len(e),3) and np.isfinite(logits).all()
        a.extend(softmax(logits,axis=1).tolist());times.append((time.perf_counter()-t)*1000/len(e))
    return np.array(a)
def paired(rows):
    x=score([(u,v) for a,b in rows for u,v in [(a,b),(b,a)]])
    return [(float(min(x[2*i,1],x[2*i+1,1])),x[2*i].tolist(),x[2*i+1].tolist()) for i in range(len(rows))]
def report(name,y,s):
    y=np.array(y);s=np.array(s);pred=s>=.5
    tp=int(((y==1)&pred).sum());fp=int(((y==0)&pred).sum());fn=int(((y==1)&~pred).sum())
    thresholds=[]
    for t in [.5,.75,.9,.95,.99]:
        keep=s>=t
        thresholds.append(dict(threshold=t,accepted=int(keep.sum()),false_accept=int(((y==0)&keep).sum()),acceptance_error=float((y[keep]==0).mean()) if keep.any() else None))
    print('CP97_NLI_METRICS '+json.dumps(dict(split=name,n=len(y),positive=int(y.sum()),accuracy=float((pred==y).mean()),precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,f05=1.25*tp/(1.25*tp+.25*fn+fp) if tp+fp+fn else 0,thresholds=thresholds,scope='min bidirectional entailment score; not calibrated paraphrase or correction probability')))
from huggingface_hub import dataset_info
import pyarrow.parquet as pq
DS='google-research-datasets/paws'
DSREV='161ece9501cf0a11f3e48bd356eaa82de46d6a09'
paths={'dev':'labeled_final/validation-00000-of-00001.parquet','test':'labeled_final/test-00000-of-00001.parquet'}
di=dataset_info(DS,revision=DSREV,files_metadata=True);assert di.sha==DSREV
dr=Path(snapshot_download(DS,repo_type='dataset',revision=DSREV,allow_patterns=list(paths.values())))
datasets={}; manifest={}
for sp,n in paths.items():
    p=dr/n
    a=next(x for x in di.siblings if x.rfilename==n)
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    assert a.size==p.stat().st_size
    if a.lfs:assert h==a.lfs.sha256
    manifest[n]=dict(bytes=a.size,sha256=h)
    r=pq.read_table(p).to_pylist();assert len(r)==8000
    datasets[sp]=[r[i] for i in range(7,8000,20)]
print('CP97_PAWS_IDENTITY '+json.dumps(dict(repo=DS,revision=DSREV,manifest=manifest)))
seen={}
for sp,r in datasets.items():
    pairs=[(x['sentence1'],x['sentence2']) for x in r]
    seen[sp]={tuple(sorted(x)) for x in pairs}
    result=paired(pairs);report('PAWS-'+sp,[int(x['label']) for x in r],[z[0] for z in result])
    for x,z in zip(r,result):
        print('CP97_NLI_PAWS '+json.dumps(dict(split=sp,id=x['id'],label=int(x['label']),score=z[0],forward=z[1],backward=z[2])))
print('CP97_NLI_SPLIT_OVERLAP '+json.dumps(dict(exact_pair_overlap=len(seen['dev']&seen['test']),dev_unique=len(seen['dev']),test_unique=len(seen['test']))))
authored=[
('negation','The supervisor approved the request.','The supervisor did not approve the request.',0),
('negation','He did not open the door.','He never opened the door.',1),
('number','The school has 15 classrooms.','The school has 50 classrooms.',0),
('number','There are five students in the room.','Five students are in the room.',1),
('roles','The dog chased the cat.','The cat chased the dog.',0),
('roles','The doctor examined the patient.','The patient was examined by the doctor.',1),
('time','We arrived before lunch.','We arrived after lunch.',0),
('time','She will arrive at noon.','She will get here at twelve noon.',1),
('modality','You must stop at the crossing.','You may stop at the crossing.',0),
('modality','You have to wear a helmet.','You must wear a helmet.',1),
('entity','Anna sent the letter to Peter.','Peter sent the letter to Anna.',0),
('entity','Anna sent the letter to Peter.','The letter was sent to Peter by Anna.',1),
('tense','He worked here last year.','He works here now.',0),
('tense','Yesterday I bought a book.','I bought a book yesterday.',1),
('quantity','Some of the guests left.','All of the guests left.',0),
('quantity','Every guest left.','All of the guests left.',1),
('condition','We will leave if it rains.','We will leave unless it rains.',0),
('condition','If it rains, we will leave.','We will leave if it rains.',1),
('location','The keys are under the table.','The keys are on the table.',0),
('location','The keys are beneath the table.','The keys are under the table.',1),
('comparison','The red box is heavier than the blue box.','The blue box is heavier than the red box.',0),
('comparison','The red box is heavier than the blue box.','The blue box is lighter than the red box.',1),
('scope','I only saw John.','Only I saw John.',0),
('scope','Nobody answered the phone.','No one answered the phone.',1)]
r=paired([(a,b) for _,a,b,_ in authored]);report('authored',[x[3] for x in authored],[x[0] for x in r])
for i,(x,z) in enumerate(zip(authored,r)):print('CP97_NLI_AUTHORED '+json.dumps(dict(index=i,family=x[0],label=x[3],source=x[1],candidate=x[2],score=z[0],forward=z[1],backward=z[2])))
src=Path('jfleg-external/test/test.src').read_text().splitlines()
old=[json.loads(l) for l in Path('docs/recovery/cp96/t5.jsonl').read_text().splitlines()]
grammar={x['index']:x for x in map(json.loads,Path('docs/recovery/cp97/cp97_jfleg_verify.jsonl').read_text().splitlines())}
from nltk.tokenize import TreebankWordDetokenizer
dt=TreebankWordDetokenizer()
ids=[i for i in range(747) if i in grammar and grammar[i]['changed']]
r=paired([(dt.detokenize(src[i].split()),old[i]['output']) for i in ids])
combined=[]
for i,z in zip(ids,r):
    g=grammar[i];accepted=g['candidate_logit']>0 and g['candidate_logit']>g['original_logit'] and z[0]>=.9
    row=dict(index=i,score=z[0],forward=z[1],backward=z[2],grammar_logit_original=g['original_logit'],grammar_logit_candidate=g['candidate_logit'],candidate_reference_match=g['candidate_reference_match'],original_reference_match=g['original_reference_match'],accepted_development_only=accepted)
    combined.append(row);print('CP97_NLI_JFLEG '+json.dumps(row))
a=[x for x in combined if x['accepted_development_only']]
print('CP97_NLI_COMBINED '+json.dumps(dict(changed_candidates=len(combined),accepted=len(a),reference_exact_fixes=sum(not x['original_reference_match'] and x['candidate_reference_match'] for x in a),changed_original_reference_match_outside_refs=sum(x['original_reference_match'] and not x['candidate_reference_match'] for x in a),scope='development only; no independent adjudication or CP95 activation')))
print('CP97_NLI_RESOURCES '+json.dumps(dict(median_ms_per_direction=statistics.median(times),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
