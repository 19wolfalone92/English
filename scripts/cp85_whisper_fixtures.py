import sys,tarfile,pathlib,io,json,hashlib
import numpy as np,soundfile as sf
archive,root,out=map(pathlib.Path,sys.argv[1:]);root.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
manifest=[]
def save(i,x,reference,kind,speaker,gender,origin):
    assert 1600<=len(x)<=480000
    pcm=(np.clip(x,-1,.9999)*32768).astype('<i2').tobytes()
    (root/(i+'.pcm')).write_bytes(pcm)
    manifest.append(dict(id=i,reference=reference,kind=kind,speaker=speaker,gender=gender,origin=origin,samples=len(x),sha256=hashlib.sha256(pcm).hexdigest()))
with tarfile.open(archive) as t:
    members={m.name:m for m in t if m.isfile()}
    speakers=next(m for n,m in members.items() if n.endswith('/SPEAKERS.TXT'))
    meta={}
    for line in t.extractfile(speakers).read().decode().splitlines():
        if line.strip() and not line.startswith(';'):
            row=[v.strip() for v in line.split('|')]
            if len(row)>=3 and row[2]=='test-clean':meta[row[0]]=row[1]
    trans={}
    for n,m in members.items():
        if '/test-clean/' in n and n.endswith('.trans.txt'):
            for line in t.extractfile(m).read().decode().splitlines():
                id,text=line.split(' ',1);trans[id]=text
    selected=[]
    for sex in ('F','M'):
        for speaker in sorted(k for k,v in meta.items() if v==sex):
            if speaker=='1272':continue
            choices=sorted((n,m) for n,m in members.items() if '/test-clean/'+speaker+'/' in n and n.endswith('.flac'))
            for name,m in choices:
                id=pathlib.Path(name).stem
                x,sr=sf.read(io.BytesIO(t.extractfile(m).read()),dtype='float32')
                if sr==16000 and x.ndim==1 and 64000<=len(x)<=192000 and id in trans:
                    selected.append((sex,speaker,id,x,trans[id]));break
            if sum(r[0]==sex for r in selected)==6:break
    assert len(selected)==12 and len({r[1] for r in selected})==12
    for i,(sex,sp,id,x,text) in enumerate(selected):
        save(f'human-{i}',x,text,'human-clean',sp,sex,id)
        if i in (0,1,6,7):
            rng=np.random.default_rng(42+i);noise=rng.normal(0,np.sqrt(np.mean(x*x))/10**(15/20),len(x))
            save(f'noise-{i}',x+noise,text,'noise-15db',sp,sex,id)
            save(f'quiet-{i}',x*.1,text,'quiet-minus20db',sp,sex,id)
            save(f'pause-{i}',np.concatenate([x[:len(x)//2],np.zeros(16000),x[len(x)//2:]]),text,'inserted-pause',sp,sex,id)
            speed=np.interp(np.arange(0,len(x),1.25),np.arange(len(x)),x)
            save(f'fast-{i}',speed,text,'speed-1.25x',sp,sex,id)
assert len(manifest)==28
raw=json.dumps(manifest,ensure_ascii=False,indent=2)
(root/'manifest.json').write_text(raw);(out/'fixture-manifest.json').write_text(raw)
print('Fixtures',len(manifest),'speakers',len({r['speaker'] for r in manifest}),'manifest SHA256',hashlib.sha256(raw.encode()).hexdigest())
