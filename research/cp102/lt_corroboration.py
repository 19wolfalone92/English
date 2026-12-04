"""Independent local LanguageTool corroboration, using saved actual T5 predictions.
No training. Machine-labelled calibration and disclosed development only."""
import json,sys,urllib.request,urllib.parse,time,subprocess
from pathlib import Path
import diagnostic as d
SOURCE=Path('research/cp102/evidence/baseline_diagnostic.json')
def request(port,path,data=None):
 req=urllib.request.Request(f'http://127.0.0.1:{port}/v2/{path}',data=urllib.parse.urlencode(data).encode() if data else None)
 with urllib.request.urlopen(req,timeout=40) as r:return json.load(r)
def metric(rows,field):
 copy=[]
 for r in rows:
  x=dict(r)
  # Explicit calibration-only correction of the single-reference defect.
  if r['id']=='calibration-007' and d.norm(r[field])=='They avoid travelling at night.':x[field]=x['target']
  if r['id']=='calibration-019' and d.norm(r[field])=='Last night, she ate dinner.':x[field]=x['target']
  copy.append(x)
 return d.metric(copy,field)
def decision(r,mode):
 s,z,h=r['source'],r['t5'],r['historical']
 if d.norm(h)!=d.norm(s) and d.anchors(s)==d.anchors(h):return h,'historical-safe'
 if mode=='historical':return s,'historical-abstain'
 if r['error']:return s,'inference-error'
 if d.norm(z)==d.norm(s):return s,'no-candidate'
 if d.anchors(s)!=d.anchors(z):return s,'technical-or-condition-anchor'
 if not r['screen_pass'] and (mode!='grammar-low-overlap' or set(r['screen_reasons'])!={'low-lexical-overlap'}):return s,'semantic-screen'
 proofs=[m for m in r['lt_matches'] if m['issueType']=='grammar' and any(d.norm(s[:m['offset']]+v+s[m['offset']+m['length']:])==d.norm(z) for v in m['replacements'])]
 if not proofs:return s,'no-independent-grammar-proof'
 return z,'lt-corroborated:'+proofs[0]['rule']
def run():
 jar=Path(sys.argv[1]).resolve();port=8091
 p=subprocess.Popen(['java','-Xmx2g','-cp',str(jar),'org.languagetool.server.HTTPServer','--port',str(port)],cwd=jar.parent,stdout=subprocess.DEVNULL,stderr=sys.stderr)
 try:
  for _ in range(60):
   if p.poll() is not None:raise RuntimeError('LanguageTool stopped')
   try:request(port,'languages');break
   except Exception:time.sleep(1)
  else:raise RuntimeError('LanguageTool unavailable')
  rs=json.loads(SOURCE.read_text())['rows'];assert len(rs)==58
  software=None
  for r in rs:
   response=request(port,'check',{'text':r['source'],'language':'en-US'})
   software=response.get('software');assert software and software['version']=='6.6'
   r['lt_matches']=[dict(rule=m['rule']['id'],issueType=m['rule'].get('issueType'),category=m['rule']['category']['id'],offset=m['offset'],length=m['length'],replacements=[x['value'] for x in m['replacements']]) for m in response['matches']]
  cal=[r for r in rs if r['split']=='calibration'];dev=[r for r in rs if r['split']=='development']
  modes=['historical','grammar-strict','grammar-low-overlap'];grid=[]
  for mode in modes:
   for r in cal:r['lt_output'],r['lt_reason']=decision(r,mode)
   grid.append(dict(mode=mode,**metric(cal,'lt_output')))
  feasible=[x for x in grid if x['precision'] is not None and x['precision']>=.6 and x['clean_changes']==0 and x['fp']==0 and x['tp']>=3]
  selected=max(feasible,key=lambda x:(x['recall'],-modes.index(x['mode'])))['mode'] if feasible else 'historical'
  for r in rs:r['lt_output'],r['lt_reason']=decision(r,selected)
  summary=dict(software=software,selected=selected,calibration=grid,calibration_reference_amendments={'calibration-007':'travelling is valid British spelling','calibration-019':'optional introductory comma'},development_reused=True,scope='independent rule engine, machine labels only; development was previously disclosed; no human final qualification',splits={sp:{f:metric(sub,f) for f in ('t5','historical','lt_output')} for sp,sub in [('calibration',cal),('development',dev)]})
  for r in rs:print('CP102_LT_ROW '+json.dumps({k:r[k] for k in ('id','lt_matches','lt_output','lt_reason')},ensure_ascii=False,sort_keys=True),flush=True)
  print('CP102_LT_SUMMARY '+json.dumps(summary,ensure_ascii=False,sort_keys=True),flush=True)
 finally:p.terminate();p.wait(timeout=20)
if __name__=='__main__':run()
