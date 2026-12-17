"""Host-only comparator with official Piper 1.5 runtime, not an Android dependency."""
import hashlib,json,pathlib,resource,sys,time,wave
import numpy as np
from piper.voice import PiperVoice
from importlib.metadata import version
ROOT=pathlib.Path("ru-tts-inputs")
OUT=pathlib.Path("ru-tts-evidence")
PIN={
 "denis":("879bc365cb14d1380e3f5ed6044162ccf54c99f6161871569b7f830aec3ce841","5891b94580ae739a8cdc5d17591db6800333f85164d13599aca893883d99b9eb"),
 "dmitri":("9ed9941bac7373f2ec1be36627e0e71a349a59ca5522d4363fd50701db05193a","c3741c9c1558fc38e902fd80d39155c32a7d019d7d17e3a43eac66b7bd3fbe09")
}
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
name=sys.argv[1];assert name in PIN and version("piper-tts")=="1.5.0"
d=ROOT/name;e=OUT/name;e.mkdir(parents=True,exist_ok=True)
model=d/f"ru_RU-{name}-medium.onnx";cfg=pathlib.Path(str(model)+".json")
assert (sha(model),sha(cfg))==PIN[name]
t=time.perf_counter();voice=PiperVoice.load(model,config_path=cfg,use_cuda=False);load=(time.perf_counter()-t)*1000
phrases=["Здравствуйте. Сегодня мы повторим правило английского языка.","После вспомогательного глагола в прошедшем времени используется начальная форма. Попробуйте ещё раз.","Артикль выбирается по первому звуку следующего слова, а не только по написанию. Сначала прочитайте пример, затем объясните свой выбор и повторите предложение самостоятельно."]
rows=[]
for i,p in enumerate(phrases):
    wav=e/f"sample-{i}.wav";start=time.perf_counter()
    with wave.open(str(wav),"wb") as w:voice.synthesize_wav(p,w)
    ms=(time.perf_counter()-start)*1000
    with wave.open(str(wav),"rb") as w:
        assert w.getframerate()==22050 and w.getnchannels()==1 and w.getsampwidth()==2
        n=w.getnframes();x=np.frombuffer(w.readframes(n),dtype="<i2");assert n>0 and np.any(x)
    sec=n/22050
    rows.append(dict(text=p,seconds=sec,wall_ms=ms,rtf=ms/(1000*sec),wav_sha256=sha(wav)))
(e/"benchmark.json").write_text(json.dumps(dict(scope="original Piper 1.5 CPU host diagnostic only; not Android or listening qualification",model=name,original_sha256=sha(model),config_sha256=sha(cfg),load_ms=load,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,rows=rows),ensure_ascii=False,indent=2),encoding="utf-8")
