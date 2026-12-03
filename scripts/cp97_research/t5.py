import json,pathlib,time,statistics,collections,hashlib
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from nltk.tokenize import TreebankWordTokenizer
from pathlib import Path
src=Path('jfleg-external/test/test.src').read_text().splitlines()
old=[json.loads(l) for l in Path('docs/recovery/cp96/t5.jsonl').read_text().splitlines()]
assert len(old)==len(src)==747 and [x['index'] for x in old]==list(range(747))
bad=[r['index'] for r in old if r['error']]
assert bad==[63,86,184,264,321,405,441,447,611,620,655]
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
for i in bad:
    r=run(src[i],'baseline')
    print('CP97_T5_FAILURE '+json.dumps(dict(index=i,**r),ensure_ascii=False))
    assert r['error']==old[i]['error'], (i,r['error'])
# Decoder policy changes, so requalify every row, including all 11 failures. No excluded rows.
rows=[]
for i,s in enumerate(src):
    r=run(s,'fallback');rows.append(r)
    print('CP97_T5_ROW '+json.dumps(dict(index=i,output=r['output'],error=r['error'],events=r['events'],ms=r['ms']),ensure_ascii=False))
refs=[Path(f'jfleg-external/test/test.ref{i}').read_text().splitlines() for i in range(4)]
tb=TreebankWordTokenizer()
hyp=[' '.join(tb.tokenize(r['output'].replace('\n',' ').replace('\r',' '))) if r['output'] else '' for r in rows]
Path('cp97-t5.hyp').write_text(''.join(s+'\n' for s in hyp))
print('CP97_T5_SUMMARY '+json.dumps(dict(n=747,success=sum(r['error'] is None for r in rows),old_success_unchanged=sum(rows[i]['output']==old[i]['output'] for i in range(747) if i not in bad),old_success_changed=sum(rows[i]['output']!=old[i]['output'] for i in range(747) if i not in bad),recovered=sum(rows[i]['error'] is None for i in bad),fallback_rows=sum(bool(r['events']) for r in rows),exact=sum(h.casefold() in {r[i].casefold() for r in refs} for i,h in enumerate(hyp)),p50_ms=statistics.median(r['ms'] for r in rows),scope='experimental constrained fallback, proposal only; unknown information may be lost, no semantic acceptance')))
