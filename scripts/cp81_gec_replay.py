#!/usr/bin/env python3
"""Frozen-source JFLEG replay. No references available to the model until predictions finish."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
p=argparse.ArgumentParser();p.add_argument('--model',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
assert hashlib.sha256(a.source.read_bytes()).hexdigest()=='893db119162487aa7f956b65978453576919e6797cd6c1955f93b7a8b9f4bbd8'
rows=a.source.read_text().rstrip('\n').split('\n');assert len(rows)==747
ort.disable_telemetry_events();o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
tok=Tokenizer.from_file(str(a.model/'tokenizer.json'))
enc=ort.InferenceSession(str(a.model/'encoder_model_quant.onnx'),sess_options=o,providers=['CPUExecutionProvider'])
dec=ort.InferenceSession(str(a.model/'init_decoder_quant.onnx'),sess_options=o,providers=['CPUExecutionProvider'])
a.out.mkdir(parents=True,exist_ok=True)
with (a.out/'predictions.jsonl').open('w') as f:
 for i,s in enumerate(rows):
  ids=tok.encode(s).ids;start=time.monotonic();status='ok';text=s
  try:
   if not 1<len(ids)<=256:raise ValueError('input bound')
   x=np.array([ids],np.int64);mask=np.ones_like(x)
   h=enc.run(['hidden_states'],{'input_ids':x,'attention_mask':mask})[0];prefix=[0]
   for _ in range(128):
    logits=dec.run(['logits'],{'input_ids':np.array([prefix],np.int64),'encoder_attention_mask':mask,'encoder_hidden_states':h})[0]
    v=logits[0,-1];assert np.isfinite(v).all();next_id=int(np.argmax(v));prefix.append(next_id)
    if next_id==1:break
   if prefix[-1]!=1:raise ValueError('no EOS')
   text=tok.decode(prefix[1:-1],skip_special_tokens=True).strip()
   if not text or '\n' in text:raise ValueError('invalid output')
  except Exception as e:status=type(e).__name__+': '+str(e);text=s
  f.write(json.dumps(dict(index=i,input=s,output=text,status=status,seconds=time.monotonic()-start),ensure_ascii=False)+'\n');f.flush()
print('Predictions:',len(rows))
