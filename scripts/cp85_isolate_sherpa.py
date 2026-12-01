#!/usr/bin/env python3
"""Isolate Sherpa's private ORT SONAME instead of picking an arbitrary duplicate.
The original pinned AAR remains intact. Every rewritten ELF is independently
checked by the existing APK structural gate. Runtime qualification is mandatory.
"""
import argparse,hashlib,json,pathlib,re,subprocess,tempfile,zipfile
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('evidence');a=p.parse_args()
def run(*args):return subprocess.check_output(args,text=True)
def digest(b):return hashlib.sha256(b).hexdigest()
rows=[]
with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(a.source) as z,zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED) as out:
    assert z.testzip() is None
    for abi in ('arm64-v8a','x86_64'):
        libs={n.split('/')[-1]:n for n in z.namelist() if re.fullmatch(r'jni/'+abi+r'/[^/]+\.so',n)}
        assert 'libsherpa-onnx-jni.so' in libs,libs
        root=pathlib.Path(d)/abi;root.mkdir()
        for name,n in libs.items():(root/name).write_bytes(z.read(n))
        # Explicit independent names for each potentially overlapping runtime.
        rename={'libonnxruntime.so':'libwolfie_speech_ort.so'} if 'libonnxruntime.so' in libs else {}
        if 'libc++_shared.so' in libs:rename['libc++_shared.so']='libwolfie_speech_cxx.so'
        for name,n in libs.items():
            f=root/name;before=run('readelf','-d',str(f))
            needed=re.findall(r'\(NEEDED\).*?\[([^]]+)\]',before)
            if 'libonnxruntime.so' not in libs:assert 'libonnxruntime.so' not in needed, (abi,name,needed)
            cmds=[]
            for old,new in rename.items():
                if old in needed:cmds+=['--replace-needed',old,new]
            if name in rename:cmds+=['--set-soname',rename[name]]
            if cmds:run('patchelf','--page-size','16384',*cmds,str(f))
            after=run('readelf','-d',str(f));newname=rename.get(name,name)
            if name in rename:assert '['+newname+']' in after
            assert not any(x in re.findall(r'\(NEEDED\).*?\[([^]]+)\]',after) for x in rename)
            data=f.read_bytes();out.writestr('jni/'+abi+'/'+newname,data)
            rows.append(dict(abi=abi,old=name,new=newname,before_sha256=digest(z.read(n)),after_sha256=digest(data),needed_before=needed,needed_after=re.findall(r'\(NEEDED\).*?\[([^]]+)\]',after),dynamic_before=before,dynamic_after=after))
    for n in z.namelist():
        if not n.startswith('jni/') and not n.endswith('/'):out.writestr(n,z.read(n))
pathlib.Path(a.evidence).write_text(json.dumps(rows,indent=2))
print('Supported ABI Sherpa native library inventory',[(r['abi'],r['old'],r['new']) for r in rows])
