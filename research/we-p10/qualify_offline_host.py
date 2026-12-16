"""Diagnostic only: real human FLEURS audio, pinned model bytes, local CPU inference.
Not Android, not a physical microphone, not pedagogical qualification.
Concatenated EN/RU clips are not natural code-switching.
"""
import hashlib, io, json, os, pathlib, re, resource, sys, time, unicodedata, zipfile
import numpy as np

ROOT = pathlib.Path("we-p10-inputs")
OUT = pathlib.Path("we-p10-evidence")
MODEL_REV = "65176e2deb88badc814a94058666cadccc29b61c"
DATA_REV = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
MODEL_REPO = "csukuangfj/sherpa-onnx-whisper-tiny"
MODEL_HASHES = {"tiny-encoder.int8.onnx":"d24fb083ae3b1041fc24e97971d60e280c9342201fbb67b0ab428a8b4a51a434",
                "tiny-decoder.int8.onnx":"d2fece8dd42771f1df975c6c0445770d0c292bf7547c2cae04a6c0cc57540925"}
PACK_HASH = "f5788e7d4d3a364e0181e404bf2e3013207dc62308cdb7cec18e279d92414235"

def sha(p):
    with open(p,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def write_json(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8")
def verify(p,expected):
    assert sha(p)==expected,(str(p),"SHA mismatch")
def download_verified(repo,rev,name,kind,dest):
    from huggingface_hub import hf_hub_download,hf_hub_url,get_hf_file_metadata
    import shutil
    url=hf_hub_url(repo,name,repo_type=kind,revision=rev)
    meta=get_hf_file_metadata(url)
    assert meta.commit_hash==rev,(meta.commit_hash,rev)
    path=pathlib.Path(hf_hub_download(repo,name,repo_type=kind,revision=rev))
    assert path.stat().st_size==meta.size
    digest=sha(path); etag=meta.etag.strip('"').lower()
    if re.fullmatch(r"[a-f0-9]{64}",etag):
        assert digest==etag
    elif re.fullmatch(r"[a-f0-9]{40}",etag):
        h=hashlib.sha1()
        h.update(("blob "+str(path.stat().st_size)+"\0").encode())
        with path.open("rb") as f:
            while chunk:=f.read(1024*1024): h.update(chunk)
        assert h.hexdigest()==etag
    else: raise ValueError("Unsupported content identity")
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path,dest)
    assert sha(dest)==digest
    return {"repo":repo,"revision":rev,"path":name,"bytes":dest.stat().st_size,"sha256":digest,"provider_etag":etag}
def prepare():
    import soundfile as sf
    import pyarrow.parquet as pq
    from huggingface_hub import HfApi
    ROOT.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
    entries=[]
    with zipfile.ZipFile(ROOT/"original-outer.zip") as outer:
        def unique(name):
            hits=[n for n in outer.namelist() if pathlib.PurePosixPath(n).name==name]
            assert len(hits)==1,(name,hits)
            return hits[0]
        manifest=json.loads(outer.read(unique("manifest.json")))
        assert manifest["version"]==1 and len(manifest["files"])==721
        pack=ROOT/"speech-models-v1.zip"
        import shutil
        with outer.open(unique("speech-models-v1.zip")) as f,pack.open("wb") as o: shutil.copyfileobj(f,o)
    verify(pack,PACK_HASH)
    by_name={r["path"]:r for r in manifest["files"]}
    with zipfile.ZipFile(pack) as z:
        for name in ("tiny.en-encoder.int8.onnx","tiny.en-decoder.int8.onnx","tiny.en-tokens.txt"):
            key="whisper/"+name; item=by_name[key]
            p=ROOT/"english"/name; p.parent.mkdir(exist_ok=True)
            p.write_bytes(z.read(key))
            assert p.stat().st_size==item["bytes"]
            verify(p,item["sha256"])
            entries.append({"path":key,"bytes":item["bytes"],"sha256":item["sha256"],"origin":"original app model pack"})
    for name in ("tiny-encoder.int8.onnx","tiny-decoder.int8.onnx","tiny-tokens.txt"):
        p=ROOT/"multi"/name
        entries.append(download_verified(MODEL_REPO,MODEL_REV,name,"model",p))
        if name in MODEL_HASHES: verify(p,MODEL_HASHES[name])
    # VAD asset provenance is recorded; do not call it independently pinned if release metadata has no digest.
    vad=ROOT/"silero_vad.onnx"
    assert 100000<vad.stat().st_size<4000000
    release=json.loads((ROOT/"vad-release.json").read_text())
    matches=[a for a in release["assets"] if a["name"]=="silero_vad.onnx"]
    assert len(matches)==1
    a=matches[0]; assert vad.stat().st_size==a["size"]
    if a.get("digest"): assert a["digest"]=="sha256:"+sha(vad)
    entries.append({"path":"silero_vad.onnx","bytes":vad.stat().st_size,"sha256":sha(vad),"asset_id":a["id"],"provider_digest":a.get("digest")})
    data=[]; api=HfApi()
    files=api.list_repo_files("google/fleurs",repo_type="dataset",revision=DATA_REV)
    for lang in ("en_us","ru_ru"):
        hits=sorted(f for f in files if f.startswith("parquet-data/"+lang+"/test-") and f.endswith(".parquet"))
        assert hits,lang
        parquet=ROOT/(lang+".parquet")
        entries.append(download_verified("google/fleurs",DATA_REV,hits[0],"dataset",parquet))
        selected=[]; seen=set()
        for batch in pq.ParquetFile(parquet).iter_batches(batch_size=8,columns=["id","audio","transcription"]):
            for row in batch.to_pylist():
                if row["id"] in seen or not row["transcription"]: continue
                raw=row["audio"]["bytes"]
                assert raw is not None
                samples,sr=sf.read(io.BytesIO(raw),dtype="float32")
                assert sr==16000 and samples.ndim==1 and np.isfinite(samples).all()
                if not 0.2<=len(samples)/sr<=14.5: continue
                seen.add(row["id"])
                name=lang+"-"+str(len(selected)); p=ROOT/(name+".npy")
                np.save(p,samples,allow_pickle=False)
                selected.append({"id":str(row["id"]),"name":name,"lang":lang,"reference":row["transcription"],"source_audio_sha256":hashlib.sha256(raw).hexdigest(),"samples_sha256":sha(p),"seconds":len(samples)/16000})
                if len(selected)==6: break
            if len(selected)==6: break
        assert len(selected)==6
        data.extend(selected)
    for i in range(2):
        a,b=data[i],data[6+i]
        x=np.concatenate([np.load(ROOT/(a["name"]+".npy"),allow_pickle=False),np.zeros(6400,np.float32),np.load(ROOT/(b["name"]+".npy"),allow_pickle=False)])
        assert len(x)<=480000
        name="concat-"+str(i); p=ROOT/(name+".npy"); np.save(p,x,allow_pickle=False)
        data.append({"name":name,"id":a["id"]+"+"+b["id"],"lang":"concat_en_ru","reference":a["reference"]+" "+b["reference"],"samples_sha256":sha(p),"seconds":len(x)/16000})
    write_json(OUT/"input-manifest.json",{"models_and_data":entries,"fixtures":data,"source":"Google FLEURS test, CC BY 4.0; fixed first six distinct eligible IDs per language; concatenations diagnostic only"})
def words(s):
    s=unicodedata.normalize("NFKC",s).casefold()
    return "".join(c if c.isalnum() or c=="'" else " " for c in s).split()
def edits(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        next_row=[i]
        for j,y in enumerate(b,1): next_row.append(min(row[j]+1,next_row[-1]+1,row[j-1]+(x!=y)))
        row=next_row
    return row[-1]
def rss_kib():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
def measure(mode):
    import sherpa_onnx
    manifest=json.loads((OUT/"input-manifest.json").read_text())
    fixtures=manifest["fixtures"]
    if mode=="english": prefix="tiny.en"; folder="english"; lang="en"
    else: prefix="tiny"; folder="multi"; lang={"multi-auto":"","multi-en":"en","multi-ru":"ru"}[mode]
    root=ROOT/folder
    start=time.perf_counter()
    rec=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=str(root/(prefix+"-encoder.int8.onnx")),decoder=str(root/(prefix+"-decoder.int8.onnx")),tokens=str(root/(prefix+"-tokens.txt")),language=lang,task="transcribe",num_threads=2,provider="cpu")
    load_ms=(time.perf_counter()-start)*1000
    rows=[]
    for f in fixtures:
        if mode=="multi-en" and f["lang"]!="en_us": continue
        if mode=="multi-ru" and f["lang"]!="ru_ru": continue
        p=ROOT/(f["name"]+".npy"); verify(p,f["samples_sha256"])
        x=np.load(p,allow_pickle=False)
        st=rec.create_stream()
        t=time.perf_counter(); st.accept_waveform(16000,x); rec.decode_stream(st)
        elapsed=(time.perf_counter()-t)*1000; result=st.result.text
        a,b=words(f["reference"]),words(result)
        rows.append({"id":f["id"],"name":f["name"],"language":f["lang"],"reference_words":len(a),"word_edits":edits(a,b),"hypothesis":result,"wall_ms":elapsed,"rtf":elapsed/(1000*f["seconds"]),"peak_rss_kib":rss_kib()})
    grouped={}
    for f in rows:
        a=grouped.setdefault(f["language"],{"count":0,"word_edits":0,"reference_words":0})
        for key in ("word_edits","reference_words"): a[key]+=f[key]
        a["count"]+=1
    for a in grouped.values(): a["wer"]=a["word_edits"]/max(1,a["reference_words"])
    write_json(OUT/(mode+".json"),{"mode":mode,"sherpa_version":getattr(sherpa_onnx,"__version__","unknown"),"load_ms":load_ms,"peak_rss_kib":rss_kib(),"summary":grouped,"rows":rows})
def vad_probe():
    import sherpa_onnx
    manifest=json.loads((OUT/"input-manifest.json").read_text())
    cfg=sherpa_onnx.VadModelConfig(); cfg.silero_vad.model=str(ROOT/"silero_vad.onnx")
    cfg.silero_vad.threshold=0.5; cfg.silero_vad.min_speech_duration=0.15
    cfg.silero_vad.min_silence_duration=0.5; cfg.silero_vad.window_size=512
    cfg.sample_rate=16000; cfg.num_threads=1; cfg.provider="cpu"
    rng=np.random.default_rng(20261216)
    cases=[("digital_silence",np.zeros(48000,np.float32),True),("synthetic_white_noise",rng.normal(0,0.02,48000).astype(np.float32),True)]
    for f in manifest["fixtures"]:
        p=ROOT/(f["name"]+".npy"); verify(p,f["samples_sha256"])
        x=np.load(p,allow_pickle=False)
        cases.append((f["name"],np.concatenate([np.zeros(16000,np.float32),x,np.zeros(16000,np.float32)]),False))
    rows=[]
    for name,x,negative in cases:
        vad=sherpa_onnx.VoiceActivityDetector(cfg,buffer_size_in_seconds=60)
        t=time.perf_counter(); segments=[]
        # Pad last frame, not the original recorded content; this is VAD probe only.
        x=np.pad(x,(0,(-len(x))%512))
        for i in range(0,len(x),512):
            vad.accept_waveform(x[i:i+512])
            while not vad.empty():
                seg=vad.front; segments.append({"start":int(seg.start),"samples":len(seg.samples)}); vad.pop()
        vad.flush()
        while not vad.empty():
            seg=vad.front; segments.append({"start":int(seg.start),"samples":len(seg.samples)}); vad.pop()
        rows.append({"case":name,"negative":negative,"segments":segments,"wall_ms":(time.perf_counter()-t)*1000,"peak_rss_kib":rss_kib()})
    write_json(OUT/"vad.json",{"scope":"real padded human speech plus explicitly synthetic negative inputs; not microphone; no claims about real-world noise or annotated endpoint accuracy","rows":rows})
if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="prepare": prepare()
    elif cmd=="vad": vad_probe()
    else: measure(cmd)
