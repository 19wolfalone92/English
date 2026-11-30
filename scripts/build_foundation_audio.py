#!/usr/bin/env python3
"""Offline fallback only: eSpeak, never neural. Transcript-bound recordings."""
import concurrent.futures, hashlib, json, subprocess, tempfile, wave, array, math
from pathlib import Path
from compile_foundations_104 import load, A
OUT=A/'foundation_audio'
def run(*args):return subprocess.check_output(args,stderr=subprocess.PIPE)
def sha(b):return hashlib.sha256(b).hexdigest()
def render(item):
 p,kind=item;lines=p['dialogue'] if kind=='dialogue' else [['Narrator',p['dictation']]];roles=list(dict.fromkeys(r for r,_ in lines));assert len(roles)<=3
 voices=dict(zip(roles,['en-us+m3','en-gb+f2','en-us+m4']));speed=115 if p['level']=='Pre-A1' else 135;name=p['id']+'-'+kind+'.mp3';cues=[]
 with tempfile.TemporaryDirectory() as td:
  td=Path(td);wav=td/'merged.wav';offset=0
  with wave.open(str(wav),'wb') as w:
   w.setnchannels(1);w.setsampwidth(2);w.setframerate(22050)
   for i,(role,text) in enumerate(lines):
    f=td/f'{i}.wav';run('espeak','-v',voices[role],'-s',str(speed),'-w',str(f),text)
    with wave.open(str(f),'rb') as r:
     assert (r.getnchannels(),r.getsampwidth(),r.getframerate())==(1,2,22050);n=r.getnframes();data=r.readframes(n);assert n>0;w.writeframes(data)
    cues.append(dict(role=role,start=round(offset/22050,3),end=round((offset+n)/22050,3)));offset+=n
    if i+1<len(lines):w.writeframes(b'\0\0'*5512);offset+=5512
  path=OUT/name
  run('ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(wav),'-af','volume=-3dB','-codec:a','libmp3lame','-b:a','48k','-map_metadata','-1',str(path))
  raw=run('ffmpeg','-hide_banner','-loglevel','error','-i',str(path),'-f','s16le','-ac','1','-ar','22050','-');samples=array.array('h');samples.frombytes(raw);assert samples and max(abs(x) for x in samples)<32767 and max(abs(x) for x in samples)>100
  duration=len(samples)/22050;rms=math.sqrt(sum(x*x for x in samples)/len(samples))/32768;assert duration>0.6 and rms>0.001
 return dict(id=p['id'],kind=kind,file=name,engine='espeak-fallback-not-neural',voices=voices,speed_wpm=speed,seconds=round(duration,3),peak=round(max(abs(x) for x in samples)/32768,5),rms=round(rms,5),bytes=path.stat().st_size,sha256=sha(path.read_bytes()),text_sha256=sha('\n'.join(t for _,t in lines).encode()),cues=cues,subjective_review='NOT_TESTED')
def main():
 OUT.mkdir(exist_ok=True);p=load();jobs=[(x,k) for x in p for k in ('dialogue','dictation')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(render,jobs))
 (OUT/'manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'tracks':len(rows),'dialogues':60,'dictations':60,'seconds':round(sum(x['seconds'] for x in rows),2),'bytes':sum(x['bytes'] for x in rows),'engine':'espeak-fallback-not-neural','decode':'PASS','clipping':'PASS'}))
if __name__=='__main__':main()
