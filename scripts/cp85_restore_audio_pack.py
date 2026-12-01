#!/usr/bin/env python3
"""Portable, immutable audio pack. Use trusted archive and manifest digests from
the independently published evidence; never infer trust from the pack itself."""
import argparse,hashlib,json,pathlib,re,zipfile,tempfile,shutil
P=pathlib.Path
GROUPS={'context_audio','reading_audio','neural_audio','neural_dialogue','foundation_audio','foundation_practice_audio','main_neural'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def valid(n):
 parts=n.split('/')
 return len(parts)==2 and parts[0] in GROUPS and bool(re.fullmatch(r'[A-Za-z0-9_.-]+',parts[1])) and parts[1] not in {'.','..'} and (parts[1].endswith('.mp3') or parts[1] in {'manifest.json','index.js'})
def require(ok,msg):
 if not ok:raise ValueError(msg)
def manifest(raw):
 doc=json.loads(raw);require(doc['format']=='wolfie-frozen-audio-v1','format')
 rows=doc['files'];names=set()
 for r in rows:
  require(valid(r['path']) and r['path'] not in names and 0<r['bytes']<=16*1024*1024 and re.fullmatch('[a-f0-9]{64}',r['sha256']),'entry')
  names.add(r['path'])
 require({n.split('/')[0] for n in names}==GROUPS,'groups')
 require(len(names)==1227,'frozen original inventory count')
 require(sum(r['bytes'] for r in rows)<=1024*1024*1024,'total size')
 return rows
def build(assets,verified,out):
 src=json.loads(verified.read_text());rows=src['audio']
 raw=(json.dumps({'format':'wolfie-frozen-audio-v1','source_commit':'cbf1242f448292ead63fd69d0b4ad7819e6d0319','source_archive_sha256':src['archive_sha256'],'source_apk_sha256':src['apk_sha256'],'files':sorted(rows,key=lambda x:x['path'])},sort_keys=True,separators=(',',':'))+'\n').encode()
 rows=manifest(raw);out.mkdir(parents=True,exist_ok=True)
 archive=out/'frozen-audio-v1.zip'
 with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
  for r in rows:
   b=(assets/r['path']).read_bytes();require(len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],'source mismatch')
   info=zipfile.ZipInfo(r['path'],date_time=(1980,1,1,0,0,0));info.external_attr=0o100644<<16;z.writestr(info,b)
 (out/'manifest.json').write_bytes(raw)
 pins={'archive_sha256':sha(archive),'manifest_sha256':hashlib.sha256(raw).hexdigest(),'archive_bytes':archive.stat().st_size,'files':len(rows),'mp3':sum(r['path'].endswith('.mp3') for r in rows),'source_commit':'cbf1242f448292ead63fd69d0b4ad7819e6d0319'}
 (out/'pins.json').write_text(json.dumps(pins,indent=2)+'\n');return pins
def restore(archive,m,archive_digest,manifest_digest,assets):
 require(sha(archive)==archive_digest,'archive digest')
 raw=m.read_bytes();require(hashlib.sha256(raw).hexdigest()==manifest_digest,'manifest digest')
 rows=manifest(raw);assets.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='wolfie-audio-',dir=assets.parent) as temp,zipfile.ZipFile(archive) as z:
  stage=P(temp)
  names=[r['path'] for r in rows];require(len(z.namelist())==len(set(z.namelist())) and set(z.namelist())==set(names),'archive inventory')
  for r in rows:
   n=r['path'];info=z.getinfo(n);require(info.file_size==r['bytes'] and not info.is_dir(),'archive member size')
   b=z.read(n);require(hashlib.sha256(b).hexdigest()==r['sha256'],'member SHA')
   target=assets/n
   require(target.resolve().is_relative_to(assets.resolve()),'destination escape')
   if target.exists():require(target.is_file() and sha(target)==r['sha256'],'existing asset differs: '+n)
   dest=stage/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
  # Only after all members and preexisting assets pass may files be published.
  for r in rows:
   n=r['path'];target=assets/n
   if not target.exists():target.parent.mkdir(parents=True,exist_ok=True);(stage/n).replace(target)
  require(all(sha(assets/r['path'])==r['sha256'] for r in rows),'readback')
 return len(rows)
def main():
 a=argparse.ArgumentParser();sub=a.add_subparsers(dest='mode',required=True)
 b=sub.add_parser('build');b.add_argument('--assets',type=P,required=True);b.add_argument('--verified',type=P,required=True);b.add_argument('--out',type=P,required=True)
 r=sub.add_parser('restore');r.add_argument('--archive',type=P,required=True);r.add_argument('--manifest',type=P,required=True);r.add_argument('--archive-sha256',required=True);r.add_argument('--manifest-sha256',required=True);r.add_argument('--assets',type=P,required=True)
 x=a.parse_args()
 if x.mode=='build':print(json.dumps(build(x.assets,x.verified,x.out)))
 else:print('Verified and restored',restore(x.archive,x.manifest,x.archive_sha256,x.manifest_sha256,x.assets),'files')
if __name__=='__main__':main()
