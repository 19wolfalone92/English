"""Score-only recovery of all 730 completed original inference rows.
Use unmodified upstream GLEU with its integer defaults n=4, iter=500.
No model loading or repeated inference."""
import json,sys,subprocess
from pathlib import Path
import evaluate_external as e
def run():
 out=Path('cp104-recovery');out.mkdir(exist_ok=True)
 rt=e.verify_frozen();safety=e.safety()
 rows,manifest=e.select('jfleg',out);mh=e.digest(manifest)
 base=Path('research/cp104/evidence/jfleg')
 data=b''.join(p.read_bytes() for p in sorted(base.glob('rows_*.jsonl')))
 assert e.sha_bytes(data)=='6982efeef113fa5af28ec7001d7cf46e03e1a360db56b47c4c924769c28dada0'
 recorded=json.loads(''.join(p.read_text() for p in sorted(base.glob('manifest_*.part'))))
 assert recorded==manifest and len(rows)==730
 saved=[json.loads(l) for l in data.decode().splitlines()]
 assert len(saved)==len(rows)==len(set(r['id'] for r in saved))
 for r,z in zip(rows,saved):
  assert z['manifest_digest']==mh and z['row_digest']==e.digest({k:v for k,v in z.items() if k!='row_digest'})
  assert all(r[k]==z[k] for k in ('id','source','references','domain','family','clean_proxy'))
  assert all(e.cv.safe(z['source'],z[f]) for f in ('cp102','syntax_independent'))
 rs=[{**r,**z} for r,z in zip(rows,saved)]
 e.log('CP104_RECOVERY',dict(restored=730,new_inference=0,rows_sha256=e.sha_bytes(data),manifest_digest=mh,upstream_gleu_sha256=e.sha(e.JF/'eval/gleu.py'),reason='upstream argparse leaves explicitly supplied --iter/-n as strings; use unchanged defaults'))
 scores={}
 for name,subset in [('all',rs),('target-proxy',[r for r in rs if r['family']=='target-proxy']),('non-target-proxy',[r for r in rs if r['family']=='non-target-proxy'])]:
  if not subset:continue
  dr=out/name;dr.mkdir(exist_ok=True);src=dr/'source.txt';e.lines(src,[r['source'] for r in subset])
  refs=[dr/f'ref{i}.txt' for i in range(4)]
  for i,p in enumerate(refs):e.lines(p,[r['references'][i] for r in subset])
  fields=('source',)+e.F;hyp=[dr/(f+'.hyp') for f in fields]
  for f,p in zip(fields,hyp):e.lines(p,[r[f] for r in subset])
  cmd=[sys.executable,str(e.JF/'eval/gleu.py'),'-r',*[str(x) for x in refs],'-s',str(src),'--hyp',*[str(x) for x in hyp]]
  raw=subprocess.check_output(cmd,text=True);(dr/'gleu.log').write_text(raw);scores[name]={'n':len(subset),'raw':raw,'command':cmd}
 summary=dict(mode='jfleg',n=len(rs),safety=safety,manifest_digest=mh,rows_sha256=e.sha_bytes(data),inference_errors=sum(bool(r['error']) for r in rs),beam_errors=sum(bool(r['beam_error']) for r in rs),counts={f:e.counters(rs,f) for f in e.F},official=scores,restored_rows=730,new_inference=0,scope='reference matches and reference-disagreement only; no human harm or meaning judgments')
 e.write(out/'summary.json',summary);e.log('CP104_SUMMARY',summary)
if __name__=='__main__':run()
