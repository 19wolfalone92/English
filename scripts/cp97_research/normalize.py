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

import re
def normalization(s):
    # Preserve original learner text. Recognize only notation with explicit interpretation.
    n=re.sub(r"(?<!\S)\x60\x60\s+([^\x60]+?)\s+''(?!\S)",lambda m:'"'+m.group(1)+'"',s)
    n=re.sub(r"(?<=[A-Za-z])\x60(?=(?:s|d|m|re|ve|ll|t)\b)","'",n,flags=re.I)
    n=re.sub(r"(?i)(\d+(?:\s*[ap]m)?)~(\d+)",r"\1 to \2",n)
    return n
unknown=[i for i,s in enumerate(src) if 2 in tok.encode(s).ids]
assert set(bad)<=set(unknown)
print('CP97_INPUT_UNK '+json.dumps(dict(n=len(unknown),indices=unknown,failed_subset=bad)))
results=[]
for i in unknown:
    s=src[i];e=tok.encode(s)
    spans=[s[a:b] for id,(a,b) in zip(e.ids,e.offsets) if id==2]
    n=normalization(s);ids=tok.encode(n).ids
    row=dict(index=i,unknown_spans=spans,original_unknown=e.ids.count(2),normalized_unknown=ids.count(2),normalized=n,previous_error=old[i]['error'],changed=n!=s)
    if 2 in ids:row.update(decision='ABSTAIN_UNRESOLVED_INPUT',output=None)
    else:
        r=run(n,'baseline')
        row.update(output=r['output'],error=r['error'],generated_ids=r['tokens'],numbers_preserved=bool(r['output']) and re.findall(r'\d+',s)==re.findall(r'\d+',r['output']),decision='CANDIDATE_ONLY')
    results.append(row);print('CP97_NORMALIZE_ROW '+json.dumps(row,ensure_ascii=False))
controls=[i for i in range(0,747,23) if i not in unknown and old[i]['error'] is None]
for i in controls:
    s=src[i];r=run(s,'baseline')
    assert r['output']==old[i]['output'] and r['error'] is None,(i,r['error'])
print('CP97_NORMALIZE_SUMMARY '+json.dumps(dict(unknown_inputs=len(unknown),original_failures=len(bad),failure_rows_with_clean_normalized_input=sum(r['index'] in bad and r['normalized_unknown']==0 for r in results),failure_rows_successful_generation=sum(r['index'] in bad and r.get('output') is not None for r in results),unresolved=sum(r['decision']=='ABSTAIN_UNRESOLVED_INPUT' for r in results),controls_pass=len(controls),scope='development only; recognized punctuation notation; numerical ranges are explicit interpretation; no semantic authorization or Android production change')))
