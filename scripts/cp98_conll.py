import json,pathlib,time,statistics,collections,hashlib,tarfile,subprocess
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from nltk.tokenize import TreebankWordTokenizer,TreebankWordDetokenizer
from pathlib import Path
archive=Path('conll14st-test-data.tar.gz')
with tarfile.open(archive,'r:gz') as tar:
    m=[x for x in tar.getmembers() if x.isfile() and x.name.endswith('/noalt/official-2014.combined.m2')]
    assert len(m)==1 and 0<m[0].size<8*1024*1024
    gold=tar.extractfile(m[0]).read()
Path('cp98-gold.m2').write_bytes(gold)
src=[s[2:] for s in gold.decode('utf-8').splitlines() if s.startswith('S ')]
assert len(src)==1312
tb=TreebankWordTokenizer();detok=TreebankWordDetokenizer()
raw=[detok.detokenize(s.split()) for s in src]
print('CP98_CONLL_IDENTITY '+json.dumps(dict(archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),m2_sha256=hashlib.sha256(gold).hexdigest(),n=len(src),member=m[0].name,source_roundtrip_equal=sum(' '.join(tb.tokenize(r))==s for r,s in zip(raw,src)),source='official NUS test archive',scope='frozen pre-run protocol; no tuning on this test')))
tok=Tokenizer.from_file('model/tokenizer.json')
spec=json.loads(Path('model/tokenizer.json').read_text())
special={x['id'] for x in spec.get('added_tokens',[]) if x.get('special')}
vocab=tok.get_vocab(); ids_by_id={v:k for k,v in vocab.items()}
allowed=np.array([i==1 or (i>=3 and i in ids_by_id and i not in special) for i in range(32128)])
assert allowed[1] and not allowed[0] and not allowed[2]
print('CP97_T5_META',json.dumps(dict(model_type=spec['model']['type'],unk=spec['model'].get('unk_id'),size=len(vocab),special=sorted(special),valid_output_ids=int(allowed.sum()),decoder_width=32128,token0=tok.id_to_token(0),token1=tok.id_to_token(1),token2=tok.id_to_token(2))))
o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
enc=ort.InferenceSession('model/encoder_model_quant.onnx',o,providers=['CPUExecutionProvider']);dec=ort.InferenceSession('model/init_decoder_quant.onnx',o,providers=['CPUExecutionProvider'])
def run(s,mode):
    t=time.perf_counter();trace=[];events=[];out=None;err=None
    ids=tok.encode(s).ids
    try:
        assert 2<=len(ids)<=256 and ids[-1]==1 and all(0<=i<32128 for i in ids)
        a=np.array([ids],dtype=np.int64);m=np.ones_like(a)
        h=enc.run(['hidden_states'],{'input_ids':a,'attention_mask':m})[0];p=[0]
        for step in range(128):
            v=dec.run(['logits'],{'input_ids':np.array([p],dtype=np.int64),'encoder_attention_mask':m,'encoder_hidden_states':h})[0][0,-1]
            assert v.shape==(32128,) and np.isfinite(v).all()
            raw=int(np.argmax(v));n=raw
            # Preserve the old greedy decision unless it cannot be emitted. Experimental alternative, not a correct answer.
            if raw!=1 and not 3<=raw<32128 or (mode=='fallback' and not allowed[raw]):
                alt=int(np.argmax(np.where(allowed,v,-np.inf)))
                events.append(dict(step=step,raw_id=raw,raw_piece=tok.id_to_token(raw),raw_logit=float(v[raw]),alternative_id=alt,alternative_piece=tok.id_to_token(alt),alternative_logit=float(v[alt]),prefix_ids=p[:]))
                if mode=='baseline':raise ValueError('unsupported generated token')
                n=alt
            trace.append(n)
            if n==1:out=tok.decode(p[1:],skip_special_tokens=True).strip();break
            p.append(n)
        if not out:raise ValueError('empty or missing EOS')
    except Exception as ex:err=type(ex).__name__+': '+str(ex)
    return dict(output=out,error=err,tokens=trace,events=events,input_ids=ids,ms=(time.perf_counter()-t)*1000)

rows=[]
for i,s in enumerate(raw):
    r=run(s,'baseline')
    rows.append(dict(index=i,source=s,original_tokenized=src[i],**r))
Path('cp98-conll-inference.json').write_text(json.dumps(rows,ensure_ascii=False))
subprocess.run(['node','scripts/cp98_gec_eval.mjs','cp98-conll-inference.json','cp98-conll-decisions.json'],check=True)
d=json.loads(Path('cp98-conll-decisions.json').read_text())
assert len(d)==len(src) and [x['index'] for x in d]==list(range(len(src)))
hyps={k:[] for k in ['unchanged','t5','rules','hybrid']}
def score_tokens(i,x):
    return src[i] if x.strip()==raw[i].strip() else ' '.join(tb.tokenize(x.replace('\n',' ').replace('\r',' ')))
for i,r in enumerate(rows):
    x=d[i]
    for k in hyps:
        hyps[k].append(score_tokens(i,x[k]))
    # Preserve hashes and statuses; do not redistribute external essay texts or hypotheses.
    print('CP98_CONLL_ROW '+json.dumps(dict(index=i,error=r['error'],input_unknown=2 in r['input_ids'],ms=r['ms'],status=x['status'],changed={k:hyps[k][-1]!=src[i] for k in hyps},output_sha256={k:hashlib.sha256(hyps[k][-1].encode()).hexdigest() for k in hyps})))
for k,v in hyps.items():
    assert len(v)==len(src) and all(v)
    Path('cp98-'+k+'.hyp').write_text(''.join(x+'\n' for x in v))
print('CP98_CONLL_INFERENCE '+json.dumps(dict(n=len(src),success=sum(r['error'] is None for r in rows),failed=sum(r['error'] is not None for r in rows),input_unknown=sum(2 in r['input_ids'] for r in rows),p50_ms=statistics.median(r['ms'] for r in rows),decisions=dict(collections.Counter(x['status'] for x in d)),changed={k:sum(a!=b for a,b in zip(v,src)) for k,v in hyps.items()},hyp_sha256={k:hashlib.sha256(Path('cp98-'+k+'.hyp').read_bytes()).hexdigest() for k in hyps},scope='errors retain original text and are counted as failures; not claimed as generated output')))
