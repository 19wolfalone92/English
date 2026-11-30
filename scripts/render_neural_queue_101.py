#!/usr/bin/env python3
"""Render a selected transcript module only with locally supplied pinned Kokoro weights.
No automatic downloads, no paid calls, no replacement of verified recordings. Requires
kokoro-onnx, numpy, soundfile, ffmpeg. Human quality qualification is separate.
"""
import argparse,hashlib,json,subprocess,tempfile,zipfile,os,re
from pathlib import Path

def sha_file(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def verify(p,d):
 if not re.fullmatch('[0-9a-f]{64}',d) or sha_file(p)!=d:raise ValueError('Pinned local weight SHA-256 mismatch: '+p.name)
def main():
 p=argparse.ArgumentParser();p.add_argument('--queue',type=Path,required=True);p.add_argument('--module',required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--model-sha256',required=True);p.add_argument('--voices',type=Path,required=True);p.add_argument('--voices-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():raise FileExistsError(a.output)
 assert re.fullmatch(r'wolfie-neural-month(?:0[1-9]|10)-supplement',a.module)
 q=json.loads(a.queue.read_text());assert q['schema']==1 and q['engine']=='kokoro-int8';jobs=[j for j in q['jobs'] if j['module']==a.module];assert jobs and len(jobs)<=30 and len({j['id'] for j in jobs})==len(jobs)
 verify(a.model,a.model_sha256);verify(a.voices,a.voices_sha256)
 import numpy as np
 import soundfile as sf
 from kokoro_onnx import Kokoro
 model=Kokoro(str(a.model),str(a.voices));a.output.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=a.output.parent,prefix='wolfie-neural-') as td:
  root=Path(td);tracks=[]
  for j in jobs:
   assert j['state']=='PENDING_NO_AUDIO' and re.fullmatch(r'mission-v2-\d{3}',j['id']);dialogue=j['dialogue'];assert hashlib.sha256('\n'.join(r[1] for r in dialogue).encode()).hexdigest()==j['text_sha256'];parts=[];cues=[];offset=0;sr=24000
   for role,txt,_ in dialogue:
    voice,locale=j['voices'][role];samples,rate=model.create(txt,voice=voice,speed=j['speed'],lang=locale);samples=np.asarray(samples,dtype=np.float32)
    assert rate==sr and samples.ndim==1 and np.isfinite(samples).all() and len(samples)>=sr*.4 and np.max(np.abs(samples))>.01
    # Fail rather than count clipped output as qualified.
    assert np.max(np.abs(samples))<1.0
    cues.append({'role':role,'start':round(offset/sr,3),'end':round((offset+len(samples))/sr,3)});silence=np.zeros(int(sr*.25),dtype=np.float32);parts.extend([samples,silence]);offset+=len(samples)+len(silence)
   wave=np.concatenate(parts);seconds=len(wave)/sr;assert 3<=seconds<=180
   wav=root/(j['id']+'.wav');mp3=root/(j['id']+'.mp3');sf.write(wav,wave,sr)
   subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',str(wav),'-codec:a','libmp3lame','-b:a','64k','-map_metadata','-1',str(mp3)],check=True);wav.unlink()
   subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',str(mp3),'-f','null','-'],check=True)
   tracks.append({'id':j['id'],'day':j['day'],'level':j['level'],'file':mp3.name,'engine':'kokoro-int8','source':'synthetic','voices':j['voices'],'speed':j['speed'],'seconds':round(seconds,3),'sha256':sha_file(mp3),'text_sha256':j['text_sha256'],'bytes':mp3.stat().st_size,'cues':cues,'subjective_quality':'NOT_CONFIRMED','peak_pcm':float(np.max(np.abs(wave)))})
  manifest={'schema':1,'module':a.module,'quality':'OBJECTIVE_AUDIO_ONLY','model_sha256':a.model_sha256,'voices_sha256':a.voices_sha256,'queue_sha256':sha_file(a.queue),'tracks':tracks};(root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
  temp=root/'package.zip'
  with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
   z.write(root/'manifest.json','manifest.json')
   for t in tracks:z.write(root/t['file'],t['file'])
  with zipfile.ZipFile(temp) as z:
   assert z.testzip() is None and len(z.namelist())==len(tracks)+1
   for t in tracks:assert hashlib.sha256(z.read(t['file'])).hexdigest()==t['sha256']
  # Exclusive publish: no overwrite of an existing package.
  os.link(temp,a.output)
 print('Rendered',len(tracks),'tracks; subjective quality NOT CONFIRMED')
if __name__=='__main__':main()
