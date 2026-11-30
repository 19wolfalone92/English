#!/usr/bin/env python3
"""Incremental fallback audio only; verify existing bytes and transcript before reuse."""
import concurrent.futures,hashlib,json,subprocess,os,array
import build_foundation_audio as base
from compile_foundation_practice_105 import load,ROOT
OUT=ROOT/'app/src/main/assets/foundation_practice_audio';base.OUT=OUT

def sha(b):return hashlib.sha256(b).hexdigest()
def jobs():
 return [(dict(id=key,level='Pre-A1' if int(key[-3:])<=15 else 'A1',dictation=x[field]),kind) for key,x in load().items() for kind,field in [('listening','passage'),('extra-dictation','dictation')]]
def verify(row,p,kind):
 assert row['id']==p['id'] and row['kind']==kind and row['file']==p['id']+'-'+kind+'.mp3'
 assert row['engine']=='espeak-fallback-not-neural' and row['text_sha256']==sha(p['dictation'].encode())
 path=OUT/row['file'];assert path.is_file() and path.stat().st_size==row['bytes'] and sha(path.read_bytes())==row['sha256']
 raw=base.run('ffmpeg','-hide_banner','-loglevel','error','-i',str(path),'-f','s16le','-ac','1','-ar','22050','-');a=array.array('h');a.frombytes(raw)
 assert len(a)>13230 and 100<max(abs(x) for x in a)<32767 and abs(len(a)/22050-row['seconds'])<.002

def main():
 OUT.mkdir(exist_ok=True);manifest=OUT/'manifest.json';old={}
 if manifest.exists():
  for r in json.loads(manifest.read_text()):
   key=(r['id'],r['kind']);assert key not in old;old[key]=r
 pending=[];rows=[]
 for p,k in jobs():
  r=old.get((p['id'],k))
  if r:
   try:verify(r,p,k);rows.append(r);continue
   except (AssertionError,OSError,subprocess.CalledProcessError):pass
  pending.append((p,k))
 def save():
  tmp=manifest.with_suffix('.tmp');tmp.write_text(json.dumps(sorted(rows,key=lambda x:(x['id'],x['kind'])),ensure_ascii=False,indent=2)+'\n');os.replace(tmp,manifest)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for r in pool.map(base.render,pending):rows.append(r);save()
 assert len(rows)==len(jobs())==120
 for p,k in jobs():verify(next(r for r in rows if r['id']==p['id'] and r['kind']==k),p,k)
 save();print(json.dumps(dict(tracks=len(rows),new=len(pending),reused=len(rows)-len(pending),seconds=round(sum(r['seconds'] for r in rows),3),bytes=sum(r['bytes'] for r in rows),engine='espeak-fallback-not-neural',decode='PASS',clipping='PASS')))
if __name__=='__main__':main()
