"""Preparation only: no APK change, no voice admission. Pin official bytes and
benchmark the existing Sherpa 1.12.20 runtime with original weights."""
import hashlib,json,pathlib,shutil,sys,time,resource,zipfile
import numpy as np
from huggingface_hub import HfApi,hf_hub_download,hf_hub_url,get_hf_file_metadata
ROOT=pathlib.Path("ru-tts-inputs")
OUT=pathlib.Path("ru-tts-evidence")
REPO="rhasspy/piper-voices"
NAMES=("denis","dmitri")
def sha(p):
    with open(p,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def save(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")
def restore():
    ROOT.mkdir(exist_ok=True);OUT.mkdir(exist_ok=True)
    rev=HfApi().model_info(REPO,revision="main").sha
    assert len(rev)==40
    receipts=[]
    for name in NAMES:
        d=ROOT/name; d.mkdir(exist_ok=True); e=OUT/name;e.mkdir(exist_ok=True)
        for file in ("MODEL_CARD",f"ru_RU-{name}-medium.onnx.json",f"ru_RU-{name}-medium.onnx"):
            key=f"ru/ru_RU/{name}/medium/{file}"
            meta=get_hf_file_metadata(hf_hub_url(REPO,key,revision=rev))
            assert meta.commit_hash==rev
            p=pathlib.Path(hf_hub_download(REPO,key,revision=rev)); q=d/file
            shutil.copyfile(p,q);h=sha(q);assert q.stat().st_size==meta.size
            etag=meta.etag.strip('"')
            if len(etag)==64: assert h==etag
            elif len(etag)==40:
                assert hashlib.sha1(("blob "+str(q.stat().st_size)+"\0").encode()+q.read_bytes()).hexdigest()==etag
            else: raise ValueError("unverified provider identity")
            receipts.append(dict(name=name,path=key,revision=rev,bytes=q.stat().st_size,sha256=h,provider_etag=etag))
            if not file.endswith(".onnx"): shutil.copyfile(q,e/file)
        card=(d/"MODEL_CARD").read_text()
        assert "CC0" in card and "lessac" not in card.lower(), "retrained license chain not verified"
        assert ("rdh" if name=="denis" else "hifi_tts_92") in card
        c=json.loads((d/f"ru_RU-{name}-medium.onnx.json").read_text())
        assert c["audio"]["sample_rate"]==22050 and c["num_speakers"]==1 and c["phoneme_type"]=="espeak"
        assert c["espeak"]["voice"]=="ru"
    save(OUT/"source-receipt.json",receipts)
    # Restore eSpeak files from the exact production pack; no internet during inference.
    with zipfile.ZipFile(ROOT/"speech-outer.zip") as outer:
        hits=[n for n in outer.namelist() if pathlib.PurePosixPath(n).name=="speech-models-v1.zip"]
        assert len(hits)==1
        with outer.open(hits[0]) as src,(ROOT/"speech.zip").open("wb") as dst: shutil.copyfileobj(src,dst)
    assert sha(ROOT/"speech.zip")=="f5788e7d4d3a364e0181e404bf2e3013207dc62308cdb7cec18e279d92414235"
    with zipfile.ZipFile(ROOT/"speech.zip") as z:
        prefix="en_US-ljspeech-medium/espeak-ng-data/"
        for n in z.namelist():
            if not n.startswith(prefix) or n.endswith("/"):continue
            rel=pathlib.PurePosixPath(n[len(prefix):]);assert not rel.is_absolute() and ".." not in rel.parts
            out=ROOT/"espeak-ng-data"/rel;out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(z.read(n))
    assert (ROOT/"espeak-ng-data"/"phontab").is_file()
def measure(name):
    import onnx,sherpa_onnx,soundfile as sf
    from importlib.metadata import version
    assert version("sherpa-onnx")==version("sherpa-onnx-core")=="1.12.20"
    d=ROOT/name;e=OUT/name;stem=f"ru_RU-{name}-medium.onnx"
    receipt=json.loads((OUT/"source-receipt.json").read_text())
    for r in receipt:
        if r["name"]==name:assert sha(d/pathlib.PurePosixPath(r["path"]).name)==r["sha256"]
    c=json.loads((d/(stem+".json")).read_text());m=onnx.load(d/stem)
    # Match the metadata adapter in Sherpa's scripts/piper/add_meta_data.py,
    # leaving the original graph and weights untouched.
    graph=hashlib.sha256(m.graph.SerializeToString()).hexdigest()
    del m.metadata_props[:]
    for k,v in {"model_type":"vits","comment":"piper","language":"Russian","voice":c["espeak"]["voice"],"has_espeak":1,"n_speakers":1,"sample_rate":22050}.items():
        item=m.metadata_props.add();item.key=k;item.value=str(v)
    target=d/"sherpa.onnx";onnx.save(m,target);assert hashlib.sha256(onnx.load(target).graph.SerializeToString()).hexdigest()==graph
    with (d/"tokens.txt").open("w",encoding="utf-8") as f:
        for p,i in c["phoneme_id_map"].items():
            if p!="\n": f.write(f"{p} {i[0] if isinstance(i,list) else i}\n")
    v=sherpa_onnx.OfflineTtsVitsModelConfig(model=str(target),tokens=str(d/"tokens.txt"),data_dir=str(ROOT/"espeak-ng-data"),noise_scale=float(c["inference"]["noise_scale"]),noise_scale_w=float(c["inference"]["noise_w"]),length_scale=float(c["inference"]["length_scale"]))
    model=sherpa_onnx.OfflineTtsModelConfig(vits=v,num_threads=2,debug=False,provider="cpu")
    config=sherpa_onnx.OfflineTtsConfig(model=model,max_num_sentences=2)
    assert config.validate()
    start=time.perf_counter();tts=sherpa_onnx.OfflineTts(config);load_ms=(time.perf_counter()-start)*1000
    phrases=["Здравствуйте. Сегодня мы повторим правило английского языка.","После вспомогательного глагола в прошедшем времени используется начальная форма. Попробуйте ещё раз.","Артикль выбирается по первому звуку следующего слова, а не только по написанию. Сначала прочитайте пример, затем объясните свой выбор и повторите предложение самостоятельно."]
    rows=[]
    for i,p in enumerate(phrases):
        start=time.perf_counter();a=tts.generate(p,sid=0,speed=1.0);ms=(time.perf_counter()-start)*1000
        x=np.asarray(a.samples);assert a.sample_rate==22050 and len(x)>0 and np.isfinite(x).all() and np.max(np.abs(x))>1e-5
        sec=len(x)/a.sample_rate;wav=e/f"sample-{i}.wav";sf.write(wav,x,a.sample_rate)
        rows.append(dict(text=p,seconds=sec,wall_ms=ms,rtf=ms/(1000*sec),wav_sha256=sha(wav)))
    save(e/"benchmark.json",dict(scope="host CPU diagnostic; no Android or subjective intelligibility qualification",model=name,original_sha256=sha(d/stem),adapted_sha256=sha(target),graph_sha256=graph,token_sha256=sha(d/"tokens.txt"),load_ms=load_ms,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,rows=rows))
if __name__=="__main__":
    if sys.argv[1:]==["prepare"]: restore()
    elif len(sys.argv)==3 and sys.argv[1]=="measure" and sys.argv[2] in NAMES:measure(sys.argv[2])
    else: raise SystemExit("prepare or measure <voice>")
