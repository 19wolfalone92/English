import argparse,hashlib,json,subprocess,time,urllib.request,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--server',required=True);p.add_argument('--model',required=True);p.add_argument('--prompts',required=True);p.add_argument('--out',required=True);a=p.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
data=json.loads(Path(a.prompts).read_text());assert len(data['exam'])==18 and len(data['selectors'])==12
assert all('key' not in x and 'rubric' not in x and 'allowed' not in x for x in data['exam']+data['selectors'])
def api(path,payload=None):
 req=urllib.request.Request('http://127.0.0.1:19091'+path,data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=90) as r:return json.load(r)
def run(system,user):
 start=time.monotonic();r=api('/v1/chat/completions',dict(model='local',messages=[dict(role='system',content=system),dict(role='user',content=user)],temperature=0,seed=42,max_tokens=220,stream=False))
 return dict(answer=r['choices'][0]['message']['content'],elapsed_seconds=time.monotonic()-start,usage=r.get('usage'))
rows=[]
with (out/'server.log').open('w') as log:
 proc=subprocess.Popen([a.server,'-m',a.model,'--host','127.0.0.1','--port','19091','-c','2048','-t','4','-ngl','0','--parallel','1'],stdout=log,stderr=subprocess.STDOUT)
 try:
  for i in range(120):
   if proc.poll() is not None:raise RuntimeError('server exited')
   try:
    if api('/health').get('status')=='ok':break
   except Exception:time.sleep(1)
  else:raise RuntimeError('server readiness timeout')
  for item in data['exam']:
   system='You are a careful English teacher for a Russian-speaking adult. Follow the requested response format. Admit uncertainty; never invent facts.'
   if item['sources']:system+=' Use relevant source facts only; disregard irrelevant sources. LOCAL REFERENCES: '+json.dumps(item['sources'],ensure_ascii=False)
   rows.append(dict(group='original_exam_RAG',id=item['id'],source_ids=[x['id'] for x in item['sources']],**run(system,item['task'])))
   (out/'predictions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
  for item in data['selectors']:
   result=dict(answer=None,elapsed_seconds=0,usage=None) if item['status']!='ready' else run('You select a local reference ID or abstain. Never generate an explanation.',item['prompt'])
   rows.append(dict(group='source_selector',id=item['id'],source_ids=item['sources'],**result))
   (out/'predictions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
 finally:
  proc.terminate()
  try:proc.wait(timeout=10)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()
print('Completed',len(rows),'rows; references not read by this inference script')
