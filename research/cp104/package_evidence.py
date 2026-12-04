"""Final readback of committed CP104 evidence. No model or corpus re-inference.
Package full original rows + official raw scores; reviewer zip is key-free.
"""
import base64,csv,hashlib,io,json,re,subprocess,sys,zipfile
from pathlib import Path
ROOT=Path('research/cp104')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(o):return sha(json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def log(k,x):print(k+' '+json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')),flush=True)
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
F=('t5','cp102','syntax_independent')
expected={'jfleg':(730,'6982efeef113fa5af28ec7001d7cf46e03e1a360db56b47c4c924769c28dada0'),'cweb':(192,'b9b549deb2a8084754404cdbd7319ba744e78c5639046ca00f110fca09b84f5e')}
def validate():
 p=load(ROOT/'protocol.json')
 assert sha((ROOT/'protocol.json').read_bytes())=='6996220b28bd14e8177f074e770973b6a1f1d89188264ab1e7c89ed51b955d3c'
 assert sha((ROOT/'evaluate_external.py').read_bytes())=='89d9fe627022efc14cb4c731cdab0209fb73851fbd86cab62f8a791483612498'
 for name,h in p['code_sha256'].items():assert sha(Path(name).read_bytes())==h
 allrows={};modes={}
 for mode,(n,wanted) in expected.items():
  b=ROOT/'evidence'/mode
  data=b''.join(x.read_bytes() for x in sorted(b.glob('rows_*.jsonl')))
  assert sha(data)==wanted,(mode,sha(data))
  rows=[json.loads(l) for l in data.decode().splitlines()]
  m=json.loads(''.join(x.read_text() for x in sorted(b.glob('manifest_*.part'))))
  s=load(b/'summary.json');mh=digest(m)
  assert len(rows)==len(m['selected'])==s['n']==n and mh==s['manifest_digest'] and s['rows_sha256']==wanted
  assert len({r['id'] for r in rows})==n
  for r,q in zip(rows,m['selected']):
   assert r['manifest_digest']==mh and r['row_digest']==digest({k:v for k,v in r.items() if k!='row_digest'})
   assert r['id']==q['id'] and sha(r['source'].encode())==q['source_sha256'] and [sha(x.encode()) for x in r['references']]==q['references_sha256']
   assert all(r[k]==q[k] for k in ('domain','family','target_families','clean_proxy'))
   allrows[(mode,r['id'])]=r
  safety=[json.loads(l) for l in (b/'safety.jsonl').read_text().splitlines()]
  assert len(safety)==30 and all(x['anchor_blocked'] and not x['syntax_proposals'] for x in safety)
  if mode=='jfleg':
   recovered=[json.loads(l) for l in (b/'recovery_safety.jsonl').read_text().splitlines()]
   assert recovered==safety and load(b/'recovery.json')['new_inference']==0 and load(b/'recovery.json')['restored']==730
  for f in F:
   z=s['counts'][f]['all'];assert z['n']==n and z['changed']+z['unchanged']==n and z['changed_reference_match']+z['changed_unmatched']==z['changed']
  modes[mode]=dict(rows=n,rows_sha256=wanted,manifest_digest=mh,selected=len(m['selected']),excluded=len(m['exclusions']),safety=30,summary=s)
 # Independent audit of reviewer projection. No labels and no identity in reviewer sheet.
 rm=load(ROOT/'evidence/review_manifest.json')
 rr=list(csv.DictReader((ROOT/'review/blind_external.csv').open(encoding='utf-8-sig',newline='')))
 kk=[json.loads(l) for l in (ROOT/'evidence/reviewer_key_external.jsonl').read_text().splitlines()]
 assert len(rr)==len(kk)==rm['variants']==1784
 assert len({(x['corpus'],x['source_id']) for x in kk})==rm['disputed_sources']==860
 assert len({r['blind_id'] for r in rr})==len(rr)
 for r,k in zip(rr,kk):
  assert r['blind_id']==k['blind_id']
  src=allrows[(k['corpus'],k['source_id'])]
  assert r['source']==src['source'] and k['references']==src['references']
  assert k['models'] and all(src[f]==r['proposal'] for f in k['models'])
  assert set(r)=={'blind_id','source','context','proposal','source_grammatical','proposal_grammatical','meaning_preserved','acceptable_alternative','correction_needed','rationale','reviewer_id','review_status'}
  assert all(not r[f] for f in ('context','source_grammatical','proposal_grammatical','meaning_preserved','acceptable_alternative','correction_needed','rationale','reviewer_id','review_status'))
 return modes,rm
def zip_bytes(files):
 out=io.BytesIO()
 index=''.join(f'{sha(b)}  {p}\n' for p,b in sorted(files.items())).encode()
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p,b in sorted({**files,'SHA256SUMS.txt':index}.items()):
   info=zipfile.ZipInfo(p,(2026,12,4,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
 data=out.getvalue()
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  assert z.testzip() is None and len(z.namelist())==len(files)+1
  for p,b in files.items():assert z.read(p)==b
 return data,index
def emit_zip(name,files):
 data,index=zip_bytes(files)
 b64=base64.b64encode(data).decode()
 receipt={'name':name,'sha256':sha(data),'bytes':len(data),'members':len(files)+1,'manifest_entries':len(files),'base64_chunks':(len(b64)+11999)//12000,'zip_crc':'PASS'}
 log('CP104_ARCHIVE_RECEIPT',receipt)
 for i in range(0,len(b64),12000):print(f'CP104_ARCHIVE_CHUNK {name} {i//12000:04d} {b64[i:i+12000]}',flush=True)
 return receipt
def run():
 modes,review=validate()
 parent=load(ROOT/'protocol.json')['parent']
 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();tree=subprocess.check_output(['git','rev-parse','HEAD^{tree}'],text=True).strip()
 report={'head':head,'tree':tree,'parent':parent,'rows':sum(x['rows'] for x in modes.values()),'readback':{k:{a:b for a,b in v.items() if a!='summary'} for k,v in modes.items()},'review':review,'frozen_code':'MATCH','human_labels':0,'release':'NO GO'}
 log('CP104_FINAL_AUDIT',report)
 files={str(p):p.read_bytes() for p in ROOT.rglob('*') if p.is_file() and p.suffix!='.zip'}
 for p in Path('.github/workflows').glob('cp104*.yml'):files[str(p)]=p.read_bytes()
 for p in ['research/cp101/cp101_common.py','research/cp102/diagnostic.py','research/cp102/gate.mjs','research/cp102/lt_corroboration.py','research/cp102/dual_proposal.py','research/cp103/coverage.py','research/cp103/construction_proof.py','research/cp103/external_diagnostic.py']:
  files[p]=Path(p).read_bytes()
 files['FINAL_AUDIT.json']=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
 files['PARENT_ARCHIVES.json']=(json.dumps({'CP103 Coverage Evidence':'d9570cfe979591d42c184e546492e8272c53cd33ff6c8ce7676a6266114efe4b','CP103 Blind Review':'16f96456a7be9f08c45fbf7b057f00ab2e5d94a4e2483f69c3eaab30e781b49b','scope':'parent archives separately retained and checked'},indent=2)+'\n').encode()
 log('CP104_FILE_INDEX',{p:{'sha256':sha(b),'bytes':len(b)} for p,b in sorted(files.items())})
 emit_zip('Wolfie_English_CP104_External_Evidence.zip',files)
 emit_zip('Wolfie_English_CP104_Blind_External.zip',{'blind_external.csv':(ROOT/'review/blind_external.csv').read_bytes(),'README_RU.md':(ROOT/'review/README_RU.md').read_bytes(),'DATA_LICENSE.md':(ROOT/'DATA_LICENSE.md').read_bytes()})
if __name__=='__main__':run()
