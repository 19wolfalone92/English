"""Exact debug APK, actual UI and AudioRecord. Public human fixture injected via
official emulator microphone RPC. No transcript injection, no fake native events.
Not physical microphone evidence; fails closed if local-only debug interfaces unavailable."""
import sys, pathlib, time, subprocess, json, hashlib, re, urllib.request, os, configparser
import grpc, websocket, ipaddress
preflight=sys.argv[1]=='--preflight'
if preflight: out=pathlib.Path(sys.argv[2]);fixture=None
else: fixture,out=map(pathlib.Path,sys.argv[1:])
out.mkdir(exist_ok=True)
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
def authenticated_local_endpoint():
 # Read only live discovery metadata for this exact AVD. Never emit token or raw INI.
 roots={pathlib.Path(os.environ.get('XDG_RUNTIME_DIR',f'/run/user/{os.getuid()}'))/'avd'/'running',
        pathlib.Path.home()/'.android'/'avd'/'running',
        pathlib.Path(os.environ.get('ANDROID_USER_HOME',str(pathlib.Path.home()/'.android')))/'avd'/'running'}
 expected_pid=int((out/'emulator.pid').read_text().strip())
 candidates={}
 for root in roots:
  for f in root.glob('pid_*.ini'):
   if not re.fullmatch(r'pid_\d+\.ini',f.name):continue
   n=int(f.stem.split('_')[1])
   try:
    cmd=pathlib.Path(f'/proc/{n}/cmdline').read_bytes().split(b'\0')
    if n!=expected_pid and not any(b'qemu-system' in x for x in cmd):continue
    if b'wolfie16k' not in cmd and b'@wolfie16k' not in cmd and n!=expected_pid:continue
    parser=configparser.ConfigParser(interpolation=None);parser.read_string('[emulator]\n'+f.read_text());entry=parser['emulator']
    port=int(entry.get('grpc.port','0'));token=entry.get('grpc.token','')
    if 1024<=port<=65535 and token:candidates[n]=(port,token)
   except (OSError,ValueError,configparser.Error):continue
 assert len(candidates)==1,'Expected exactly one live authenticated emulator advertisement'
 proc,(port,token)=next(iter(candidates.items()))
 # Exact port, including IPv4-mapped IPv6 loopback. Reject wildcard/public binding.
 rows=[]
 for line in subprocess.check_output(['ss','-ltnp'],text=True).splitlines()[1:]:
  fields=line.split()
  if len(fields)<5 or not fields[3].endswith(':'+str(port)):continue
  address=fields[3].rsplit(':',1)[0].strip('[]')
  try:
   ip=ipaddress.ip_address(address)
   loop=ip.is_loopback or (isinstance(ip,ipaddress.IPv6Address) and ip.ipv4_mapped is not None and ip.ipv4_mapped.is_loopback)
  except ValueError:loop=False
  rows.append((address,loop, bool(re.search(r'pid='+str(proc)+r'(?:,|\))',line))))
 assert rows and all(loop and owns for _,loop,owns in rows),'gRPC listener must be local and owned by discovered emulator'
 # Verify rejected unauthenticated RPC and successful authenticated read-only status.
 channel=grpc.insecure_channel('127.0.0.1:'+str(port))
 try:
  grpc.channel_ready_future(channel).result(timeout=10)
  status=channel.unary_unary('/android.emulation.control.EmulatorController/getStatus',request_serializer=lambda x:x,response_deserializer=lambda x:x)
  try:status(b'',timeout=5)
  except grpc.RpcError as e:assert e.code() in (grpc.StatusCode.UNAUTHENTICATED,grpc.StatusCode.PERMISSION_DENIED),'Unexpected unauthenticated status'
  else:raise AssertionError('Unauthenticated status accepted')
  assert status(b'',timeout=5,metadata=(('authorization','Bearer '+token),)),'Authenticated status empty'
 finally:channel.close()
 (out/'grpc-safety.json').write_text(json.dumps(dict(port=port,process=proc,loopback_only=True,authenticated=True,unauthenticated_rejected=True),indent=2))
 return port,token
port,token=authenticated_local_endpoint()
if preflight:print('Verified live local authenticated emulator gRPC');sys.exit(0)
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
def inject_grpc():
 pcm=fixture.read_bytes();assert 3200<=len(pcm)<=896000 and len(pcm)%2==0
 # Official AudioFormat fields: samplingRate=1, channels=2 (Mono=0),
 # format=3 (AUD_FMT_S16=1), mode=4 (blocking=0). AudioPacket format=1, audio=3.
 fmt=num(1,16000)+num(3,1)
 data=bytes(9600)+pcm+bytes(9600)
 def packets():
  for i in range(0,len(data),640):yield raw(1,fmt)+raw(3,data[i:i+640])
 channel=grpc.insecure_channel('127.0.0.1:'+str(port))
 try:
  grpc.channel_ready_future(channel).result(timeout=10)
  call=channel.stream_unary('/android.emulation.control.EmulatorController/injectAudio',request_serializer=lambda x:x,response_deserializer=lambda x:x)
  start=time.monotonic();response=call(packets(),timeout=35,metadata=(('authorization','Bearer '+token),))
  return dict(fixture_sha256=hashlib.sha256(pcm).hexdigest(),fixture_seconds=len(pcm)/32000,elapsed_seconds=time.monotonic()-start,grpc_success=True)
 finally:channel.close()
def inject_pulse():
 pcm=fixture.read_bytes();assert 3200<=len(pcm)<=896000 and len(pcm)%2==0
 assert subprocess.check_output(['pactl','get-default-source'],text=True).strip()=='wolfie_fixture.monitor'
 sources=subprocess.check_output(['pactl','list','short','sources'],text=True)
 assert {l.split()[1] for l in sources.splitlines()}=={'wolfie_fixture.monitor','wolfie_output.monitor'}
 # Require the emulator host capture stream to exist and use our isolated source.
 source_id=next(l.split()[0] for l in sources.splitlines() if l.split()[1]=='wolfie_fixture.monitor')
 def connected():
  r=subprocess.check_output(['pactl','list','short','source-outputs'],text=True)
  return r if any(l.split()[1]==source_id for l in r.splitlines()) else None
 outputs=wait(connected,10)
 (out/'pulse-active-recording.txt').write_text(outputs)
 # Do not route a physical device or arbitrary host sound to the emulator.
 start=time.monotonic()
 subprocess.run(['pacat','--playback','--raw','--format=s16le','--rate=16000','--channels=1','--device=wolfie_fixture','--latency-msec=40'],input=bytes(16000)+pcm+bytes(16000),check=True,timeout=40)
 elapsed=time.monotonic()-start
 assert elapsed>=len(pcm)/32000*.8,elapsed
 return dict(fixture_sha256=hashlib.sha256(pcm).hexdigest(),fixture_seconds=len(pcm)/32000,elapsed_seconds=elapsed,transport='isolated PulseAudio monitor; real AudioRecord',host_virtual_only=True)
def inject():
 return inject_pulse() if os.environ.get('WOLFIE_AUDIO_TRANSPORT')=='pulse' else inject_grpc()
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
 (out/'transcript.txt').write_text(str(transcript))
 (out/'injection-metrics.json').write_text(json.dumps(metrics,indent=2))
 assert isinstance(transcript,str) and 'gospel' in transcript.lower(),repr(transcript)
 js("document.querySelector('#voice-topic').value='Why do we choose a and an by sound?';true")
 click('voice-process');state('complete',240)
 saved=json.loads(js("WolfieAndroid.loadProgress()"))['voiceLast']
 assert saved['transcript']==transcript and saved['status']=='ungraded' and saved['source'] in ('rule:article-sound','rule:phonetic-article'),saved
 metrics.update(scope='actual AudioRecord path from virtual Android microphone, real public human PCM, no physical Samsung mic',transcript=transcript,source=saved['source'],proposal=saved['proposal'],saved_at=saved['at'],complete=True)
 (out/'virtual-mic-result.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2));print(json.dumps(metrics,ensure_ascii=False))
finally:ws.close()
