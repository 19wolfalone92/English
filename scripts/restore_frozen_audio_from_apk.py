#!/usr/bin/env python3
"""Restore only frozen generated audio from the exact successful CP77 APK artifact.
No model download or re-synthesis; never overwrite a different checked-in asset.
An APK checksum manifest is read as data, not executed or trusted as a path.
"""
import argparse, hashlib, json, re, shutil, subprocess, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'app/src/main/assets'
PINS={
 'debug': (15427087750,'a3788490e2156ec3756edf8cb6c135e8df771a36150dd65ce0abda356b85d531'),
 'preview': (15426734626,'d82fe660ff80d135bd07b66a21c3f5d686ebcf26d3aface554f3066d6520b0f8')
}
PREFIXES={'context_audio','reading_audio','neural_audio','neural_dialogue','foundation_audio','foundation_practice_audio','main_neural'}
def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def unpack(archive,variant,out):
    aid,expected=PINS[variant]
    require(digest(archive)==expected,'immutable artifact ZIP digest mismatch')
    filename=f'app-{variant}.apk'
    out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        require(len(names)==2 and set(names)=={filename,filename+'.sha256'},'unexpected artifact members')
        require(z.testzip() is None,'artifact CRC failure')
        manifest=z.read(filename+'.sha256').decode('ascii').strip()
        match=re.fullmatch(r'([0-9a-f]{64}) [ *]'+re.escape(filename),manifest)
        require(match is not None,'invalid APK checksum manifest')
        apk=out/filename
        with z.open(filename) as src,apk.open('wb') as dst: shutil.copyfileobj(src,dst)
    actual=digest(apk)
    require(actual==match.group(1),'APK SHA-256 mismatch')
    with zipfile.ZipFile(apk) as z:
        require(z.testzip() is None,'APK ZIP CRC failure')
        require(len(z.namelist())==len(set(z.namelist())),'duplicate APK entries')
    return apk,dict(artifact_id=aid,archive_sha256=expected,apk_sha256=actual,apk_bytes=apk.stat().st_size)
def restore(apk):
    records=[]
    with zipfile.ZipFile(apk) as z:
        for i in z.infolist():
            parts=i.filename.split('/')
            if len(parts)<2 or parts[0]!='assets' or parts[1] not in PREFIXES or i.is_dir(): continue
            require(len(parts)==3 and re.fullmatch(r'[A-Za-z0-9_.-]+',parts[2]) and parts[2] not in {'.','..'},'unexpected audio path')
            require(parts[2].endswith('.mp3') or parts[2] in {'manifest.json','index.js'},'unexpected audio type')
            require(i.file_size<=16*1024*1024,'audio member too large')
            target=ASSETS/parts[1]/parts[2]; payload=z.read(i)
            if target.exists(): require(target.read_bytes()==payload,'refusing to overwrite different source: '+str(target))
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(payload)
            records.append(dict(path='/'.join(parts[1:]),bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest()))
    require({x['path'].split('/')[0] for x in records}==PREFIXES,'missing generated audio group')
    # Existing validator independently checks manifests, source transcripts, every referenced
    # audio hash, frozen dialogue pins and top-level JS/CSS/HTML against this checkout.
    subprocess.run(['python3',str(ROOT/'scripts/verify_context_apk.py'),str(apk)],check=True)
    return sorted(records,key=lambda x:x['path'])
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--variant',choices=PINS,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--restore',action='store_true')
    a=p.parse_args();apk,e=unpack(a.archive,a.variant,a.out)
    if a.restore: e['audio']=restore(apk)
    (a.out/(a.variant+'-verified.json')).write_text(json.dumps(e,indent=2)+'\n')
    print(json.dumps({k:v for k,v in e.items() if k!='audio'}))
    if a.restore: print('Restored and checked audio files:',len(e['audio']))
if __name__=='__main__':main()
