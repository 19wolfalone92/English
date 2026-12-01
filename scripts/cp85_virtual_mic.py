"""Exact debug APK, actual UI and AudioRecord. Public human fixture injected via
official emulator microphone RPC. No transcript injection, no fake native events.
Not physical microphone evidence; fails closed if local-only debug interfaces unavailable."""
import sys, pathlib, time, subprocess, json, hashlib, re, urllib.request, os, configparser
import grpc, websocket
fixture,out=map(pathlib.Path,sys.argv[1:]);out.mkdir(exist_ok=True)
def adb(*args):return subprocess.check_output(['adb',*args],text=True).strip()
def varint(n):
 b=bytearray()
 while n>127:b.append((n&127)|128);n>>=7
 b.append(n);return bytes(b)
def num(f,n):return varint(f<<3)+varint(n)
def raw(f,b):return varint((f<<3)|2)+varint(len(b))+b
def wait(fn,seconds=30):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  v=fn()
  if v:return v
  time.sleep(.25)
 raise TimeoutError('Condition not met')
pid=wait(lambda:adb('shell','pidof','com.wolfie.english').split()[0] if adb('shell','pidof','com.wolfie.english') else None)
socket=f'webview_devtools_remote_{pid}'
wait(lambda: socket in adb('shell','cat','/proc/net/unix'))
adb('forward','tcp:9222','localabstract:'+socket)
def target():
 try:
  with urllib.request.urlopen('http://127.0.0.1:9222/json/list',timeout=3) as r:
   pages=json.load(r)
  return next((x['webSocketDebuggerUrl'] for x in pages if x.get('url','').startswith('file:///android_asset/index.html')),None)
 except (OSError,ValueError):return None
url=wait(target,30)
assert url.startswith(('ws://localhost:9222/','ws://127.0.0.1:9222/')),url
ws=websocket.create_connection(url,timeout=10,suppress_origin=True)
seq=0
def js(expr):
 global seq
 seq+=1;ws.send(json.dumps(dict(id=seq,method='Runtime.evaluate',params=dict(expression=expr,returnByValue=True,awaitPromise=True))))
 while True:
  r=json.loads(ws.recv())
  if r.get('id')==seq:
   if 'error' in r or 'exceptionDetails' in r.get('result',{}):raise RuntimeError(str(r))
   return r['result']['result'].get('value')
def state(s,timeout=60):
 def poll():
  v=js("document.querySelector('#voice-tutor')?.dataset.voiceState")
  if v in ('failed','abstain','save-failed','cancelled') and v!=s:raise RuntimeError('Voice state '+str(v)+' '+str(js("document.querySelector('#voice-status')?.textContent")))
  return v==s
 wait(poll,timeout)
def click(id):assert js(f"(()=>{{const e=document.getElementById({json.dumps(id)});if(!e||e.disabled)return false;e.click();return true;}})()")
def inject():
 pcm=fixture.read_bytes();assert 3200<=len(pcm)<=896000 and len(pcm)%2==0
 # Official AudioFormat fields: samplingRate=1, channels=2 (Mono=0),
 # format=3 (AUD_FMT_S16=1), mode=4 (blocking=0). AudioPacket format=1, audio=3.
 fmt=num(1,16000)+num(3,1)
 data=bytes(9600)+pcm+bytes(9600)
 def packets():
  for i in range(0,len(data),640):yield raw(1,fmt)+raw(3,data[i:i+640])
 channel=grpc.insecure_channel('127.0.0.1:8556')
 try:
  grpc.channel_ready_future(channel).result(timeout=10)
  call=channel.stream_unary('/android.emulation.control.EmulatorController/injectAudio',request_serializer=lambda x:x,response_deserializer=lambda x:x)
  # Local emulator discovery only. Never print or persist the transient token.
  discovery=pathlib.Path(os.environ.get('XDG_RUNTIME_DIR',f'/run/user/{os.getuid()}'))/'avd'/'running'
  candidates=[]
  for file in discovery.glob('pid_*.ini'):
   parser=configparser.ConfigParser(interpolation=None)
   parser.read_string('[emulator]\n'+file.read_text())
   entry=parser['emulator']
   if entry.get('grpc.port')=='8556' and entry.get('grpc.token'):
    candidates.append(entry['grpc.token'])
  assert len(candidates)==1,'Expected one authenticated local emulator'
  start=time.monotonic();response=call(packets(),timeout=35,metadata=(('authorization','Bearer '+candidates[0]),))
  return dict(fixture_sha256=hashlib.sha256(pcm).hexdigest(),fixture_seconds=len(pcm)/32000,elapsed_seconds=time.monotonic()-start,grpc_success=True)
 finally:channel.close()
try:
 wait(lambda:js("document.readyState==='complete' && !!document.querySelector('#local-tools-button') && !!window.WOLFIE_LOCAL"),30)
 click('local-tools-button');state('ready')
 assert js("WolfieLocal.speechPackReady() && WolfieLocal.gecAvailable() && !!document.querySelector('#local-model-select').value")
 click('voice-record');state('recording')
 wait(lambda:js("document.querySelector('#voice-status').textContent.includes('Идёт запись Whisper')"),15)
 (out/'audio-recording-state.txt').write_text(adb('shell','dumpsys','media.audio_flinger'))
 metrics=inject()
 # No assignment to transcript: it must originate from the actual ASR path.
 time.sleep(.6);click('voice-end');state('recognized',90)
 transcript=js("document.querySelector('#voice-transcript').value")
 assert isinstance(transcript,str) and 'gospel' in transcript.lower(),repr(transcript)
 (out/'transcript.txt').write_text(transcript)
 js("document.querySelector('#voice-topic').value='Why do we choose a and an by sound?';true")
 click('voice-process');state('complete',240)
 saved=json.loads(js("WolfieAndroid.loadProgress()"))['voiceLast']
 assert saved['transcript']==transcript and saved['status']=='ungraded' and saved['source'] in ('rule:article-sound','rule:phonetic-article'),saved
 metrics.update(scope='actual AudioRecord path from virtual Android microphone, real public human PCM, no physical Samsung mic',transcript=transcript,source=saved['source'],proposal=saved['proposal'],saved_at=saved['at'],complete=True)
 (out/'virtual-mic-result.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2));print(json.dumps(metrics,ensure_ascii=False))
finally:ws.close()
