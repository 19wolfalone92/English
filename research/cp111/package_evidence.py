"""Research archive, no model promotion, no artifact storage. Exact old CI logs retained as external original links; tagged evidence already committed."""
import pathlib,zipfile,hashlib,json,sys,base64,subprocess
P=pathlib.Path
root=P('research/cp111')
h=lambda b:hashlib.sha256(b).hexdigest()
meta=json.loads((root/'evidence/receipt.json').read_text())
gram=json.loads((root/'evidence/grammar_receipt.json').read_text())
old=json.loads((root/'evidence/official_replay.json').read_text())
expected=[('head.safetensors',meta['ranker']['WEIGHT'][0]['sha256'])]+[(x['name'],x['sha256']) for x in meta['generator']['GEN_WEIGHT']]+[('grammar_lora.safetensors',gram['tags']['GRAM_WEIGHT'][0]['sha256'])]
for n,d in expected:
 b=(root/'evidence/rejected'/n).read_bytes();assert h(b)==d
 print('CP111_PACK_WEIGHT '+json.dumps(dict(name=n,bytes=len(b),sha256=d)),flush=True)
files={}
for path in [root,P('research/cp110')]:
 for p in sorted(path.rglob('*')):
  if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.zip'):files[str(p)]=p.read_bytes()
for p in [P('research/cp109/arbiter.py'),P('research/cp109/governor.py')]+list(P('.github/workflows').glob('cp111-*.yml')):files[str(p)]=p.read_bytes()
assert h(files['research/cp110/evidence/discarded-adapter/adapter_model.safetensors'])=='fed3b26942c827bc2c85f3d2f345fc07058f08e27acf1b1dd9bf007766d321b1'
files['ENVIRONMENT_FREEZE_VERIFIED.txt']=subprocess.check_output([sys.executable,'-m','pip','freeze','--all'])
files['EXTERNAL_EVIDENCE.json']=json.dumps({'CP105_original_job':145410228389,'CP105_run':47438627988,'CP110_original_jobs':[146151400852,146151401158,146155554965,146155555097,146155555175,146157251235,146157251311],'CP111_runs':[47693716306,47694118728,47694384014],'base_weights':{'BERT':{'revision':'e202cd790ed869c2af754c3ce19de62ccb3d5f26','sha256':'01671831dfec6818302153919efbfd6ee4ad91dd9fba7f3649bdd6cb7b0f16e4'},'T5':{'revision':'a98f126664317cf2e68d33234c7072fdd6b289f3','sha256':'90ddeb20517df53f91ecda2a310465ebdf2eef5e6115d4dad5602c35b8c941e8'}},'scope':'Actual new model adapters and logged rows included; full original CI logs and upstream base model binaries external; CP100 original trained weights not recovered; NO GO'},indent=2).encode()
files['LICENSE_NOTICE.txt']=b'Non-commercial research evidence only. BLiMP Warstadt et al. 2020 CC BY 4.0, https://github.com/alexwarstadt/blimp. JFLEG Napoles et al. 2017 CC BY-NC-SA 4.0, https://github.com/keisks/jfleg. CWEB Flachs et al. 2020 https://github.com/SimonHFL/CWEB; see upstream dataset terms. No release or production use. Original upstream content remains subject to its own terms.'
for p,b in files.items():assert p and b
manifest=''.join(h(b)+'  '+p+'\n' for p,b in sorted(files.items())).encode()
files['SHA256SUMS.txt']=manifest
out=P('CP111_research_evidence.zip')
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p,b in sorted(files.items()):
  i=zipfile.ZipInfo(p,(2026,12,6,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b,compresslevel=9)
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for l in z.read('SHA256SUMS.txt').decode().splitlines():
  d,p=l.split('  ',1);assert h(z.read(p))==d
b=out.read_bytes();s=base64.b64encode(b).decode();parts=[s[i:i+20000] for i in range(0,len(s),20000)]
print('CP111_PACK_RESULT '+json.dumps(dict(bytes=len(b),sha256=h(b),entries=len(files),verified=len(files)-1,scope='actual new binary adapters and extracted inference; external original full logs/base weights not included')),flush=True)
for i,p in enumerate(parts):print('CP111_PACK_CHUNK '+json.dumps(dict(part=i,n=len(parts),data=p,sha256=h(b))),flush=True)
