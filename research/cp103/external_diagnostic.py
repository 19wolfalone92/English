"""Non-commercial external JFLEG diagnostic. No raw corpus text/outputs published in public CI logs.
Exact overlap against all synthetic source/reference strings plus conservative token trigram
near-duplicate filter; real document IDs/pretraining overlap unavailable. Not final exam."""
import json,re,hashlib,sys,subprocess,time,shutil,collections
from pathlib import Path
import coverage as cv
import cp101_common as c
import lt_corroboration as lt
def key(s):return ' '.join(re.findall(r"\w+|[^\w\s]",s.casefold()))
def grams(s):
 w=key(s).split();return set(zip(w,w[1:],w[2:]))
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def run():
 jf=Path('jfleg');assert subprocess.check_output(['git','-C',str(jf),'rev-parse','HEAD'],text=True).strip()=='ee06ff806a208aba815ac45313f4e750a48330a5'
 readme=(jf/'README.md').read_text();assert 'Attribution-NonCommercial-ShareAlike 4.0 International License' in readme
 files=[jf/'dev/dev.src']+[jf/f'dev/dev.ref{i}' for i in range(4)]
 vals=[p.read_text().splitlines() for p in files];assert all(len(x)==754 for x in vals)
 known=set()
 for sp in ('train','valid','test'):
  for r in c.synthetic(sp):known.update((key(r['source']),key(r['target'])))
  for r in c.semantic_training_rows(sp):known.update((key(r['source']),key(r['proposal'])))
 old=json.loads(Path('research/cp102/evidence/dual_diagnostic.json').read_text())['rows']
 for r in old:known.update(key(x) for x in [r['source']]+r['references'])
 for f,s,refs in cv.FRESH:known.update(key(x) for x in [s]+refs)
 known.update(key(x) for s,t in cv.du.SAFETY+cv.EXTRA for x in [s,t])
 # Prior multi-turn context sources/targets added from CP102 context cases.
 known.update(key(x) for x in ['Maya took it from the desk.','This ticket is hers.','Do not close F11 before the test ends.','The threshold is -5 A, not +5 A.','K11 must remain open until F11 closes.','The delay is 20 ms, not 20 s.'])
 kg=[g for k in known if (g:=grams(k))]
 exclusion=collections.Counter();eligible=[];seen=set()
 for i,parts in enumerate(zip(*vals)):
  keys=[key(x) for x in parts]
  if any(k in known for k in keys):exclusion['exact']+=1;continue
  if keys[0] in seen:exclusion['duplicate_external_source']+=1;continue
  seen.add(keys[0])
  if any((g:=grams(x)) and any(len(g&h)/len(g|h)>=.7 for h in kg) for x in parts):exclusion['near_trigram']+=1;continue
  eligible.append((i,parts))
 # Prespecified bounded, deterministic evenly spaced subset, no metric-based choice.
 ix=[(j*len(eligible))//24 for j in range(24)];assert len(set(ix))==24
 rs=[]
 for j in ix:
  i,parts=eligible[j]
  s,*refs=parts
  # Ambiguous clean cases are tracked but not classified as independent gold.
  rs.append(dict(id=f'jfleg-dev-{i:04d}',family='unknown-external',document_id=None,source=s,references=refs,split='external-diagnostic'))
 manifest=dict(source='https://github.com/keisks/jfleg',revision='ee06ff806a208aba815ac45313f4e750a48330a5',license='CC-BY-NC-SA-4.0',readme_sha256=cv.sha(jf/'README.md'),files={str(p.relative_to(jf)):cv.sha(p) for p in files},n=754,known_normalized_strings=len(known),excluded=dict(exclusion),eligible=len(eligible),sample_indices=[r['id'] for r in rs],scope='external human references; exact and trigram screen only; document/family and pretraining unknown; no training or tuning; no raw redistribution')
 print('CP103_EXTERNAL_MANIFEST '+json.dumps(manifest,sort_keys=True),flush=True)
 jar=Path(sys.argv[1]).resolve();port=8094;proc=subprocess.Popen(['java','-Xmx2g','-cp',str(jar),'org.languagetool.server.HTTPServer','--port',str(port)],cwd=jar.parent,stdout=subprocess.DEVNULL,stderr=sys.stderr)
 try:
  for _ in range(60):
   if proc.poll() is not None:raise RuntimeError('LanguageTool stopped')
   try:lt.request(port,'languages');break
   except Exception:time.sleep(1)
  else:raise RuntimeError('LanguageTool unavailable')
  from huggingface_hub import hf_hub_download
  base=Path('cp103-base');base.mkdir(exist_ok=True)
  for name,expected in c.T5_SHA.items():
   p=Path(hf_hub_download(c.T5_ID,name,revision=c.T5_REV));assert c.sha(p)==expected;shutil.copyfile(p,base/name)
  model=c.OrtT5(base);cv.evaluate(rs,model,port,'external')
  fields=('t5','cp102','greedy_checked','beam_checked','pool_checked')
  def measures(field):
   return dict(n=len(rs),exact_any_reference=sum(cv.norm(r[field]) in {cv.norm(x) for x in r['references']} for r in rs),changed=sum(cv.norm(r[field])!=cv.norm(r['source']) for r in rs),unchanged=sum(cv.norm(r[field])==cv.norm(r['source']) for r in rs))
  for r in rs:print('CP103_EXTERNAL_ROW '+json.dumps(dict(id=r['id'],source_sha256=sha(r['source']),reference_sha256=[sha(x) for x in r['references']],output_sha256={f:sha(r[f]) for f in fields},exact_any_reference={f:cv.norm(r[f]) in {cv.norm(x) for x in r['references']} for f in fields},changed={f:cv.norm(r[f])!=cv.norm(r['source']) for f in fields},error=bool(r['error'])),sort_keys=True),flush=True)
  print('CP103_EXTERNAL_SUMMARY '+json.dumps(dict(metrics={f:measures(f) for f in fields},n=len(rs),inference_errors=sum(bool(r['error']) for r in rs),scope='exact match to any human reference, not official GLEU/M2, no semantic or clean-rate claims'),sort_keys=True),flush=True)
 finally:proc.terminate();proc.wait(timeout=20)
if __name__=='__main__':run()
