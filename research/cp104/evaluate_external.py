"""CP104 external-only runner. Model/acceptance code imported unchanged from CP103.
Noncommercial diagnostics; corpus-derived data CC BY-NC-SA 4.0.
No independent-final assertions; no training, tuning, or product changes.
"""
import argparse, collections, difflib, hashlib, json, os, re, shutil, subprocess, sys, time, unicodedata
from pathlib import Path
from nltk.tokenize import TreebankWordDetokenizer
import coverage as cv
import construction_proof as sx
import cp101_common as c
import lt_corroboration as lt
import external_diagnostic as oldext
P=Path('research/cp104/protocol.json')
F=('t5','cp102','syntax_independent')
PROTOCOL=json.loads(P.read_text())
JF=Path('jfleg')
CW=Path('cweb')
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def sha(p):return sha_bytes(Path(p).read_bytes())
def digest(o):return sha_bytes(json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def write(p,o):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_suffix(p.suffix+'.tmp')
 with tmp.open('w',encoding='utf-8') as f:json.dump(o,f,ensure_ascii=False,sort_keys=True);f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)
def log(k,x):print(k+' '+json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')),flush=True)
def nfc(s):return ' '.join(unicodedata.normalize('NFC',s).strip().split())
def key(s):return oldext.key(unicodedata.normalize('NFKC',s))
def grams(s):return oldext.grams(key(s))
def getref(p):return subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
def known_data():
 raw=set()
 for sp in ('train','valid','test'):
  for r in c.synthetic(sp):raw.update([r['source'],r['target']])
  for r in c.semantic_training_rows(sp):raw.update([r['source'],r['proposal']])
 old=json.loads(Path('research/cp102/evidence/dual_diagnostic.json').read_text())['rows']
 for r in old:raw.update([r['source']]+r['references'])
 for f,s,refs in cv.FRESH:raw.update([s]+refs)
 raw.update(x for s,t in cv.du.SAFETY+cv.EXTRA for x in (s,t))
 raw.update(['Maya took it from the desk.','This ticket is hers.','Do not close F11 before the test ends.','The threshold is -5 A, not +5 A.','K11 must remain open until F11 closes.','The delay is 20 ms, not 20 s.'])
 prior=len({oldext.key(x) for x in raw})
 assert prior==1633,prior
 for f,s,refs in sx.FRESH:raw.update([s]+refs)
 # Add original model outputs, not just sources/reference labels. No blind-review labels read.
 for f in ('calibration','development','cp102_fresh','cp103_fresh'):
  for r in json.loads(Path(f'research/cp103/evidence/{f}.json').read_text())['rows']:
   raw.update([r['source']]+r['references']+[r[k] for k in ('t5','cp102','pool_checked')]+r['pool'])
 for r in json.loads(Path('research/cp103/evidence/syntax_fresh32.json').read_text())['raw_fresh']:
  raw.update([r['source']]+r['references']+[r[k] for k in ('t5','cp102','syntax_independent')]+r['pool'])
 return raw,prior
def jfleg_part(part):
 files=[JF/f'{part}/{part}.src']+[JF/f'{part}/{part}.ref{i}' for i in range(4)]
 vals=[p.read_text(encoding='utf-8').splitlines() for p in files]
 n=754 if part=='dev' else 747
 assert all(len(x)==n for x in vals)
 return list(zip(*vals)),{str(p.relative_to(JF)):sha(p) for p in files}
class Overlap:
 def __init__(self,raw):
  self.exact={nfc(s) for s in raw};self.norm={key(s) for s in raw};self.g=[grams(s) for s in sorted(self.norm)];self.index=collections.defaultdict(list)
  for i,g in enumerate(self.g):
   for t in g:self.index[t].append(i)
 def reason(self,parts):
  if any(nfc(s) in self.exact for s in parts):return 'known-exact'
  if any(key(s) in self.norm for s in parts):return 'known-normalized'
  for s in parts:
   g=grams(s)
   if not g:continue
   ids=set(i for t in g for i in self.index.get(t,[]))
   if any(len(g&self.g[i])/len(g|self.g[i])>=.70 for i in ids):return 'known-near-trigram'
  return None
def m2_rows(path,domain):
 detok=TreebankWordDetokenizer().detokenize
 rows=[]
 blocks=Path(path).read_text(encoding='utf-8').strip().split('\n\n')
 for i,block in enumerate(blocks):
  lines=block.splitlines();assert lines and lines[0].startswith('S '),(path,i)
  tokens=lines[0][2:].split();edits=collections.defaultdict(list);categories=set()
  for l in lines[1:]:
   if not l.startswith('A '):continue
   v=l[2:].split('|||');a,b=map(int,v[0].split());ann=v[-1]
   edits[ann]
   if a>=0 and v[1] not in ('noop','UNK','Um'):
    edits[ann].append((a,b,v[2],v[1]));categories.add(v[1])
  refs=[]
  for ann,es in sorted(edits.items()):
   t=tokens.copy()
   for a,b,z,cat in sorted(es,key=lambda e:(e[0],e[1]),reverse=True):
    assert 0<=a<=b<=len(tokens)
    t[a:b]=z.split() if z!='-NONE-' else []
   refs.append(detok(t))
  if not refs:refs=[detok(tokens)]
  rows.append(dict(id=f'cweb-{domain}-{i:05d}',family='external-unclassified',domain=domain,document_id=None,source=detok(tokens),references=refs,gold_categories=sorted(categories),gold_m2=block+'\n\n',gold_tokens=' '.join(tokens),annotator_count=len(edits),split='external-diagnostic'))
 return rows
def family(r):
 # Frozen reference-based proxy, not a model's own predicted class.
 s=r['source'];a=re.findall(r"[a-z]+",s.lower());kinds=set()
 pron={'i':'me','he':'him','she':'her','we':'us','they':'them'}
 for ref in r['references']:
  b=re.findall(r"[a-z]+",ref.lower())
  if a==b:continue
  for op,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes():
   if op=='replace' and j-i==l-k==1:
    if pron.get(a[i])==b[k]:kinds.add('object-case')
    if {a[i],b[k]}=={'so','such'}:kinds.add('so-such')
  if len(a)==len(b) and sorted(a)==sorted(b):
   for i in range(len(a)-1):
    if a[:i]+[a[i+1],a[i]]+a[i+2:]==b:
     if 'enough' in a[i:i+2]:kinds.add('enough-position')
     if i and a[i-1] in sx.PHRASAL and a[i] in sx.PHRASAL[a[i-1]] and a[i+1] in {'me','you','him','her','it','us','them'}:kinds.add('particle-object')
 return sorted(kinds)
def clean(r):
 hits=sum(nfc(r['source'])==nfc(x) for x in r['references'])
 return 'all-unchanged' if hits==len(r['references']) else 'all-different' if hits==0 else 'mixed'
def select(mode,out):
 assert getref(JF)==PROTOCOL['jfleg']['revision']
 assert 'Attribution-NonCommercial-ShareAlike 4.0 International License' in (JF/'README.md').read_text()
 dev,dh=jfleg_part('dev');test,th=jfleg_part('test')
 original={'dev/dev.src':'4a0e8b86d18a1058460ff0a592dac1ba68986d135256efbd27e997ac43f295f8','dev/dev.ref0':'adea6287c6e2240b7777e63cd56f8e228e742bbfb42c5152bc0bd2bc91f4e53e','dev/dev.ref1':'d40d56ec7468ddab03fdcca97065ab3f9d391d749dbc7097b7c777a19ce4242e','dev/dev.ref2':'b070691d633e0c4143d96ba21299ae71cb126086517d2970df47420842067793','dev/dev.ref3':'9187fd834693fa77d07957991282d32d61ff84a207c25cbfab318c871bacdbc4'}
 assert dh==original
 raw,prior=known_data();prev=set(PROTOCOL['jfleg']['previously_measured'])
 raw.update(x for tup in test for x in tup)
 raw.update(x for i in prev for x in dev[i])
 meta=dict(mode=mode,protocol_sha256=sha(P),known_original_1633=prior,excluded_jfleg_prior24=sorted(prev),jfleg_dev_files=dh,jfleg_test_files=th,jfleg_readme_sha256=sha(JF/'README.md'),gleu_sha256=sha(JF/'eval/gleu.py'),provenance='JFLEG dev previously included in CP100 research validation; JFLEG test excluded; source documents and model pretraining overlap unknown',license='CC-BY-NC-SA-4.0')
 groups={}
 if mode=='jfleg':
  groups['jfleg']=[dict(id=f'jfleg-dev-{i:04d}',family='external-unclassified',domain='jfleg',document_id=None,source=t[0],references=list(t[1:]),split='external-diagnostic',prior24=i in prev) for i,t in enumerate(dev)]
 else:
  assert getref(CW)==PROTOCOL['cweb']['revision']
  assert 'Attribution-NonCommercial-ShareAlike 4.0 International License' in (CW/'README.md').read_text()
  raw.update(x for tup in dev for x in tup)
  meta['cweb_readme_sha256']=sha(CW/'README.md');meta['cweb_files']={}
  for domain in ('G','S'):
   p=CW/f'data/m2/CWEB-{domain}.test.m2';assert p.is_file()
   groups[domain]=m2_rows(p,domain)
   meta['cweb_files'][str(p.relative_to(CW))]=sha(p)
   assert any(r['annotator_count']>=2 for r in groups[domain]),'Combined M2 expected'
   dp=CW/f'data/m2/CWEB-{domain}.dev.m2'
   if dp.exists():
    dr=m2_rows(dp,domain)
    raw.update(x for r in dr for x in [r['source']]+r['references'])
    meta['cweb_files'][str(dp.relative_to(CW))]=sha(dp)
  meta['cweb_origin']='published website-based test, no document identifiers in selected M2; dev text screened if present; prior model training unknown'
 overlap=Overlap(raw);meta['known_exact']=len(overlap.exact);meta['known_normalized']=len(overlap.norm)
 seen=set();selected=[];exclusions=[];stats={}
 for domain,rs in groups.items():
  eligible=[];counts=collections.Counter()
  for r in rs:
   k=key(r['source'])
   why='previously-measured-24' if r.get('prior24') else overlap.reason([r['source']]+r['references'])
   if not why and k in seen:why='duplicate-external-source'
   if not why:
    seen.add(k);eligible.append(r)
   else:
    counts[why]+=1;exclusions.append(dict(id=r['id'],reason=why,source_sha256=sha_bytes(r['source'].encode())))
  if mode=='jfleg':chosen=eligible[:PROTOCOL['jfleg']['limit']]
  else:chosen=[eligible[j*len(eligible)//min(96,len(eligible))] for j in range(min(96,len(eligible)))]
  ids={r['id'] for r in chosen}
  for r in eligible:
   if r['id'] not in ids:exclusions.append(dict(id=r['id'],reason='prespecified-sample-limit',source_sha256=sha_bytes(r['source'].encode())))
  for r in chosen:r['target_families']=family(r);r['family']='target-proxy' if r['target_families'] else 'non-target-proxy';r['clean_proxy']=clean(r)
  selected.extend(chosen);stats[domain]=dict(total=len(rs),eligible=len(eligible),selected=len(chosen),excluded=dict(counts),sample_excluded=len(eligible)-len(chosen))
 assert selected
 manifest={**meta,'groups':stats,'selected':[dict(id=r['id'],source_sha256=sha_bytes(r['source'].encode()),references_sha256=[sha_bytes(x.encode()) for x in r['references']],domain=r['domain'],family=r['family'],target_families=r['target_families'],clean_proxy=r['clean_proxy']) for r in selected],'exclusions':exclusions}
 write(out/'manifest.json',manifest);log('CP104_MANIFEST',manifest)
 return selected,manifest
def verify_frozen():
 for p,h in PROTOCOL['code_sha256'].items():assert sha(p)==h,(p,sha(p),h)
 assert getref(Path('cp102-product'))==PROTOCOL['policy']['application']
 receipt={'head':getref(Path('.')),'tree':subprocess.check_output(['git','rev-parse','HEAD^{tree}'],text=True).strip(),'parent':PROTOCOL['parent'],'protocol_sha256':sha(P),'runner_sha256':sha(__file__),'code_sha256':PROTOCOL['code_sha256'],'python':sys.version,'node':subprocess.check_output(['node','--version'],text=True).strip(),'java':subprocess.run(['java','-version'],capture_output=True,text=True).stderr,'pip_freeze':subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True).splitlines()}
 log('CP104_RUNTIME',receipt)
 return receipt
def safety():
 neg=[dict(source=s,proposal=t,anchor_blocked=not cv.safe(s,t),syntax_proposals=sx.proofs(s)) for s,t in cv.du.SAFETY+cv.EXTRA]
 assert len(neg)==30 and all(x['anchor_blocked'] and not x['syntax_proposals'] for x in neg)
 assert cv.safe('The relay F11 are ready at 230 V.','The relay F11 is ready at 230 V.')
 for r in neg:log('CP104_SAFETY',r)
 return {'blocked':30,'n':30,'positive':1}
def infer(rs,manifest,out,jar):
 # Durable on runner; restore identical validated row receipts from a saved log
 # projection in research/cp104/resume/<mode>.jsonl on a fresh runner.
 path=out/'rows.jsonl';resume=Path('research/cp104/resume')/(manifest['mode']+'.jsonl')
 if resume.exists() and not path.exists():shutil.copyfile(resume,path)
 mh=digest(manifest);old={}
 if path.exists():
  for l in path.read_text().splitlines():
   r=json.loads(l);assert r['manifest_digest']==mh and r['row_digest']==digest({k:v for k,v in r.items() if k!='row_digest'})
   assert r['id'] not in old;old[r['id']]=r
 by={r['id']:r for r in rs}
 for id,r in old.items():
  assert id in by and all(r[k]==by[id][k] for k in ('source','references','domain','family','clean_proxy'))
 remain=[r for r in rs if r['id'] not in old]
 log('CP104_RESUME',dict(completed=len(old),remaining=len(remain),manifest_digest=mh))
 if remain:
  port=8095;proc=subprocess.Popen(['java','-Xmx2g','-cp',str(jar),'org.languagetool.server.HTTPServer','--port',str(port)],cwd=jar.parent,stdout=subprocess.DEVNULL,stderr=sys.stderr)
  try:
   for _ in range(60):
    if proc.poll() is not None:raise RuntimeError('LanguageTool stopped')
    try:lt.request(port,'languages');break
    except Exception:time.sleep(1)
   else:raise RuntimeError('LanguageTool unavailable')
   from huggingface_hub import hf_hub_download
   base=Path('cp104-base');base.mkdir(exist_ok=True)
   for name,expected in c.T5_SHA.items():
    p=Path(hf_hub_download(c.T5_ID,name,revision=c.T5_REV));assert c.sha(p)==expected;shutil.copyfile(p,base/name)
   model=c.OrtT5(base)
   for i in range(0,len(remain),16):
    batch=remain[i:i+16]
    cv.evaluate(batch,model,port,'cp104-'+str(i))
    sx.compare(batch)
    for r in batch:
     for field in ('cp102','syntax_independent'):assert cv.safe(r['source'],r[field])
     # Complete original output, candidates, checker proofs, errors and source/refs; no inferred expert labels.
     rr={k:r[k] for k in ('id','source','references','domain','family','target_families','clean_proxy','t5','cp102','syntax_independent','error','beam_raw','beam_error','lt_matches','lt_proposals','candidate_checks','cp102_reason','syntax_proposals','syntax_independent_reason')}
     rr['manifest_digest']=mh;rr['row_digest']=digest(rr)
     with path.open('a',encoding='utf-8') as f:f.write(json.dumps(rr,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');f.flush();os.fsync(f.fileno())
     old[rr['id']]=rr;log('CP104_ROW',rr)
    log('CP104_PROGRESS',dict(completed=len(old),total=len(rs),checkpoint_sha256=sha(path)))
  finally:proc.terminate();proc.wait(timeout=20)
 assert len(old)==len(rs)
 return [{**r,**old[r['id']]} for r in rs]
def counters(rs,field):
 out={}
 for name,subset in [('all',rs),('target-proxy',[r for r in rs if r['family']=='target-proxy']),('non-target-proxy',[r for r in rs if r['family']=='non-target-proxy'])]+[(k,[r for r in rs if r['clean_proxy']==k]) for k in ('all-unchanged','all-different','mixed')]:
  changes=[r for r in subset if nfc(r[field])!=nfc(r['source'])]
  match=lambda r:nfc(r[field]) in {nfc(x) for x in r['references']}
  out[name]=dict(n=len(subset),changed=len(changes),unchanged=len(subset)-len(changes),changed_reference_match=sum(match(r) for r in changes),changed_unmatched=sum(not match(r) for r in changes),any_reference_match=sum(match(r) for r in subset),all_refs_different_unchanged=sum(r['clean_proxy']=='all-different' and nfc(r[field])==nfc(r['source']) for r in subset),all_refs_unchanged_changed=sum(r['clean_proxy']=='all-unchanged' and nfc(r[field])!=nfc(r['source']) for r in subset))
 return out
def lines(p,ss):Path(p).write_text(''.join(s.replace('\r',' ').replace('\n',' ')+'\n' for s in ss),encoding='utf-8')
def metrics_jfleg(rs,out):
 results={}
 for name,subset in [('all',rs),('target-proxy',[r for r in rs if r['family']=='target-proxy']),('non-target-proxy',[r for r in rs if r['family']=='non-target-proxy'])]:
  if not subset:continue
  dr=out/name;dr.mkdir(exist_ok=True);src=dr/'source.txt';lines(src,[r['source'] for r in subset])
  refs=[dr/f'ref{i}.txt' for i in range(4)]
  for i,p in enumerate(refs):lines(p,[r['references'][i] for r in subset])
  fields=('source',)+F;hyp=[dr/(f+'.hyp') for f in fields]
  for f,p in zip(fields,hyp):lines(p,[r[f] for r in subset])
  cmd=[sys.executable,str(JF/'eval/gleu.py'),'-r',*[str(x) for x in refs],'-s',str(src),'--hyp',*[str(x) for x in hyp],'-n','4','--iter','500']
  raw=subprocess.check_output(cmd,text=True);(dr/'gleu.log').write_text(raw);results[name]={'n':len(subset),'raw':raw,'command':cmd}
 return results
def metrics_cweb(rs,out):
 import errant
 annotator=errant.load('en')
 results={}
 for name,subset in [('all',rs)]+[(x,[r for r in rs if r['domain']==x]) for x in ('G','S')]+[(x,[r for r in rs if r['family']==x]) for x in ('target-proxy','non-target-proxy')]:
  if not subset:continue
  dr=out/name;dr.mkdir(exist_ok=True);orig=dr/'source.tok';gold=dr/'gold.m2';lines(orig,[r['gold_tokens'] for r in subset]);gold.write_text(''.join(r['gold_m2'] for r in subset),encoding='utf-8')
  scores={}
  for f in F:
   hyp=dr/(f+'.tok')
   lines(hyp,[r['gold_tokens'] if r[f]==r['source'] else ' '.join(t.text for t in annotator.parse(r[f],tokenise=True)) for r in subset])
   m2=dr/(f+'.m2');cmd=['errant_parallel','-orig',str(orig),'-cor',str(hyp),'-out',str(m2)]
   subprocess.run(cmd,check=True)
   score=['errant_compare','-hyp',str(m2),'-ref',str(gold)]
   raw=subprocess.check_output(score,text=True);cat=subprocess.check_output(score+['-cat','3'],text=True)
   (dr/(f+'.score.log')).write_text(raw+cat);scores[f]={'raw':raw,'category_raw':cat,'hyp_m2_sha256':sha(m2),'commands':[cmd,score,score+['-cat','3']]}
  results[name]={'n':len(subset),'gold_m2_sha256':sha(gold),'scores':scores}
 return results
def run():
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=('jfleg','cweb'));ap.add_argument('jar');args=ap.parse_args();out=Path('cp104-out')/args.mode;out.mkdir(parents=True,exist_ok=True)
 runtime=verify_frozen();safety_result=safety();rs,manifest=select(args.mode,out)
 print('DATA NOTICE: JFLEG Napoles/Sakaguchi/Tetreault EACL 2017, Heilman et al. ACL 2014; CWEB Flachs et al. EMNLP 2020; CC BY-NC-SA 4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/; research diagnostic only, derived rows are not product content.',flush=True)
 rows=infer(rs,manifest,out,Path(args.jar).resolve())
 metrics=metrics_jfleg(rows,out) if args.mode=='jfleg' else metrics_cweb(rows,out)
 summary=dict(mode=args.mode,n=len(rows),safety=safety_result,manifest_digest=digest(manifest),rows_sha256=sha(out/'rows.jsonl'),inference_errors=sum(bool(r['error']) for r in rows),beam_errors=sum(bool(r['beam_error']) for r in rows),counts={f:counters(rows,f) for f in F},official=metrics,scope='reference matches and reference-disagreement only; no human harm or meaning judgments')
 write(out/'summary.json',summary);log('CP104_SUMMARY',summary)
if __name__=='__main__':run()
