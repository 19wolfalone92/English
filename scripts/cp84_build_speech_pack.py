import pathlib,hashlib,zipfile,json
root=pathlib.Path('speech-fixtures');out=pathlib.Path('speech-pack');out.mkdir(exist_ok=True)
files=sorted(p for p in root.rglob('*') if p.is_file() and p.relative_to(root).parts[0] in ('whisper','en_US-ljspeech-medium','en_GB-alba-medium'))
rows=[]
with zipfile.ZipFile(out/'speech-models-v1.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for p in files:
  n=p.relative_to(root).as_posix();b=p.read_bytes()
  rows.append(dict(path=n,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
  info=zipfile.ZipInfo(n,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
m=json.dumps(dict(version=1,files=rows),sort_keys=True,separators=(',',':'))
pathlib.Path('app/src/main/assets/speech-model-manifest.json').write_text(m)
(out/'manifest.json').write_text(m)
print('Pack files',len(rows),'uncompressed bytes',sum(r['bytes'] for r in rows))
