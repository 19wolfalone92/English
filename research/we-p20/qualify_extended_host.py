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
MODEL_HASHES = {"tiny-tokens.txt":"b34b360dbb493e781e479794586d661700670d65564001f23024971d1f2fa126","tiny-encoder.int8.onnx":"d24fb083ae3b1041fc24e97971d60e280c9342201fbb67b0ab428a8b4a51a434",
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
    verify(vad,"9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6")
    entries.append({"path":"silero_vad.onnx","bytes":vad.stat().st_size,"sha256":sha(vad),"asset_id":a["id"],"provider_digest":a.get("digest")})
    data=[]; api=HfApi()
    files=api.list_repo_files("google/fleurs",repo_type="dataset",revision=DATA_REV)
    for lang in ("en_us","ru_ru"):
        hits=sorted(f for f in files if f.startswith("parquet-data/"+lang+"/test-") and f.endswith(".parquet"))
        assert hits,lang
        parquet=ROOT/(lang+".parquet")
        entries.append(download_verified("google/fleurs",DATA_REV,hits[0],"dataset",parquet))
        verify(parquet, {"en_us":"6428a4d04d3aac29e16b45e039bb1470a8bd7aa334cf92f7984c9c520d1f234d","ru_ru":"1e5bbee150c05a219c6c318e95d765886d34b4d179e8ab06dbecdb2791ac9a5d"}[lang])
        selected=[]; seen=set({"en_us":["1904","1675","1950","1728","1972","1938"],"ru_ru":["1781","1926","1917","1704","1692","1757"]}[lang])
        for batch in pq.ParquetFile(parquet).iter_batches(batch_size=8,columns=["id","audio","transcription"]):
            for row in batch.to_pylist():
                if str(row["id"]) in seen or not row["transcription"]: continue
                raw=row["audio"]["bytes"]
                assert raw is not None
                samples,sr=sf.read(io.BytesIO(raw),dtype="float32")
                assert sr==16000 and samples.ndim==1 and np.isfinite(samples).all()
                if not 0.2<=len(samples)/sr<=14.5: continue
                seen.add(str(row["id"]))
                name=lang+"-"+str(len(selected)); p=ROOT/(name+".npy")
                np.save(p,samples,allow_pickle=False)
                selected.append({"id":str(row["id"]),"name":name,"lang":lang,"reference":row["transcription"],"source_audio_sha256":hashlib.sha256(raw).hexdigest(),"samples_sha256":sha(p),"seconds":len(samples)/16000})
                if len(selected)==24: break
            if len(selected)==24: break
        assert len(selected)==24
        data.extend(selected)
    for i in range(6):
        a,b=(data[i],data[24+i]) if i%2==0 else (data[24+i],data[i])
        x=np.concatenate([np.load(ROOT/(a["name"]+".npy"),allow_pickle=False),np.zeros(6400,np.float32),np.load(ROOT/(b["name"]+".npy"),allow_pickle=False)])
        assert len(x)<=480000
        name="concat-"+str(i); p=ROOT/(name+".npy"); np.save(p,x,allow_pickle=False)
        data.append({"name":name,"id":a["id"]+"+"+b["id"],"lang":"concat_en_ru","reference":a["reference"]+" "+b["reference"],"samples_sha256":sha(p),"seconds":len(x)/16000})
    write_json(OUT/"input-manifest.json",{"models_and_data":entries,"fixtures":data,"source":"FLEURS test, 24 new distinct eligible IDs per language; excluded 12 prior IDs; 6 concatenations diagnostic only"})
def extra_inputs():
    import soundfile as sf
    from scipy.signal import resample_poly
    import math, urllib.request, csv
    doc=json.loads((OUT/"input-manifest.json").read_text())
    entries=doc["models_and_data"]; data=doc["fixtures"]
    def load_audio(p):
        x,sr=sf.read(p,dtype="float32")
        if x.ndim==2: x=x.mean(axis=1)
        if sr!=16000:
            g=math.gcd(sr,16000); x=resample_poly(x,16000//g,sr//g).astype(np.float32)
        assert np.isfinite(x).all()
        return x
    # CS-FLEURS read/test is human-read, not XTTS or MMS; CC BY-NC research only.
    # Do not publish raw audio, transcripts or speaker IDs in artifacts.
    repo="byan/cs-fleurs"; rev="135740ad6587724e54e9bbf3e0952e4ff3a4b6b6"
    errors=[]
    try:
        meta=ROOT/"cs-metadata.jsonl"
        entries.append(download_verified(repo,rev,"read/test/metadata.jsonl","dataset",meta))
        rows=[json.loads(line) for line in meta.read_text().splitlines() if line.strip()]
        selected=[]; seen=set()
        for row in rows:
            ref=str(row.get("text","")); lang=str(row.get("language","")).lower()
            filename=str(row.get("file_name",row.get("audio","")))
            if not ("rus" in lang or lang.startswith("ru")): continue
            if not re.search("[А-Яа-яЁё]",ref) or not re.search("[A-Za-z]",ref): continue
            if not filename or filename in seen: continue
            duration=float(row.get("duration",0) or 0)
            if duration and not .2<=duration<=29: continue
            f=pathlib.PurePosixPath(filename)
            assert not f.is_absolute() and ".." not in f.parts
            path=filename if filename.startswith("read/test/") else "read/test/"+filename
            dest=ROOT/"cs"/(str(len(selected))+f.suffix)
            entry=download_verified(repo,rev,path,"dataset",dest)
            x=load_audio(dest)
            if not .2<=len(x)/16000<=29: continue
            seen.add(filename); entries.append(entry)
            name="mixed-read-"+str(len(selected)); out=ROOT/(name+".npy");np.save(out,x,allow_pickle=False)
            selected.append({"id":str(row.get("id",name)),"name":name,"lang":"mixed_read_ru_en","reference":ref,"samples_sha256":sha(out),"seconds":len(x)/16000})
            if len(selected)==24: break
        data.extend(selected)
        assert len(selected)==24,("mixed count",len(selected),"metadata keys",list(rows[0]))
    except Exception as e:
        errors.append({"component":"mixed human read","error":repr(e)})
    # Three actual environmental recordings: research use only, no redistribution.
    rev="33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6"
    noise=[]
    try:
        for name,category in [("1-100210-A-36.wav","vacuum_cleaner"),("1-101336-A-30.wav","door_wood_knock"),("1-27166-A-35.wav","washing_machine")]:
            url="https://raw.githubusercontent.com/karolpiczak/ESC-50/"+rev+"/audio/"+name
            dest=ROOT/name
            with urllib.request.urlopen(url,timeout=45) as f:
                raw=f.read(2000000)
            dest.write_bytes(raw); x=load_audio(dest)
            assert 4.9<=len(x)/16000<=5.1
            n=ROOT/(category+".npy");np.save(n,x,allow_pickle=False)
            noise.append({"category":category,"path":name,"revision":rev,"bytes":len(raw),"sha256":sha(dest),"samples_sha256":sha(n)})
    except Exception as e: errors.append({"component":"real noise","error":repr(e)})
    doc["noise"]=noise;doc["input_errors"]=errors
    write_json(OUT/"input-manifest.json",doc)
    # Only public dataset provenance & counts go out, no raw audio.
    print("New fixtures",len(data),"real-noise clips",len(noise),"input errors",errors)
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
        p=ROOT/(f["name"]+".npy"); verify(p,f["samples_sha256"])
        x=np.load(p,allow_pickle=False)
        st=rec.create_stream()
        t=time.perf_counter(); st.accept_waveform(16000,x); rec.decode_stream(st)
        elapsed=(time.perf_counter()-t)*1000; result=st.result.text
        a,b=words(f["reference"]),words(result)
        ac,bc=list(" ".join(a)),list(" ".join(b))
        # Script composition is a diagnostic proxy, not the model's language confidence.
        lat=len(re.findall("[A-Za-z]",result)); cyr=len(re.findall("[А-Яа-яЁё]",result))
        observed="mixed" if lat and cyr else "en" if lat else "ru" if cyr else "none"
        rows.append({"name":f["name"],"language":f["lang"],"reference_words":len(a),"word_edits":edits(a,b),"reference_chars":len(ac),"char_edits":edits(ac,bc),"script_proxy":observed,"decoder_lang":str(getattr(st.result,"lang","") or ""),"wall_ms":elapsed,"rtf":elapsed/(1000*f["seconds"]),"peak_rss_kib":rss_kib()})
    grouped={}
    for f in rows:
        a=grouped.setdefault(f["language"],{"count":0,"word_edits":0,"reference_words":0,"char_edits":0,"reference_chars":0})
        for key in ("word_edits","reference_words","char_edits","reference_chars"): a[key]+=f[key]
        a["count"]+=1
    for a in grouped.values():
        a["wer"]=a["word_edits"]/max(1,a["reference_words"]); a["cer"]=a["char_edits"]/max(1,a["reference_chars"])
    write_json(OUT/(mode+".json"),{"mode":mode,"sherpa_version":getattr(sherpa_onnx,"__version__","unknown"),"load_ms":load_ms,"peak_rss_kib":rss_kib(),"summary":grouped,"rows":rows})
def vad_probe():
    import sherpa_onnx
    doc=json.loads((OUT/"input-manifest.json").read_text())
    def detector():
        cfg=sherpa_onnx.VadModelConfig();cfg.silero_vad.model=str(ROOT/"silero_vad.onnx")
        cfg.silero_vad.threshold=0.5;cfg.silero_vad.min_speech_duration=0.15
        cfg.silero_vad.min_silence_duration=0.5;cfg.silero_vad.window_size=512
        cfg.sample_rate=16000;cfg.num_threads=1;cfg.provider="cpu"
        return sherpa_onnx.VoiceActivityDetector(cfg,buffer_size_in_seconds=60)
    def load(f):
        p=ROOT/(f["name"]+".npy");verify(p,f["samples_sha256"]);return np.load(p,allow_pickle=False)
    cases=[]
    for f in doc["fixtures"]:
        x=load(f);cases.append((f["name"],"padded_human",np.concatenate([np.zeros(16000,np.float32),x,np.zeros(16000,np.float32)]),[(16000,16000+len(x))]))
    noises=[]
    for n in doc.get("noise",[]):
        p=ROOT/(n["category"]+".npy");verify(p,n["samples_sha256"]);x=np.load(p,allow_pickle=False)
        noises.append(x);cases.append((n["category"],"real_noise_only",x,[]))
    for i,f in enumerate(doc["fixtures"][:12]):
        x=load(f)
        if noises:
            noise=np.resize(noises[i%len(noises)],len(x))
            rms=lambda a: float(np.sqrt(np.mean(a*a)))
            noise=noise*(rms(x)/(max(rms(noise),1e-8)*10**(5/20)))
            mix=np.clip(x+noise,-1,1)
            cases.append((f["name"]+"-snr5","real_recorded_noise_mix",np.concatenate([np.zeros(16000,np.float32),mix,np.zeros(16000,np.float32)]),[(16000,16000+len(x))]))
    a,b=load(doc["fixtures"][0]),load(doc["fixtures"][24])
    for pause in (.2,.6,1.2):
        gap=np.zeros(round(pause*16000),np.float32)
        x=np.concatenate([np.zeros(16000,np.float32),a,gap,b,np.zeros(16000,np.float32)])
        cases.append(("pause-"+str(pause),"constructed_pause_between_human_clips",x,[(16000,16000+len(a)),(16000+len(a)+len(gap),16000+len(a)+len(gap)+len(b))]))
    n=min(len(a),len(b))
    cases.append(("overlap","two_human_voices_mixture",np.clip(a[:n]+0.5*b[:n],-1,1),[(0,n)]))
    rows=[]
    for name,kind,x,expected in cases:
        vad=detector();t=time.perf_counter();segments=[]
        x=np.pad(x,(0,(-len(x))%512))
        def drain(at,flushed):
            while not vad.empty():
                seg=vad.front;start=int(seg.start);end=start+len(seg.samples)
                segments.append({"start":start,"end":end,"emitted_at":at,"emission_delay_ms":(at-end)/16,"flushed":flushed});vad.pop()
        for i in range(0,len(x),512):
            vad.accept_waveform(x[i:i+512]);drain(i+512,False)
        vad.flush();drain(len(x),True)
        rows.append({"case":name,"kind":kind,"clip_intervals_not_annotated_speech":expected,"segments":segments,"detected":bool(segments),"wall_ms":(time.perf_counter()-t)*1000,"peak_rss_kib":rss_kib()})
    write_json(OUT/"vad.json",{"scope":"real human speech; padded clip boundaries are not actual speech endpoint annotations; real environmental sounds and controlled mixtures; overlap is not speaker identification","rows":rows})
def summarize():
    modes={m:json.loads((OUT/(m+".json")).read_text()) for m in ("english","multi-auto","multi-en","multi-ru")}
    by={m:{r["name"]:r for r in d["rows"]} for m,d in modes.items()}
    keys=sorted(by["english"]);assert all(sorted(d)==keys for d in by.values())
    routes={}
    for policy in ("explicit_correct_language","context_en_only","context_ru_only","automatic_multilingual"):
        rows=[]
        for k in keys:
            f=by["english"][k];lang=f["language"]
            if policy=="explicit_correct_language":
                mode={"en_us":"english","ru_ru":"multi-ru"}.get(lang)
            elif policy=="context_en_only":mode="english"
            elif policy=="context_ru_only":mode="multi-ru"
            else:mode="multi-auto"
            if mode is None:rows.append({"name":k,"language":lang,"action":"clarify"});continue
            r=by[mode][k];rows.append({**r,"action":"recognize","route":mode})
        routes[policy]=rows
    write_json(OUT/"routing.json",{"scope":"simulated explicit selection uses known reference language; context fixed, not observed learner behavior; mixed abstains in explicit policy; no calibrated confidence or pedagogy claim","policies":routes})
    # Remove transcripts and raw metadata from public artifact; retain hashes and identifiers.
    doc=json.loads((OUT/"input-manifest.json").read_text())
    for f in doc["fixtures"]:
        f["reference_sha256"]=hashlib.sha256(f.pop("reference").encode()).hexdigest()
    write_json(OUT/"input-manifest.json",doc)
if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="prepare": prepare(); extra_inputs()
    elif cmd=="vad": vad_probe()
    elif cmd=="summarize": summarize()
    else: measure(cmd)
