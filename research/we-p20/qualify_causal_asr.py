"""Fixed causal ASR/VAD comparators on original and disjoint public recordings.
Diagnostic candidates only; no model, curriculum, or Android production changes."""
import csv, hashlib, io, json, math, pathlib, re, time, urllib.request, zipfile
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
import pyarrow.parquet as pq
import sherpa_onnx
import qualify_extended_host as old

ROOT, OUT = old.ROOT, old.OUT
RATE = 16000
PREVIOUS = ROOT / "previous.zip"
OLD_SHA = "834e57167337d538df3f36e743f72c780136de58897d08ee6af9dc5f6fa94f78"

def load(f):
    p = ROOT / (f["name"] + ".npy")
    old.verify(p, f["samples_sha256"])
    x = np.load(p, allow_pickle=False)
    assert x.ndim == 1 and np.isfinite(x).all()
    return x

def put(name, ident, lang, ref, x, source):
    assert x.ndim == 1 and np.isfinite(x).all() and .2 <= len(x)/RATE <= 29
    p = ROOT / (name + ".npy")
    np.save(p, x.astype(np.float32), allow_pickle=False)
    return dict(name=name,id=ident,lang=lang,reference=ref,samples_sha256=old.sha(p),source=source,seconds=len(x)/RATE)

def prepare_fresh(doc):
    # Selection is fixed by provider order; no inference/score is consulted.
    fresh=[]
    seen={str(x["id"]) for x in doc["fixtures"] if x["lang"]=="ru_ru"}
    seen.update(["1781","1926","1917","1704","1692","1757"])
    for batch in pq.ParquetFile(ROOT/"ru_ru.parquet").iter_batches(batch_size=8,columns=["id","audio","transcription"]):
        for row in batch.to_pylist():
            ident=str(row["id"])
            if ident in seen or not row["transcription"]: continue
            raw=row["audio"]["bytes"]; x,sr=sf.read(io.BytesIO(raw),dtype="float32")
            assert sr==RATE and x.ndim==1 and np.isfinite(x).all()
            if not .2<=len(x)/RATE<=14.5: continue
            seen.add(ident)
            fresh.append(put("fresh-ru-"+str(len(fresh)),ident,"ru_ru",row["transcription"],x,{"source_audio_sha256":hashlib.sha256(raw).hexdigest()}))
            if len(fresh)==12: break
        if len(fresh)==12: break
    assert len(fresh)==12
    repo="byan/cs-fleurs"; rev="135740ad6587724e54e9bbf3e0952e4ff3a4b6b6"
    used={str(x["id"]) for x in doc["fixtures"] if x["lang"]=="mixed_read_ru_en"}
    used_paths={x["path"] for x in doc["models_and_data"] if x.get("repo")==repo}
    for line in (ROOT/"cs-metadata.jsonl").read_text().splitlines():
        if not line.strip(): continue
        r=json.loads(line); ref=str(r.get("text","")); lang=str(r.get("language","")).lower()
        filename=str(r.get("file_name",r.get("audio",""))); ident=str(r.get("id",""))
        if not ident or ident in used or not filename or not ("rus" in lang or lang.startswith("ru")): continue
        if not re.search("[А-Яа-яЁё]",ref) or not re.search("[A-Za-z]",ref): continue
        duration=float(r.get("duration",0) or 0)
        if duration and not .2<=duration<=29: continue
        path=filename if filename.startswith("read/test/") else "read/test/"+filename
        if path in used_paths: continue
        f=pathlib.PurePosixPath(path); assert not f.is_absolute() and ".." not in f.parts
        dest=ROOT/"fresh-cs"/(str(len(fresh))+f.suffix)
        source=old.download_verified(repo,rev,path,"dataset",dest)
        x,sr=sf.read(dest,dtype="float32")
        if x.ndim==2: x=x.mean(axis=1)
        if sr!=RATE:
            g=math.gcd(sr,RATE); x=resample_poly(x,RATE//g,sr//g).astype(np.float32)
        if not .2<=len(x)/RATE<=29: continue
        used.add(ident); used_paths.add(path)
        fresh.append(put("fresh-mixed-"+str(len(fresh)-12),ident,"mixed_read_ru_en",ref,x,source))
        if len(fresh)==24: break
    assert len(fresh)==24
    assert not ({x["samples_sha256"] for x in fresh}&{x["samples_sha256"] for x in doc["fixtures"]})
    return fresh

def normalize(x):
    y=x.astype(np.float32)-np.mean(x,dtype=np.float64)
    peak=float(np.max(np.abs(y))); rms=float(np.sqrt(np.mean(y*y)))
    if peak<1e-7 or rms<1e-7: return y
    gain=min(4.0,0.0562341325/rms,0.95/peak)
    return (y*gain).astype(np.float32)

def segments(x, threshold, minimum, silence):
    c=sherpa_onnx.VadModelConfig()
    c.silero_vad.model=str(ROOT/"silero_vad.onnx")
    c.silero_vad.threshold=threshold
    c.silero_vad.min_speech_duration=minimum
    c.silero_vad.min_silence_duration=silence
    c.silero_vad.window_size=512; c.sample_rate=RATE; c.num_threads=1; c.provider="cpu"
    detector=sherpa_onnx.VoiceActivityDetector(c,buffer_size_in_seconds=60)
    # Pad the last window; clamp intervals to original signal.
    y=np.pad(x,(0,(-len(x))%512))
    out=[]
    def drain():
        while not detector.empty():
            seg=detector.front
            a=max(0,int(seg.start)); b=min(len(x),int(seg.start)+len(seg.samples))
            if a<b: out.append((a,b))
            detector.pop()
    for i in range(0,len(y),512):
        detector.accept_waveform(y[i:i+512]); drain()
    detector.flush(); drain()
    return out

def merge_pad(intervals,n):
    out=[]
    for a,b in sorted(intervals):
        a=max(0,a-2560); b=min(n,b+2560)
        if out and a<=out[-1][1]+4000: out[-1]=(out[-1][0],max(out[-1][1],b))
        else: out.append((a,b))
    assert all(0<=a<b<=n for a,b in out)
    assert all(a[1]<b[0] for a,b in zip(out,out[1:]))
    return out

def decoder():
    d=ROOT/"multi"
    return sherpa_onnx.OfflineRecognizer.from_whisper(encoder=str(d/"tiny-encoder.int8.onnx"),decoder=str(d/"tiny-decoder.int8.onnx"),tokens=str(d/"tiny-tokens.txt"),language="",task="transcribe",num_threads=2,provider="cpu")

def decode(rec,x):
    s=rec.create_stream(); s.accept_waveform(RATE,x); rec.decode_stream(s)
    return s.result.text

def score(f,mode,text,elapsed,parts):
    a,b=old.words(f["reference"]),old.words(text)
    ac,bc=list(" ".join(a)),list(" ".join(b))
    return dict(name=f["name"],language=f["lang"],mode=mode,word_edits=old.edits(a,b),reference_words=len(a),char_edits=old.edits(ac,bc),reference_chars=len(ac),wall_ms=elapsed,segments=parts)

def summary(rows):
    out={}
    for x in rows:
        k=x["language"]+"/"+x["mode"]
        s=out.setdefault(k,dict(count=0,word_edits=0,reference_words=0,char_edits=0,reference_chars=0))
        s["count"]+=1
        for key in ["word_edits","reference_words","char_edits","reference_chars"]:s[key]+=x[key]
    for s in out.values():
        s["wer"]=s["word_edits"]/max(1,s["reference_words"]); s["cer"]=s["char_edits"]/max(1,s["reference_chars"])
    return out

def verified_inputs():
    old.verify(PREVIOUS,OLD_SHA)
    doc=json.loads((OUT/"input-manifest.json").read_text())
    with zipfile.ZipFile(PREVIOUS) as z:
        assert z.testzip() is None
        baseline=json.loads(z.read("multi-auto.json"))
        previous=json.loads(z.read("input-manifest.json"))
    hist={x["name"]:x for x in previous["fixtures"]}
    assert len(hist)==len(doc["fixtures"])==78 and not doc.get("input_errors")
    for f in doc["fixtures"]:
        p=hist[f["name"]]
        assert p["id"]==f["id"] and p["samples_sha256"]==f["samples_sha256"]
        assert p["reference_sha256"]==hashlib.sha256(f["reference"].encode()).hexdigest()
    return doc, baseline

def prepare_only():
    doc, _ = verified_inputs()
    fresh=prepare_fresh(doc)
    old.write_json(ROOT/"fresh-private.json",fresh)
    # Freeze all identities before inference. No tuning on fresh outputs.
    ident=[{k:v for k,v in f.items() if k!="reference"}|{"reference_sha256":hashlib.sha256(f["reference"].encode()).hexdigest()} for f in fresh]
    old.write_json(OUT/"causal-fresh-identities.json",ident)

def main():
    doc, baseline=verified_inputs()
    fresh=json.loads((ROOT/"fresh-private.json").read_text())
    assert len(fresh)==24
    # No English model rerun: the production English route is unchanged.
    replay=[f for f in doc["fixtures"] if f["lang"]!="en_us"]
    ref={x["name"]:x for x in baseline["rows"]}
    rec=decoder(); rows=[]; vad=[]
    for group,fs in [("disclosed",replay),("fresh",fresh)]:
        for f in fs:
            x=load(f)
            if group=="disclosed":
                r=ref[f["name"]]
                rows.append({**r,"mode":"archived_base","group":group})
            else:
                start=time.perf_counter(); result=decode(rec,x)
                rows.append({**score(f,"fresh_base",result,(time.perf_counter()-start)*1000,1),"group":group})
            start=time.perf_counter(); result=decode(rec,normalize(x))
            rows.append({**score(f,"normalized",result,(time.perf_counter()-start)*1000,1),"group":group})
            start=time.perf_counter(); ints=merge_pad(segments(x,.5,.15,.3),len(x))
            result=" ".join(decode(rec,x[a:b]) for a,b in ints)
            rows.append({**score(f,"vad_segmented",result,(time.perf_counter()-start)*1000,len(ints)),"group":group})
            # Separate detection comparator. Short utterance qualification is not implied.
            vad.append(dict(name=f["name"],group=group,language=f["lang"],base=len(segments(x,.5,.15,.5)),candidate=len(segments(x,.65,.25,.5))))
    for n in doc["noise"]:
        p=ROOT/(n["category"]+".npy"); old.verify(p,n["samples_sha256"]); x=np.load(p,allow_pickle=False)
        vad.append(dict(name=n["category"],group="disclosed_noise",base=len(segments(x,.5,.15,.5)),candidate=len(segments(x,.65,.25,.5))))
    old.write_json(OUT/"causal-asr.json",{"scope":"real CPU original multilingual model; same archived fixtures and disjoint fresh RU/mixed IDs; no production admission","baseline_sha256":OLD_SHA,"summary":{g:summary([r for r in rows if r["group"]==g]) for g in ("disclosed","fresh")},"rows":rows})
    old.write_json(OUT/"causal-vad.json",{"scope":"real VAD; candidate threshold .65/minimum .25; no independent noise or endpoint annotation","rows":vad})
if __name__=="__main__":
    import sys
    if sys.argv[1:]==["prepare"]: prepare_only()
    elif sys.argv[1:]==["measure"]: main()
    else: raise SystemExit("use prepare or measure")
