#!/usr/bin/env python3
"""Import actual frozen-route neural audio after verifying every source transcript and file.
Does not certify pronunciation, CEFR or Android playback. No network or paid APIs.
"""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
from build_context_audio import load as contexts
from compile_foundations_104 import load as foundations
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();src=a.directory.resolve()
 manifest=json.loads((src/'manifest.json').read_text());rows=manifest['tracks'];expected={p['id']:p for p in foundations()+[p for p in contexts() if p['day']>60]}
 assert manifest['schema']==1 and manifest['module']=='wolfie-neural-main-route'
 assert len(rows)==len(expected)==300 and {r['id'] for r in rows}==set(expected)
 out=ROOT/'app/src/main/assets/main_neural';out.mkdir(exist_ok=True)
 for r in rows:
  p=expected[r['id']];text='\n'.join(t[1] for t in p['dialogue']);assert r['day']==p['day'] and r['level']==p['level'] and r['transcript']==text
  assert r['text_sha256']==hashlib.sha256(text.encode()).hexdigest() and r['file']==r['id']+'.mp3'
  assert r['engine']=='piper-onnx' and r['source']=='synthetic' and r['subjective_quality']=='NOT_CONFIRMED'
  f=src/r['file'];assert f.is_file() and f.stat().st_size==r['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
  assert len(r['cues'])==len(p['dialogue']);last=0
  for c,line in zip(r['cues'],p['dialogue']):assert c['role']==line[0] and last<=c['start']<c['end']<=r['seconds'];last=c['end']
  seconds=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(f)]));assert abs(seconds-r['seconds'])<.2
  subprocess.run(['ffmpeg','-v','error','-i',str(f),'-f','null','-'],check=True)
  shutil.copyfile(f,out/r['file'])
 rows.sort(key=lambda r:r['day']);(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 (out/'index.js').write_text('window.WOLFIE_MAIN_NEURAL='+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+';\n')
 print(json.dumps({'tracks':len(rows),'main_days':300,'transcripts_exact':300,'sha256_exact':300,'decode_pass':300,'subjective_quality':'NOT_CONFIRMED','android':'NOT_TESTED'}))
if __name__=='__main__':main()
