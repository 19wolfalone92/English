import os
os.environ['ORT_DISABLE_TELEMETRY']='1'
import json,time,hashlib,subprocess,wave,io
from pathlib import Path
import numpy as np,onnxruntime as ort
ort.disable_telemetry_events()
from piper import PiperVoice
from piper.config import PiperConfig,SynthesisConfig
R=Path(__file__).resolve().parents[1];O=R/'research-evidence/main-neural';O.mkdir(parents=True,exist_ok=True)
pins=json.loads((R/'research/main_neural_112_pins.json').read_text())
for pin in pins['files']:
 p=R/'research-models/main-neural'/pin['name'];assert p.stat().st_size==pin['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==pin['sha256'],'Model pin mismatch'
models={}
for name in ['en_US-ljspeech-medium','en_GB-alba-medium']:
 opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1
 config=PiperConfig.from_dict(json.loads((R/'research-models/main-neural'/f'{name}.onnx.json').read_text()))
 models[name]=PiperVoice(ort.InferenceSession(str(R/'research-models/main-neural'/f'{name}.onnx'),sess_options=opt,providers=['CPUExecutionProvider']),config)
def render(j):
 meta=O/(j['id']+'.json')
 if meta.exists():
  r=json.loads(meta.read_text());assert r['text_sha256']==j['text_sha256'];assert hashlib.sha256((O/r['file']).read_bytes()).hexdigest()==r['sha256'];return r
 t=time.monotonic();parts=[];cues=[];offset=0;sr=22050;roles=list(dict.fromkeys(r[0] for r in j['dialogue']));voices={role:['en_US-ljspeech-medium','en_GB-alba-medium'][i%2] for i,role in enumerate(roles)}
 for role,text in j['dialogue']:
  b=io.BytesIO()
  with wave.open(b,'wb') as w:models[voices[role]].synthesize_wav(text,w,SynthesisConfig(length_scale=1.12 if j['day']<=60 else 1.0))
  b.seek(0)
  with wave.open(b,'rb') as w:assert w.getframerate()==sr and w.getnchannels()==1 and w.getsampwidth()==2;a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16)
  assert len(a)>sr*.2 and np.max(np.abs(a.astype(np.int32)))>100
  cues.append(dict(role=role,start=offset/sr,end=(offset+len(a))/sr));parts.extend([a,np.zeros(int(sr*.25),dtype=np.int16)]);offset+=len(a)+int(sr*.25)
 a=np.concatenate(parts);wav=O/(j['id']+'.wav');mp3=O/(j['id']+'.mp3')
 with wave.open(str(wav),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(a.tobytes())
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),'-codec:a','libmp3lame','-b:a','64k','-map_metadata','-1',str(mp3)],check=True);subprocess.run(['ffmpeg','-v','error','-i',str(mp3),'-f','null','-'],check=True);wav.unlink()
 r={k:j[k] for k in ['id','day','level','text_sha256']};r.update(file=mp3.name,engine='piper-onnx',source='synthetic',voices=voices,seconds=len(a)/sr,cues=cues,bytes=mp3.stat().st_size,sha256=hashlib.sha256(mp3.read_bytes()).hexdigest(),generation_seconds=time.monotonic()-t,subjective_quality='NOT_CONFIRMED',android='NOT_TESTED',transcript='\n'.join(s for _,s in j['dialogue']))
 meta.write_text(json.dumps(r,ensure_ascii=False,indent=2));return r

def main_jobs():
 from build_context_audio import load as contexts
 from compile_foundations_104 import load as foundations
 rows=[]
 for p in foundations()+[p for p in contexts() if p['day']>60]:
  lines=[r[:2] for r in p['dialogue']]
  rows.append({'id':p['id'],'day':p['day'],'level':p['level'],'dialogue':lines,'text_sha256':hashlib.sha256('\n'.join(r[1] for r in lines).encode()).hexdigest()})
 assert len(rows)==300 and sorted(r['day'] for r in rows)==list(range(1,301))
 return rows

if __name__=='__main__':
 import concurrent.futures,multiprocessing
 jobs=main_jobs();start=time.monotonic();rows=[]
 with concurrent.futures.ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as ex:
  for r in ex.map(render,jobs):
   rows.append(r);print(r['day'],round(r['seconds'],2),round(r['generation_seconds'],2),flush=True)
 (O/'manifest.json').write_text(json.dumps({'schema':1,'module':'wolfie-neural-main-route','tracks':rows},ensure_ascii=False,indent=2));(O/'generation-summary.json').write_text(json.dumps({'tracks':len(rows),'seconds':sum(r['seconds'] for r in rows),'bytes':sum(r['bytes'] for r in rows),'wall_seconds':time.monotonic()-start,'subjective_quality':'NOT_CONFIRMED','android':'NOT_TESTED'},indent=2))
