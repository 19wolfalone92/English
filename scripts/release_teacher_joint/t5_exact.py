import json, hashlib, pathlib, sys, time
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
root=pathlib.Path(sys.argv[1]); challenge=json.loads(pathlib.Path(sys.argv[2]).read_text()); output=pathlib.Path(sys.argv[3])
pins={'encoder_model_quant.onnx':'ba0b3277cd0b956070d41d9fd57d36620171a4325e1a2a946afaee2354dd784d','init_decoder_quant.onnx':'472a1609d7cc004424826ed61dc99a59dc7ec07d9c43e9394fbeb3595734a596','tokenizer.json':'d7af4599a1914d04aaf44839418757f40ccca4c78033edeba369484978378335'}
for name,h in pins.items():
    with (root/name).open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==h,name
tok=Tokenizer.from_file(str(root/'tokenizer.json'))
o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
enc=ort.InferenceSession(str(root/'encoder_model_quant.onnx'),o,providers=['CPUExecutionProvider'])
dec=ort.InferenceSession(str(root/'init_decoder_quant.onnx'),o,providers=['CPUExecutionProvider'])
def run(s):
    start=time.perf_counter();ids=tok.encode(s).ids;gen=[];out=None;err=None
    try:
        assert 2<=len(ids)<=256 and ids[-1]==1 and all(0<=i<32128 for i in ids)
        if not all(3<=i<32000 for i in ids[:-1]):raise ValueError('UnrepresentableInput')
        a=np.array([ids],dtype=np.int64);m=np.ones_like(a)
        h=enc.run(['hidden_states'],{'input_ids':a,'attention_mask':m})[0];p=[0]
        for _ in range(128):
            v=dec.run(['logits'],{'input_ids':np.array([p],dtype=np.int64),'encoder_attention_mask':m,'encoder_hidden_states':h})[0][0,-1]
            assert v.shape==(32128,) and np.isfinite(v).all()
            n=int(np.argmax(v));gen.append(n)
            if n==1:out=tok.decode(p[1:],skip_special_tokens=True).strip();break
            if not 3<=n<32000:raise ValueError('UnrepresentableOutput')
            p.append(n)
        if not out:raise ValueError('MissingEOS')
    except ValueError as ex:err=str(ex);out=None
    return {'output':out,'error':err,'input_ids':ids,'generated_ids':gen,'ms':round((time.perf_counter()-start)*1000,3)}
all_inputs=list(dict.fromkeys(x for c in challenge['cases'] for x in [c['input']]+([c['retry']] if 'retry' in c else [])))
rows={s:run(s) for s in all_inputs}
output.write_text(json.dumps({'scope':'exact pinned T5 models; host CPU, production greedy/domain policy; not Android tokenizer JNI parity','pins':pins,'results':rows},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'t5_unique_inputs':len(rows),'success':sum(r['error'] is None for r in rows.values()),'errors':sum(r['error'] is not None for r in rows.values())}))
